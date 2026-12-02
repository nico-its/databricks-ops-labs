import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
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
        self.system_ok = False
        self.plante_vierge = False
        self.negatif_inerte = False   # le négatif rend le contrôle vert au lieu de le casser
        self.corrige_ouvre_suivant = False
        self.interrompre_negatif = False

    def brancher(self, monkeypatch):
        monkeypatch.setattr(lane, "executer_cmd", self.cmd)
        monkeypatch.setattr(lane, "executer_sql", self.sql)
        monkeypatch.setattr(lane, "reinitialiser", self.reinit)

    def reinit(self, cfg, email):
        self.reinits += 1
        self.etat.clear()
        return 0

    def cmd(self, profil, args, delai=180):
        self.appels.append("cmd: " + " ".join(args))
        if args[:2] == ["current-user", "me"]:
            return Resultat(0, [[json.dumps({"groups": self.groupes})]], "")
        return Resultat(0, [["{}"]], "")

    def sql(self, profil, warehouse_id, sql, delai=180):
        self.appels.append("sql: " + sql)
        if "system.access.audit" in sql:
            return Resultat(0, [["1"]], "") if self.system_ok else Resultat(4, [], "INSUFFICIENT_PERMISSIONS")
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
    assert any(e["controle"] == 1 and not e["ok"] for e in v.etapes)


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


def test_lane_refuse_wu_avec_acces_system(ws):
    ws.system_ok = True
    v = lane.prouver_lab(charger_lab(MINI), CFG)
    assert v.code == 4
    assert not any("resultat" in a for a in _sql_appels(ws))


def test_lane_nettoie_sur_interruption(ws):
    ws.interrompre_negatif = True
    with pytest.raises(KeyboardInterrupt):
        lane.prouver_lab(charger_lab(MINI), CFG)
    assert ws.reinits >= 2 and ws.etat == set()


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
