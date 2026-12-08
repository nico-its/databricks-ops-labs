import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import cli  # noqa: E402
import lane  # noqa: E402
from cli import Resultat  # noqa: E402
from config import Config  # noqa: E402
from lab import charger_lab  # noqa: E402

MINI = Path(__file__).resolve().parent / "fixtures" / "lab-mini"
WU = "11111111-2222-3333-4444-555555555555"
HOTE = "https://dbc-1a2b3c4d-5e6f.cloud.databricks.com"
CFG = Config("f", "w", WU, "wh1", [], "https://exemple.invalide/depot")


class FauxLane:
    """Workspace à état : un contrôle (`resultat`) est OK si le corrigé (`SELECT 1`) est joué et pas le négatif."""

    def __init__(self):
        self.etat: set[str] = set()
        self.appels: list[str] = []
        self.reinits = 0
        self.groupes = [{"display": "users"}]
        self.moi = WU                 # userName rendu par current-user me
        self.system_ok = False
        self.plante_vierge = False
        self.negatif_inerte = False   # le négatif rend le contrôle vert au lieu de le casser
        self.corrige_ouvre_suivant = False
        self.interrompre_negatif = False
        self.system_code = 4          # code rendu par la requête system.* (0 = elle réussit)
        self.echec_reinit_a = 0       # numéro de l'appel de remise à neuf qui échoue (code 5)
        self.system_msg = "[INSUFFICIENT_PERMISSIONS] User does not have USE SCHEMA on Schema 'system.access'"
        self.profils: list[tuple[str, str]] = []
        self.notebooks: list[tuple[str, str, dict]] = []

    def brancher(self, monkeypatch):
        monkeypatch.setattr(lane, "executer_cmd", self.cmd)
        monkeypatch.setattr(lane, "executer_sql", self.sql)
        monkeypatch.setattr(lane, "reinitialiser", self.reinit)

    def reinit(self, cfg, email):
        self.reinits += 1
        self.etat.clear()
        return 5 if self.reinits == self.echec_reinit_a else 0

    def cmd(self, profil, args, delai=180):
        self.appels.append("cmd: " + " ".join(args))
        self.profils.append((profil, " ".join(args)))
        if args[:2] == ["current-user", "me"]:
            return Resultat(0, [[json.dumps({"userName": self.moi, "groups": self.groupes})]], "")
        return Resultat(0, [["{}"]], "")

    def sql(self, profil, warehouse_id, sql, delai=180):
        self.appels.append("sql: " + sql)
        if "system.access.audit" in sql:
            return Resultat(0 if self.system_ok else self.system_code, [["1"]] if self.system_ok else [], self.system_msg)
        if "resultat" in sql:  # contrôle
            if self.plante_vierge and not self.etat:
                return Resultat(5, [], "TABLE_OR_VIEW_NOT_FOUND")
            ok = "c1" in self.etat and "neg" not in self.etat
            return Resultat(0, [["OK" if ok else f"KO : absent sur {HOTE}"]], "")
        if sql.strip() == "SELECT 1":
            self.etat.add("c1")
        elif sql.strip() == "SELECT 2":
            if self.interrompre_negatif:
                raise KeyboardInterrupt
            self.etat.add("c1" if self.negatif_inerte else "neg")
        return Resultat(0, [], "")


@pytest.fixture
def ws(monkeypatch, tmp_path):
    w = FauxLane()
    w.brancher(monkeypatch)
    monkeypatch.setattr(lane, "RAPPORTS", tmp_path / "rapports")
    return w


def _sql_appels(ws):
    return [a for a in ws.appels if a.startswith("sql:")]


def test_lane_verte(ws):
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.vert and v.code == 0
    assert ws.reinits >= 4


def test_controle_vert_sur_vierge(ws, tmp_path, monkeypatch):
    orig = ws.sql
    # contrôle toujours OK : vert dès l'état vierge
    monkeypatch.setattr(lane, "executer_sql", lambda p, w, s, d=180: Resultat(0, [["OK"]], "")
                        if "resultat" in s else orig(p, w, s, d))
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert not v.vert and v.code == 1
    assert any(e["controle"] == 1 and not e["ok"] and e["etape"] == "vierge" for e in v.etapes)


def test_negatif_qui_passe(ws):
    ws.negatif_inerte = True
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert not v.vert and v.code == 1


def test_corrige_qui_rend_suivant_vert(ws, tmp_path):
    d = tmp_path / "lab"
    shutil.copytree(MINI, d)
    (d / "controles/02.sql").write_text("SELECT 'OK' AS resultat -- deux")
    (d / "corriges/02.sql").write_text("SELECT 1")
    t = (d / "lab.toml").read_text().replace("[[negatifs]]", '[[controles]]\nnumero = 2\nfichier = "controles/02.sql"\n\n[[negatifs]]')
    (d / "lab.toml").write_text(t)
    lab = charger_lab(d)
    # le corrigé 1 rend aussi le contrôle 2 vert (même état "c1") : invariant violé
    v = lane.prouver_lab(lab, CFG)
    assert not v.vert and v.code == 1


def test_profil_wu_admin_refuse(ws):
    ws.groupes = [{"display": "admins"}]
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 4 and "admin" in json.dumps(v.etapes)
    assert _sql_appels(ws) == []
    assert ws.reinits == 0  # garde refusée : aucune remise à neuf, même finale


def test_garde_refuse_un_profil_d_une_autre_identite(ws):
    """Profil WU qui n'est pas `email_wu` : la remise à neuf viserait un autre compte (perte de données)."""
    ws.moi = "apprenant@x.fr"
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 4 and ws.reinits == 0
    assert _sql_appels(ws) == []


def test_garde_refuse_wu_parmi_les_apprenants(ws):
    cfg = Config("f", "w", WU, "wh1", ["a@x.fr", WU], "https://exemple.invalide/depot")
    v = lane.prouver_lab(charger_lab(MINI), cfg)
    assert v.code == 4 and ws.reinits == 0


def test_lane_refuse_wu_avec_acces_system(ws):
    ws.system_ok = True
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 4
    assert not any("resultat" in a for a in _sql_appels(ws))


def test_lane_nettoie_sur_interruption(ws):
    ws.interrompre_negatif = True
    with pytest.raises(KeyboardInterrupt):
        lane.prouver_lab(charger_lab(MINI), CFG)
    assert ws.reinits == 3 and ws.etat == set()  # initiale, négatif, finally


def test_controle_qui_plante_sur_vierge(ws):
    ws.plante_vierge = True
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert not v.vert and v.code == 1
    assert "contrôle en erreur" in json.dumps(v.etapes, ensure_ascii=False)


def test_lane_rejouee_deux_fois_verte(ws, tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'profil_formateur="f"\nprofil_wu="w"\nemail_wu="{WU}"\nwarehouse_id="wh1"\n'
                   'apprenants=[]\ndepot_public="https://exemple.invalide/depot"\n')
    assert lane.main(["--config", str(cfg), str(MINI)]) == 0
    assert lane.main(["--config", str(cfg), str(MINI)]) == 0


def test_rapport_sans_secret(ws, tmp_path, capsys):
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'profil_formateur="f"\nprofil_wu="w"\nemail_wu="{WU}"\nwarehouse_id="wh1"\n'
                   'apprenants=[]\ndepot_public="https://exemple.invalide/depot"\n')
    ws.negatif_inerte = True  # rouge : les messages KO (avec l'hôte) vont au rapport
    assert lane.main(["--config", str(cfg), str(MINI)]) == 1
    rapports = list((tmp_path / "rapports").glob("*-MINI.json"))
    assert len(rapports) == 1
    texte = rapports[0].read_text() + capsys.readouterr().out
    assert "dbc-1a2b3c4d" not in texte and WU not in texte


def _copie(tmp_path, controle=None, corrige=None, negatif=None, toml=None):
    d = tmp_path / "lab"
    shutil.copytree(MINI, d)
    for dossier, nom, texte in (("controles", "01", controle), ("corriges", "01", corrige),
                                ("negatifs", "01-faux", negatif)):
        if texte:
            ext, corps = texte
            for f in (d / dossier).glob(f"{nom}.*"):
                f.unlink()
            (d / dossier / f"{nom}{ext}").write_text(corps)
    t = (d / "lab.toml").read_text()
    if controle:
        t = t.replace("controles/01.sql", f"controles/01{controle[0]}")
    if negatif:
        t = t.replace("negatifs/01-faux.sql", f"negatifs/01-faux{negatif[0]}")
    (d / "lab.toml").write_text(toml or t)
    return charger_lab(d), d


def _notebook(ws, monkeypatch, echec_controle=False):
    def nb(profil, chemin, parametres, delai=600):
        ws.notebooks.append((profil, chemin, parametres))
        if "/lane/" in chemin:
            ws.etat.add("c1")
            return Resultat(0, [[""]], "")
        if echec_controle:
            return Resultat(1, [], "run FAILED")
        ok = "c1" in ws.etat and "neg" not in ws.etat
        return Resultat(0, [["OK" if ok else "KO : x"]], "")
    monkeypatch.setattr(lane, "executer_notebook", nb)


def test_controle_notebook_importe_puis_joue_sous_wu(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, controle=(".py", "# nb"))
    _notebook(ws, monkeypatch)
    v = lane.prouver_lab(lab, CFG)
    assert v.vert, v.etapes
    imp = [(p, a) for p, a in ws.profils if a.startswith("workspace import /Workspace/formation/controles/MINI/01 ")]
    assert imp and all(p == "f" and "--overwrite" in a for p, a in imp)
    assert ws.notebooks and all(p == "w" for p, _c, _p in ws.notebooks)
    assert ws.notebooks[0][2] == {"schema": f"formation.{lane.slug(WU)}", "slug": lane.slug(WU)}


def test_controle_notebook_en_echec_est_une_erreur(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, controle=(".py", "# nb"))
    _notebook(ws, monkeypatch, echec_controle=True)
    v = lane.prouver_lab(lab, CFG)
    assert v.code == 1 and "contrôle en erreur" in json.dumps(v.etapes, ensure_ascii=False)


def _sh(ws, monkeypatch, sortie=None, code=0, delai=False):
    vus = []

    def lancer(args, delai_s, commande=("databricks",), env=None):
        vus.append(([*commande, *args], {"timeout": delai_s, "env": env}))
        if delai:
            raise cli._Delai
        ok = "c1" in ws.etat and "neg" not in ws.etat
        out = sortie if sortie is not None else ("OK\nbruit\n" if ok else "KO : x\n")
        return subprocess.CompletedProcess(args, code, out, "")
    monkeypatch.setattr(cli, "_lancer", lancer)
    return vus


def test_controle_sh_premiere_ligne_et_env_wu(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, controle=(".sh", "echo"))
    monkeypatch.setenv("DATABRICKS_TOKEN", "secret-formateur")
    monkeypatch.setenv("DATABRICKS_HOST", "h")
    monkeypatch.setenv("DATABRICKS_CONFIG_FILE", "/f")
    vus = _sh(ws, monkeypatch)
    v = lane.prouver_lab(lab, CFG)
    assert v.vert, v.etapes
    cmd, kw = vus[0]
    assert cmd[0] == "bash" and kw["timeout"] == lane.DELAI_SH == 600
    env = kw["env"]
    assert "DATABRICKS_TOKEN" not in env and "DATABRICKS_HOST" not in env
    assert env["DATABRICKS_CONFIG_FILE"] == "/f" and env["DATABRICKS_CONFIG_PROFILE"] == "w"
    assert env["SLUG"] == lane.slug(WU) and env["SCHEMA"] == f"formation.{lane.slug(WU)}" and env["DEPOT_PUBLIC"] == CFG.depot_public


def test_controle_sh_non_zero_est_une_erreur(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, controle=(".sh", "echo"))
    _sh(ws, monkeypatch, sortie="OK\n", code=2)
    v = lane.prouver_lab(lab, CFG)
    assert v.code == 1 and "contrôle en erreur" in json.dumps(v.etapes, ensure_ascii=False)


def test_controle_sh_delai_donne_code_3(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, controle=(".sh", "echo"))
    _sh(ws, monkeypatch, delai=True)
    assert lane.prouver_lab(lab, CFG).code == 3


def test_controle_sh_delai_tue_le_groupe(ws, monkeypatch, tmp_path):
    """Délai réel : bash et son descendant (sleep) sont tués, pas seulement bash."""
    pid = tmp_path / "pid"
    lab, _ = _copie(tmp_path, controle=(".sh", f"sleep 30 & echo $! > {pid}\nwait\n"))
    monkeypatch.setattr(lane, "DELAI_SH", 1)
    c = next(c for c in lab.controles if c.numero == 1)
    debut = time.monotonic()
    assert lane._jouer(lab, CFG, c.chemin).code == 3
    assert time.monotonic() - debut < 10
    fin = time.monotonic() + 2  # le noyau peut mettre un instant à retirer le processus tué
    while time.monotonic() < fin:
        try:
            os.kill(int(pid.read_text()), 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid.read_text()), 0)


def test_controle_sh_masque_avant_de_tronquer(ws, monkeypatch, tmp_path):
    """Jeton à cheval sur la coupe à 300 caractères : masqué entier, pas tronqué puis laissé lisible."""
    jeton = "da" + "pi" + "0123456789abcdef" * 2
    lab, _ = _copie(tmp_path, controle=(".sh", "echo"))
    _sh(ws, monkeypatch, sortie="x" * 279 + " " + jeton + "\n", code=1)
    r = lane._jouer(lab, CFG, lab.controles[0].chemin)
    assert r.code == 1 and jeton[:12] not in r.message


def test_remise_a_neuf_finale_qui_plante_ne_masque_pas_le_code(ws, monkeypatch):
    ws.negatif_inerte = True  # lane rouge, code 1
    orig = ws.reinit

    def reinit(cfg, email):
        if ws.reinits == 3:  # 4e appel : remise à neuf finale
            ws.reinits += 1
            raise ValueError("boum")
        return orig(cfg, email)
    monkeypatch.setattr(lane, "reinitialiser", reinit)
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 1 and v.etapes[-1]["etape"] == "arrêt" and "ValueError" in v.etapes[-1]["detail"]


def _toml(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'profil_formateur="f"\nprofil_wu="w"\nemail_wu="{WU}"\nwarehouse_id="wh1"\n'
                   'apprenants=[]\ndepot_public="https://exemple.invalide/depot"\n')
    return cfg


def test_main_refuse_lab_et_tous(ws, tmp_path):
    with pytest.raises(SystemExit) as e:
        lane.main(["--config", str(_toml(tmp_path)), str(MINI), "--tous"])
    assert e.value.code == 2


def test_main_config_absente(ws, tmp_path):
    assert lane.main(["--config", str(tmp_path / "absente.toml"), str(MINI)]) == 7
    assert ws.appels == []


def _deux_labs(tmp_path, monkeypatch, negatif_b="SELECT 1"):
    """Dépôt avec L01 (vert) et L02 (négatif `negatif_b` ; `SELECT 1` le rend inerte, donc rouge)."""
    racine = tmp_path / "depot"
    for nom, neg in (("L01-a", "SELECT 2"), ("L02-b", negatif_b)):
        d = racine / "labs" / nom
        shutil.copytree(MINI, d)
        (d / "lab.toml").write_text((d / "lab.toml").read_text().replace('id = "MINI"', f'id = "{nom[:3]}"'))
        (d / "negatifs" / "01-faux.sql").write_text(neg)
    monkeypatch.setattr(lane, "RACINE", racine)


def _rapports(tmp_path):
    return sorted(p.name.split("-", 3)[3] for p in (tmp_path / "rapports").glob("*.json"))


def test_main_tous_rend_le_code_du_lab_rouge(ws, tmp_path, monkeypatch):
    _deux_labs(tmp_path, monkeypatch)
    assert lane.main(["--config", str(_toml(tmp_path)), "--tous"]) == 1
    assert _rapports(tmp_path) == ["L01.json", "L02.json"]


def test_main_tous_continue_apres_un_lab_qui_plante(ws, tmp_path, monkeypatch):
    _deux_labs(tmp_path, monkeypatch, negatif_b="SELECT 2")
    orig = lane.prouver_lab

    def prouver(lab, cfg):
        if lab.id == "L01":
            raise KeyError("réponse inattendue")
        return orig(lab, cfg)
    monkeypatch.setattr(lane, "prouver_lab", prouver)
    assert lane.main(["--config", str(_toml(tmp_path)), "--tous"]) == 7
    assert _rapports(tmp_path) == ["L01.json", "L02.json"]
    assert not json.loads(next((tmp_path / "rapports").glob("*-L01.json")).read_text())["vert"]


def test_erreur_de_format_en_cours_de_lane(ws, tmp_path):
    lab, d = _copie(tmp_path, corrige=(".sql", "SELECT ${inconnue}"))
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'profil_formateur="f"\nprofil_wu="w"\nemail_wu="{WU}"\nwarehouse_id="wh1"\n'
                   'apprenants=[]\ndepot_public="https://exemple.invalide/depot"\n')
    assert lane.main(["--config", str(cfg), str(d)]) == 7
    assert ws.reinits == 4  # initiale, négatif, avant corrigé (erreur ici) + finally
    assert list((tmp_path / "rapports").glob("*-MINI.json"))
    assert lane.prouver_lab(lab, CFG).etapes[-1]["etape"] == "arrêt"


def test_echec_de_la_remise_a_neuf_finale_est_notee(ws):
    ws.echec_reinit_a = 4
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 5 and not v.vert and v.etapes[-1]["etape"] == "arrêt"


def test_echec_final_ne_rend_pas_vert_un_rouge(ws):
    ws.negatif_inerte = True
    ws.echec_reinit_a = 4
    assert lane.prouver_lab(charger_lab(MINI), CFG).code == 1


def test_corriges_notebook_dans_dossier_lane_puis_supprime(ws, monkeypatch, tmp_path):
    lab, _ = _copie(tmp_path, corrige=(".py", "# nb"))
    _notebook(ws, monkeypatch)
    v = lane.prouver_lab(lab, CFG)
    assert v.vert, v.etapes
    dest = "/Workspace/formation/lane/MINI/01"
    assert any(a.startswith(f"workspace import {dest} ") for _p, a in ws.profils)
    assert not any("/controles/MINI/01 " in a and "import" in a for _p, a in ws.profils)
    assert ws.profils[-1][1].startswith("workspace delete /Workspace/formation/lane/MINI --recursive")


@pytest.mark.parametrize("code", [1, 3, 5, 7])
def test_garde_system_passe_seulement_sur_code_4(ws, code):
    ws.system_code = code
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == code and "garde system" in json.dumps(v.etapes, ensure_ascii=False)
    assert not any("resultat" in a for a in _sql_appels(ws))


def test_garde_system_refus_warehouse_arrete(ws):
    ws.system_code = 4
    ws.system_msg = "PERMISSION_DENIED: User does not have CAN_USE on warehouse wh"
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 4 and "garde system : refus d'accès inattendu" in json.dumps(v.etapes, ensure_ascii=False)
    assert not any("resultat" in a for a in _sql_appels(ws))


def _retard(ws, monkeypatch, tmp_path, delai_s, kos):
    """Contrôle en retard : KO les `kos` premières fois après le corrigé, puis OK."""
    d = tmp_path / "lab"
    shutil.copytree(MINI, d)
    t = (d / "lab.toml").read_text()
    (d / "lab.toml").write_text(f"attente_ok_s = {delai_s}\n" + t)
    orig, vus = ws.sql, {"n": 0}

    def sql(p, w, s, delai=180):
        if "resultat" in s and "c1" in ws.etat and "neg" not in ws.etat:
            vus["n"] += 1
            if vus["n"] <= kos:
                return Resultat(0, [["KO : en retard"]], "")
        return orig(p, w, s, delai)
    monkeypatch.setattr(lane, "executer_sql", sql)
    monkeypatch.setattr(lane.time, "sleep", lambda s: None)
    return charger_lab(d), vus


def test_attente_ok_rejoue_le_controle(ws, monkeypatch, tmp_path):
    lab, vus = _retard(ws, monkeypatch, tmp_path, 3600, kos=2)
    v = lane.prouver_lab(lab, CFG)
    assert v.vert, v.etapes
    assert vus["n"] == 3


def test_attente_ok_expire(ws, monkeypatch, tmp_path):
    lab, _ = _retard(ws, monkeypatch, tmp_path, 0, kos=99)
    v = lane.prouver_lab(lab, CFG)
    assert not v.vert and v.code == 1


def _scenario(ws, monkeypatch, tmp_path, entete="", motif=None, negatif=("KO : x",), corrige=("OK",)):
    """Lab MINI dont les contrôles suivent un script par phase ; horloge simulée (sleep avance le temps)."""
    d = tmp_path / "lab"
    shutil.copytree(MINI, d)
    t = (d / "lab.toml").read_text()
    if motif:
        t = t.replace("echecs = [1]", f'echecs = [1]\nmotif = "{motif}"')
    (d / "lab.toml").write_text(entete + t)
    orig, appels = ws.sql, {"neg": 0, "ok": 0, "vierge": 0}
    horloge = [0.0]

    def sql(p, w, s, delai=180):
        if "resultat" not in s:
            return orig(p, w, s, delai)
        phase = "neg" if "neg" in ws.etat else "ok" if "c1" in ws.etat else "vierge"
        appels[phase] += 1
        suite = {"neg": negatif, "ok": corrige, "vierge": ("KO : vierge",)}[phase]
        sortie = suite[min(appels[phase], len(suite)) - 1]
        return Resultat(1, [], "boum") if sortie is None else Resultat(0, [[sortie]], "")
    monkeypatch.setattr(lane, "executer_sql", sql)
    monkeypatch.setattr(lane.time, "sleep", lambda s: horloge.__setitem__(0, horloge[0] + s))
    monkeypatch.setattr(lane.time, "monotonic", lambda: horloge[0])
    return charger_lab(d), appels


def test_negatif_motif_trouve_apres_attente(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 3600\n", "hors warehouse",
                            negatif=("KO : aucun SHOW trouvé", "KO : SHOW hors warehouse"))
    v = lane.prouver_lab(lab, CFG)
    assert v.vert, v.etapes
    assert appels["neg"] == 2


def test_negatif_autre_raison_jusqu_a_expiration(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 90\n", "hors warehouse",
                            negatif=("KO : aucun SHOW trouvé",))
    v = lane.prouver_lab(lab, CFG)
    assert not v.vert and v.code == 1
    assert "autre raison" in json.dumps(v.etapes, ensure_ascii=False)
    assert appels["neg"] == 4  # t = 0, 30, 60, 90 : le délai est respecté


def test_negatif_motif_delai_par_defaut_900(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "", "hors warehouse", negatif=("KO : autre",))
    assert lane.prouver_lab(lab, CFG).code == 1
    assert appels["neg"] == 31


def test_negatif_motif_ok_echoue_vite(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 3600\n", "hors warehouse",
                            negatif=("OK",))
    assert lane.prouver_lab(lab, CFG).code == 1
    assert appels["neg"] == 1


def test_ko_attendu_sans_motif_jamais_rejoue(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 3600\n", negatif=("KO : x",))
    assert lane.prouver_lab(lab, CFG).vert
    assert appels["neg"] == 1 and appels["vierge"] == 1


def test_attente_ok_erreur_echoue_vite(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 3600\n", corrige=(None,))
    v = lane.prouver_lab(lab, CFG)
    assert v.code == 1 and appels["ok"] == 1


def test_attente_ok_borne_respectee(ws, monkeypatch, tmp_path):
    lab, appels = _scenario(ws, monkeypatch, tmp_path, "attente_ok_s = 60\n", corrige=("KO : en retard",))
    assert lane.prouver_lab(lab, CFG).code == 1
    assert appels["ok"] == 3  # t = 0, 30, 60
