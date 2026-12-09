import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import preparer  # noqa: E402
from cli import Resultat  # noqa: E402
from config import Config  # noqa: E402
from faux_workspace import FauxWorkspace  # noqa: E402

WU = "11111111-2222-3333-4444-555555555555"
DEPOT = "https://exemple.invalide/depot"


def _cfg(apprenants):
    return Config("f", "w", WU, "wh1", apprenants, DEPOT)


@pytest.fixture
def ws(monkeypatch):
    w = FauxWorkspace()
    w.brancher(monkeypatch, preparer)
    return w


def _ordre(appels, *fragments):
    """Chaque fragment apparaît dans un appel, dans cet ordre."""
    i = 0
    for f in fragments:
        while i < len(appels) and f not in appels[i]:
            i += 1
        assert i < len(appels), f"absent ou hors ordre: {f}"
        i += 1


def test_preparer_cree_tout(ws):
    assert preparer.preparer(_cfg(["a.b@x.fr", "c@x.fr"]), "s") == 0
    _ordre(ws.appels, "CREATE CATALOG IF NOT EXISTS formation", "CREATE SCHEMA IF NOT EXISTS formation.commun",
           "CREATE OR REPLACE VIEW formation.commun.mon_audit", "CREATE OR REPLACE VIEW formation.commun.mes_requetes",
           "CREATE OR REPLACE TABLE formation.commun.evenements", "workspace mkdirs /Workspace/formation",
           "permissions set directories 4242", "permissions get directories 4242",
           "workspace import /Workspace/formation/notebooks/",
           "CREATE SCHEMA IF NOT EXISTS formation.`a_b`",
           "GRANT USE CATALOG ON CATALOG formation TO `a.b@x.fr`",
           "GRANT USE SCHEMA, SELECT ON SCHEMA formation.commun TO `a.b@x.fr`",
           "GRANT ALL PRIVILEGES ON SCHEMA formation.`a_b` TO `a.b@x.fr`",
           "permissions update warehouses wh1", "jobs create", "permissions update jobs",
           "CREATE SCHEMA IF NOT EXISTS formation.`c`", "GRANT ALL PRIVILEGES ON SCHEMA formation.`c` TO `c@x.fr`")
    assert any("GRANT ALL PRIVILEGES ON SCHEMA formation.`11111111_2222_3333_4444_555555555555` TO `" + WU
               in a for a in ws.appels)  # le WU de test est préparé aussi
    perm = [a for a in ws.appels if a.startswith("permissions update jobs")]
    assert '"user_name": "a.b@x.fr"' in perm[0] and '"CAN_MANAGE_RUN"' in perm[0]
    assert any('"service_principal_name": "' + WU in a for a in perm)
    job = ws.jobs["l07-a_b"][1]
    assert job["tasks"][0]["notebook_task"]["base_parameters"]["table_source"] == "formation.commun.evenement"
    assert job["tasks"][0]["notebook_task"]["notebook_path"] == "/Workspace/formation/notebooks/l07_ingestion"
    assert job["run_as"] == {"user_name": "a.b@x.fr"}  # le run tourne sous l'apprenant, pas sous le formateur
    assert ws.jobs["l07-" + preparer.slug(WU)][1]["run_as"] == {"service_principal_name": WU}


def test_preparer_rejoue_run_as_sur_job_existant(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    id_ = ws.jobs["l07-x"][0]
    ws.appels.clear()
    preparer.preparer(cfg, "s")
    maj = [a for a in ws.appels if a.startswith("jobs update --json ")]  # CLI : pas d'argument positionnel avec --json
    assert maj and json.loads(maj[0].split("--json ", 1)[1]) == {"job_id": id_,
                                                                  "new_settings": {"run_as": {"user_name": "x@x.fr"}}}


def test_dossier_formation_en_lecture_seule_pour_users(ws):
    preparer.preparer(_cfg(["x@x.fr"]), "s")
    acl = json.loads(next(a for a in ws.appels if a.startswith("permissions set directories 4242"))
                     .split("--json ", 1)[1])["access_control_list"]
    assert {(a["group_name"], a["permission_level"]) for a in acl} == {("users", "CAN_READ"), ("admins", "CAN_MANAGE")}
    assert preparer.DOSSIER_FORMATION == "/Workspace/formation"


def test_preparer_publie_les_controles_notebook(ws):
    preparer.preparer(_cfg(["x@x.fr"]), "s")
    imp = [a for a in ws.appels if a.startswith("workspace import /Workspace/formation/controles/")]
    attendus = {f"/Workspace/formation/controles/{d.name.split('-')[0]}/{c.stem}"
                for d in (preparer.RACINE.parent / "labs").iterdir() for c in d.glob("controles/*.py")}
    assert attendus and {a.split()[2] for a in imp} == attendus
    assert all("--overwrite" in a for a in imp)


def test_aucun_objet_du_depot_sous_shared_formation():
    racine = preparer.RACINE.parent
    fichiers = [f for d in ("labs", "preparation", "outils") for f in (racine / d).rglob("*") if f.is_file()
                and f.suffix in (".py", ".sql", ".json", ".md", ".sh", ".yml")]
    assert fichiers and not [f for f in fichiers if "Shared/formation" in f.read_text(encoding="utf-8")]


def test_preparer_rejoue_sans_ecraser_job(ws):
    cfg = _cfg(["x@x.fr"])
    assert preparer.preparer(cfg, "s") == 0
    ws.appels.clear()
    assert preparer.preparer(cfg, "s") == 0
    assert not [a for a in ws.appels if "jobs create" in a or "jobs reset" in a
                or ("CREATE" in a and "CREATE OR REPLACE VIEW" not in a)]


def test_preparer_remplace_les_vues_existantes(ws):
    cfg = _cfg(["x@x.fr"])
    assert preparer.preparer(cfg, "s") == 0
    ws.appels.clear()
    assert preparer.preparer(cfg, "s") == 0
    for nom in ("mon_audit", "mes_requetes"):
        assert any(f"CREATE OR REPLACE VIEW formation.commun.{nom} " in a for a in ws.appels)


def test_preparer_refuse_collision_slug(ws, capsys):
    assert preparer.preparer(_cfg(["jean.dupont@x.fr", "jean_dupont@x.fr"]), "s") == 7
    err = capsys.readouterr().err
    assert "jean.dupont@x.fr" in err and "jean_dupont@x.fr" in err
    assert ws.appels == []


def test_preparer_sans_grant_system(ws):
    preparer.preparer(_cfg(["a@x.fr"]), "s")
    grants = [a for a in ws.appels if "GRANT" in a]
    assert grants and not [a for a in grants if "system" in a.lower()]


def test_reinitialiser_recree_l07_casse(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    _, reglages = ws.jobs["l07-x"]
    reglages["tasks"][0]["notebook_task"]["base_parameters"]["table_source"] = "formation.commun.evenements"
    ancien = ws.jobs["l07-x"][0]
    ws.appels.clear()
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0
    _ordre(ws.appels, f"jobs delete {ancien}", "jobs create")
    neuf = ws.jobs["l07-x"][1]
    assert neuf["tasks"][0]["notebook_task"]["base_parameters"]["table_source"] == "formation.commun.evenement"


def test_reinitialiser_supprime_objets_lab(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    for n, i in (("l06-x", 1), ("l09-x", 2)):
        ws.jobs[n] = (i, {"name": n})
    ws.repos = [{"id": 7, "url": DEPOT, "path": "/Users/x@x.fr/depot"},
                {"id": 8, "url": "https://autre.invalide/r", "path": "/Users/x@x.fr/autre"}]
    ws.appels.clear()
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0
    _ordre(ws.appels, "DROP SCHEMA IF EXISTS formation.`x` CASCADE", "CREATE SCHEMA IF NOT EXISTS formation.`x`")
    assert "jobs delete 1" in ws.appels and "jobs delete 2" in ws.appels
    assert [a for a in ws.appels if a.startswith("repos delete")] == ["repos delete 7"]
    assert "schema:x" in ws.existe
    assert "workspace delete /Users/x@x.fr/.bundle/l09-bundle --recursive" in ws.appels


def test_preparer_rejoue_droits_si_schema_existe_sans_grants(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.appels.clear()  # schéma et job présents, droits supposés perdus (passage interrompu)
    assert preparer.preparer(cfg, "s") == 0
    assert any("GRANT ALL PRIVILEGES ON SCHEMA formation.`x` TO `x@x.fr`" in a for a in ws.appels)
    assert any(a.startswith("permissions update warehouses wh1") for a in ws.appels)
    assert any(a.startswith("permissions update jobs") and "CAN_MANAGE_RUN" in a for a in ws.appels)
    assert not [a for a in ws.appels if "jobs create" in a]


@pytest.mark.parametrize("email", ["commun@x.fr", "default@x.fr", "information_schema@x.fr",
                                   "lane_a@x.fr", "lane.b@x.fr", "@x.fr"])
def test_preparer_refuse_slug_reserve(ws, email):
    assert preparer.preparer(_cfg([email]), "s") == 7
    assert ws.appels == []


def test_reinitialiser_refuse_identite_hors_config(ws):
    assert preparer.reinitialiser(_cfg(["x@x.fr"]), "autre@x.fr") == 7
    assert ws.appels == []


def test_reinitialiser_refuse_config_en_collision(ws):
    assert preparer.reinitialiser(_cfg(["a.b@x.fr", "a_b@x.fr"]), "a.b@x.fr") == 7
    assert ws.appels == []


def test_preparer_lignes_non_numerique(ws, monkeypatch):
    monkeypatch.setenv("LABS_LIGNES_L11", "beaucoup")
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
    assert not [a for a in ws.appels if "evenements" in a and "CREATE" in a]


def test_preparer_journalise_nombre_de_lignes(ws, capsys):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    capsys.readouterr()
    preparer.preparer(cfg, "s")
    assert "table evenements déjà présent (42 lignes)" in capsys.readouterr().err


def test_notebook_qualifie_la_sortie():
    nb = (Path(preparer.RACINE) / "notebooks" / "l07_ingestion.py").read_text()
    assert "formation.`{schema}`.l07_sortie" in nb and " {schema}.l07_sortie" not in nb


def test_reinitialiser_supprime_depot_negatif_shared(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.repos = [{"id": 5, "url": DEPOT, "path": "/Shared/l08-x"}, {"id": 6, "url": DEPOT, "path": "/Shared/l08-y"}]
    preparer.reinitialiser(cfg, "x@x.fr")
    assert [a for a in ws.appels if a.startswith("repos delete")] == ["repos delete 5"]


def test_reinitialiser_ignore_depot_d_un_homonyme(ws):
    cfg = _cfg(["a@x.fr"])
    preparer.preparer(cfg, "s")
    ws.repos = [{"id": 1, "url": DEPOT, "path": "/Users/a@x.frfoo/depot"},
                {"id": 2, "url": DEPOT, "path": "/Users/a@x.fr/depot"}]
    preparer.reinitialiser(cfg, "a@x.fr")
    assert [a for a in ws.appels if a.startswith("repos delete")] == ["repos delete 2"]


def test_preparer_reimporte_notebook_present(ws):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.appels.clear()
    preparer.preparer(cfg, "s")
    imp = [a for a in ws.appels if a.startswith("workspace import /Workspace/formation/notebooks/")]
    assert len(imp) == 2 and all("--overwrite" in a for a in imp)
    assert any("l07_ingestion" in a for a in imp) and any("l06_tache" in a for a in imp)


class _Widgets:
    def __init__(self, valeurs):
        self.valeurs = valeurs

    def text(self, nom, defaut):
        self.valeurs.setdefault(nom, defaut)

    def get(self, nom):
        return self.valeurs[nom]


class _Spark:
    """current_user() du run = `moi` ; journalise le SQL."""
    def __init__(self, moi):
        self.moi, self.sql_vus = moi, []

    def sql(self, s):
        self.sql_vus.append(s)
        valeur = preparer.slug(self.moi)
        return type("R", (), {"first": lambda _self: [valeur]})()

    def table(self, nom):
        return type("T", (), {"count": lambda _self: 3})()


def _ingestion(table_source, schema, moi="x.y@x.fr"):
    from types import SimpleNamespace
    spark = _Spark(moi)
    nb = (Path(preparer.RACINE) / "notebooks" / "l07_ingestion.py").read_text()
    exec(nb, {"dbutils": SimpleNamespace(widgets=_Widgets({"table_source": table_source, "schema": schema})),
              "spark": spark})
    return spark.sql_vus


@pytest.mark.parametrize("table", ["system.access.audit", "formation.autre.t", "samples.nyctaxi",
                                   "formation.commun.t'); DROP TABLE x; --", "formation.commun.t.u"])
def test_ingestion_refuse_table_hors_perimetre(table):
    with pytest.raises(ValueError, match="table_source refusée"):
        _ingestion(table, "x_y")


def test_ingestion_refuse_schema_d_un_autre():
    with pytest.raises(ValueError, match="schema refusé"):
        _ingestion("formation.commun.evenements", "autre")


@pytest.mark.parametrize("table", ["formation.commun.evenements", "samples.nyctaxi.trips"])
def test_ingestion_ecrit_dans_le_schema_de_l_identite(table):
    vus = _ingestion(table, "x_y")
    assert any(f"INSERT INTO formation.`x_y`.l07_sortie VALUES ('{table}', 3)" in s for s in vus)
    assert _ingestion(table, "")  # paramètre vide : schéma déduit de l'identité


def _remplacer(ws, monkeypatch, prefixe, resultat):
    """Les commandes qui commencent par `prefixe` rendent `resultat` (après passage dans le faux)."""
    orig = ws.cmd

    def cmd(profil, args, delai=180, relance=True):
        r = orig(profil, args, delai, relance)
        return resultat if " ".join(args).startswith(prefixe) else r
    monkeypatch.setattr(preparer, "executer_cmd", cmd)


def test_job_l07_create_sans_relance(ws):
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert ws.sans_relance and all(a.startswith("jobs create") for a in ws.sans_relance)


def test_job_l07_delai_de_create_relit_avant_de_recreer(ws, monkeypatch):
    """Délai sur `jobs create` alors que le job a été créé : il est retrouvé par son nom, pas recréé."""
    _remplacer(ws, monkeypatch, "jobs create", Resultat(3, [], "délai"))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert sum(a.startswith("jobs create") and "l07-x" in a for a in ws.appels) == 1
    assert any(a.startswith(f"permissions update jobs {ws.jobs['l07-x'][0]}") for a in ws.appels)


def test_job_l07_delai_de_create_sans_job_echoue(ws, monkeypatch):
    orig = ws.cmd

    def cmd(profil, args, delai=180, relance=True):
        if args[:2] == ["jobs", "create"]:
            ws.appels.append(" ".join(args))
            return Resultat(3, [], "délai")
        return orig(profil, args, delai, relance)
    monkeypatch.setattr(preparer, "executer_cmd", cmd)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 3
    assert sum(a.startswith("jobs create") for a in ws.appels) == 1  # jamais deux créations


def test_job_l07_en_double_echoue(ws, monkeypatch, capsys):
    _remplacer(ws, monkeypatch, "jobs list --name l07-x", Resultat(0, [['[{"job_id": 1}, {"job_id": 2}]']], ""))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
    assert "jobs l07 en double" in capsys.readouterr().err
    assert not [a for a in ws.appels if a.startswith(("jobs update", "jobs create"))]


@pytest.mark.parametrize("prefixe,sortie", [
    ("jobs list --name l07-x", "pas du json"),
    ("jobs list --name l07-x", '[{"id": 1}]'),
    ("jobs list --name l07-x", '{"job_id": 1}'),
    ("workspace get-status", "{}"),
    ("workspace get-status", "[]"),
    ("jobs create", "pas du json"),
    ("jobs create", "{}"),
])
def test_preparer_sortie_inattendue_code_7(ws, monkeypatch, capsys, prefixe, sortie):
    _remplacer(ws, monkeypatch, prefixe, Resultat(0, [[sortie]], ""))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
    assert "réponse inattendue" in capsys.readouterr().err


@pytest.mark.parametrize("prefixe,sortie", [
    ("workspace list /Users/x@x.fr", "pas du json"),
    ("workspace list /Shared", '["a"]'),
    ("repos get", "[]"),
    ("repos get", '{"path": "/Users/x@x.fr/d", "url": "https://exemple.invalide/depot"}'),
    ("jobs list --name l06-x", '[{"id": 1}]'),
])
def test_reinitialiser_sortie_inattendue_code_7(ws, monkeypatch, prefixe, sortie):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.repos = [{"id": 7, "url": DEPOT, "path": "/Users/x@x.fr/depot"}]
    _remplacer(ws, monkeypatch, prefixe, Resultat(0, [[sortie]], ""))
    assert preparer.reinitialiser(cfg, "x@x.fr") == 7


def test_reinitialiser_propage_l_echec_de_workspace_list(ws, monkeypatch):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    _remplacer(ws, monkeypatch, "workspace list /Shared", Resultat(4, [], "PERMISSION_DENIED"))
    assert preparer.reinitialiser(cfg, "x@x.fr") == 4


def test_reinitialiser_dossier_personnel_absent(ws, monkeypatch):
    """Apprenant jamais connecté : pas de /Users/<email>, rien à supprimer (pas une erreur)."""
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    _remplacer(ws, monkeypatch, "workspace list /Users/x@x.fr",
               Resultat(1, [], '{"error_code": "RESOURCE_DOES_NOT_EXIST", "message": "Path doesn\'t exist"}'))
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0


@pytest.mark.parametrize("chemin", ["/Shared/l08-x", "/Workspace/Shared/l08-x"])
def test_reinitialiser_supprime_depot_l08_sous_les_deux_formes(ws, chemin):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.repos = [{"id": 5, "url": DEPOT, "path": chemin}]
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0
    assert [a for a in ws.appels if a.startswith("repos delete")] == ["repos delete 5"]


@pytest.mark.parametrize("email", ["123@x.fr", "1e5@x.fr", "12l@x.fr", "7bd@x.fr"])
def test_slug_litteral_numerique_refuse(email):
    with pytest.raises(preparer.ErreurFormat):
        preparer.verifier_slugs([email])


def test_slug_uuid_accepte():
    preparer.verifier_slugs([WU, "1a2b@x.fr"])  # UUID de service principal : identifiant valide non quoté


def test_instructions_aux_guillemets_equilibres():
    fichiers = sorted(preparer.RACINE.glob("*.sql"))
    assert fichiers
    for f in fichiers:
        for s in preparer._instructions(f.name, slug="x", principal="x@x.fr", lignes="10"):
            assert s.count("'") % 2 == 0 and s.count("`") % 2 == 0, (f.name, s)


def test_controles_l07_quotent_le_schema():
    texte = (preparer.RACINE.parent / "labs" / "L07-incident" / "controles" / "01.py").read_text()
    assert "formation.{s}." not in texte and "formation.`{s}`." in texte


def _job_etranger(ws, createur=None, taches=None):
    """Place un job `l07-x` (id 900) ; par défaut la tâche du modèle, créé par le formateur."""
    if taches is None:
        taches = [{"task_key": "ingestion",
                   "notebook_task": {"notebook_path": "/Workspace/formation/notebooks/l07_ingestion"}}]
    ws.jobs["l07-x"] = (900, {"name": "l07-x", "tasks": taches})
    ws.createurs["l07-x"] = createur or ws.formateur


def _sans_ecriture_sur_900(ws):
    return not [a for a in ws.appels
                if a.startswith(("jobs update", "permissions update jobs 900", "jobs create"))]


_TACHE_MODELE = {"task_key": "ingestion",
                 "notebook_task": {"notebook_path": "/Workspace/formation/notebooks/l07_ingestion"}}
_TACHE_ETRANGERE = {"task_key": "t", "notebook_task": {"notebook_path": "/Users/a@x.fr/x"}}


def test_job_l07_createur_etranger_refuse(ws, capsys):
    _job_etranger(ws, createur="a@x.fr")
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_ecriture_sur_900(ws)
    err = capsys.readouterr().err
    assert "job l07-x (900) refusé : créateur" in err and "a@x.fr" in err


def test_job_l07_notebook_etranger_refuse(ws, capsys):
    _job_etranger(ws, taches=[_TACHE_ETRANGERE])
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_ecriture_sur_900(ws)
    assert "refusé : tâches" in capsys.readouterr().err


@pytest.mark.parametrize("taches", [
    [],
    [_TACHE_MODELE, _TACHE_ETRANGERE],
    [{"task_key": "t", "spark_python_task": {"python_file": "/x.py"}}],
    [{"task_key": "t", "notebook_task": None}],
], ids=["sans_tache", "tache_en_plus", "sans_notebook", "notebook_null"])
def test_job_l07_taches_non_conformes_refusees(ws, taches):
    _job_etranger(ws, taches=taches)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_ecriture_sur_900(ws)


def test_job_l07_refus_puis_suppression_reussit(ws):
    _job_etranger(ws, createur="a@x.fr")
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    del ws.jobs["l07-x"]
    ws.createurs.pop("l07-x", None)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert any(a.startswith(f"permissions update jobs {ws.jobs['l07-x'][0]}") for a in ws.appels)


def test_job_l07_legitime_avec_cles_par_defaut_accepte(ws):
    # Clés ajoutées par l'API (constat 2026-12-08) : pas de faux refus.
    _job_etranger(ws, taches=[{"task_key": "ingestion", "disabled": False, "run_if": "ALL_SUCCESS",
                               "timeout_seconds": 0, "email_notifications": {},
                               "notebook_task": {"notebook_path": "/Workspace/formation/notebooks/l07_ingestion",
                                                 "source": "WORKSPACE"}}])
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert any(a.startswith("permissions update jobs 900") for a in ws.appels)


def test_job_l07_delai_puis_job_etranger_refuse(ws, monkeypatch):
    # `jobs create` en délai ; la relecture trouve un job créé par a@x.fr.
    orig = ws.cmd

    def cmd(profil, args, delai=180, relance=True):
        if args[:2] == ["jobs", "create"]:
            _job_etranger(ws, createur="a@x.fr")
            return Resultat(3, [], "délai")
        return orig(profil, args, delai, relance)
    monkeypatch.setattr(preparer, "executer_cmd", cmd)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert not [a for a in ws.appels if a.startswith("permissions update jobs 900")]


def test_job_l07_formateur_illisible(ws, monkeypatch):
    _job_etranger(ws)
    _remplacer(ws, monkeypatch, "current-user me", Resultat(0, [["{}"]], ""))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7


def _config_toml(tmp_path, apprenants='["x@x.fr"]'):
    f = tmp_path / "c.toml"
    f.write_text(f'profil_formateur="f"\nprofil_wu="w"\nemail_wu="{WU}"\nwarehouse_id="wh1"\n'
                 f'apprenants={apprenants}\ndepot_public="{DEPOT}"\n')
    return f


# Value: protects=main route --reinitialiser vers reinitialiser, sinon preparer, et rend 7 sur config illisible; fails_when=l'aiguillage est inversé ou le code de config perdu; why_new=main n'est appelé par aucun test; seam=none; no_claim=CLI réelle (faux workspace)
def test_main_aiguille_preparer_reinitialiser_et_config(ws, tmp_path):
    f = _config_toml(tmp_path)
    assert preparer.main(["--session", "s", "--config", str(f), "--reinitialiser", "x@x.fr"]) == 0
    assert any("DROP SCHEMA IF EXISTS formation.`x`" in a for a in ws.appels)
    assert not any("CREATE CATALOG" in a for a in ws.appels)
    ws.appels.clear()
    assert preparer.main(["--session", "s", "--config", str(f)]) == 0
    assert any("CREATE CATALOG" in a for a in ws.appels)
    (tmp_path / "mauvais.toml").write_text("pas = = toml")
    assert preparer.main(["--session", "s", "--config", str(tmp_path / "mauvais.toml")]) == 7


def _acl(*entrees):  # entrees : (clé, nom, [(niveau, hérité)])
    return {"access_control_list": [{k: n, "all_permissions": [{"permission_level": niv, "inherited": h} for niv, h in p]}
                                    for k, n, p in entrees]}


_ADMINS = ("group_name", "admins", [("CAN_MANAGE", False)])
_USERS_LECTURE = ("group_name", "users", [("CAN_READ", False), ("CAN_READ", True)])


def _sans_import(ws):
    return not [a for a in ws.appels if a.startswith(("workspace import", "jobs create"))]


def test_dossier_ouvert_par_heritage_refuse(ws, capsys):
    ws.acl_dossier = _acl(("group_name", "users", [("CAN_READ", False), ("CAN_MANAGE", True)]), _ADMINS)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_import(ws)
    err = capsys.readouterr().err
    assert "dossier /Workspace/formation ouvert : users a CAN_MANAGE (hérité)" in err
    assert "databricks permissions set directories 0" in err


@pytest.mark.parametrize("entree", [("group_name", "equipe", [("CAN_EDIT", False)]),
                                    ("service_principal_name", WU, [("CAN_RUN", False)]),
                                    ("user_name", "a@x.fr", [("CAN_MANAGE", False)])])
def test_dossier_ouvert_autres_principaux_refuse(ws, entree, capsys):
    ws.acl_dossier = _acl(_USERS_LECTURE, _ADMINS, entree)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_import(ws)
    nom = "***" if entree[0].startswith("service") else entree[1]  # le journal masque les UUID
    assert f"ouvert : {nom} a {entree[2][0][0]} (direct)" in capsys.readouterr().err


def test_dossier_ferme_accepte(ws, capsys):
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert "dossier /Workspace/formation en lecture seule pour les apprenants" in capsys.readouterr().err


@pytest.mark.parametrize("sortie", ['{}', '{"access_control_list": [{"group_name": "users"}]}',
                                    '{"access_control_list": [{"all_permissions": []}]}'])
def test_dossier_acl_illisible(ws, monkeypatch, sortie):
    _remplacer(ws, monkeypatch, "permissions get directories", Resultat(0, [[sortie]], ""))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
    assert _sans_import(ws)


# Généré par /gstack-ship (audit de couverture, étape 7).
# Value: protects=seul le groupe `admins` est exempté de la garde, pas un utilisateur ou SP nommé admins;
#   fails_when=l'exemption compare le nom sans le type de principal; why_new=les cas refusés n'ont aucun nom admins;
#   seam=none; no_claim=forme réelle de permissions get (faux workspace)
@pytest.mark.parametrize("cle", ["user_name", "service_principal_name"])
def test_dossier_principal_nomme_admins_non_exempte(ws, cle):
    ws.acl_dossier = _acl(_USERS_LECTURE, _ADMINS, (cle, "admins", [("CAN_MANAGE", False)]))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_import(ws)


def test_preparer_depose_cahiers(ws, capsys):
    assert preparer.preparer(_cfg(["a.b@x.fr"]), "s") == 0
    imp = [a for a in ws.appels if a.startswith("workspace import /Users/a.b@x.fr/formation/L")]
    assert len(imp) == len(list((preparer.RACINE.parent / "labs").glob("*/lab.toml"))) and all("--language SQL" in a for a in imp)
    assert not [a for a in ws.appels if a.startswith("workspace import /Users/") and "--overwrite" in a]
    perm = [a for a in ws.appels if a.startswith("permissions update directories 5151")]
    assert perm and '"user_name": "a.b@x.fr"' in perm[0] and '"CAN_MANAGE"' in perm[0]
    _ordre(ws.appels, "permissions update directories 5151", "workspace import /Users/")
    assert "notebook L01-visite de a_b créé" in capsys.readouterr().err


def test_cahier_deja_present_garde(ws, capsys):
    cfg = _cfg(["x@x.fr"])
    assert preparer.preparer(cfg, "s") == 0
    capsys.readouterr()
    assert preparer.preparer(cfg, "s") == 0
    assert "notebook L01-visite de x déjà présent (gardé)" in capsys.readouterr().err


def test_import_cahier_echec(ws, monkeypatch):
    _remplacer(ws, monkeypatch, "workspace import /Users/x@x.fr/formation/L01", Resultat(4, [], "PERMISSION_DENIED"))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4


def test_etape_illisible_aucun_import(ws, monkeypatch):
    def generer(lab, dossier, s):
        raise preparer.ErreurFormat(f"étape illisible ({lab.id}) : test")
    monkeypatch.setattr(preparer, "generer", generer)
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
    assert not [a for a in ws.appels if a.startswith("workspace import /Users/")]


def test_reinitialiser_recree_cahiers(ws, capsys):
    cfg = _cfg(["x@x.fr"])
    preparer.preparer(cfg, "s")
    ws.appels.clear()
    capsys.readouterr()
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0
    _ordre(ws.appels, "workspace delete /Users/x@x.fr/formation --recursive", "workspace import /Users/x@x.fr/formation/")
    err = capsys.readouterr().err
    assert "dossier formation de x supprimé" in err and "notebook L01-visite de x créé" in err


@pytest.mark.parametrize("message", ["Error: Path (/Users/x@x.fr/formation) doesn't exist.",  # relevé réel 2026-12-09
                                     "RESOURCE_DOES_NOT_EXIST"])
def test_suppression_cahiers_absents(ws, monkeypatch, capsys, message):
    cfg = _cfg(["x@x.fr"])
    _remplacer(ws, monkeypatch, "workspace delete /Users/x@x.fr/formation ", Resultat(1, [], message))
    assert preparer.reinitialiser(cfg, "x@x.fr") == 0
    assert "dossier formation de x absent" in capsys.readouterr().err


def test_suppression_cahiers_echec(ws, monkeypatch):
    _remplacer(ws, monkeypatch, "workspace delete /Users/x@x.fr/formation ", Resultat(4, [], "PERMISSION_DENIED"))
    assert preparer.reinitialiser(_cfg(["x@x.fr"]), "x@x.fr") == 4


def test_supprimer_un_seul_drop_schema(ws):
    preparer.supprimer_objets(_cfg(["x@x.fr"]), "x@x.fr")
    assert sum("DROP SCHEMA" in a for a in ws.appels) == 1


@pytest.mark.parametrize("email", ["..", ".x@y.fr", "a..b@x.fr", "abc"])
def test_identite_ni_email_ni_uuid_refusee(email):
    with pytest.raises(preparer.ErreurFormat):
        preparer.verifier_slugs([email])


def test_identite_email_et_uuid_acceptes():
    preparer.verifier_slugs(["a.b@x.fr", WU])


def test_reinitialiser_generation_avant_suppression(ws, monkeypatch):
    preparer.preparer(_cfg(["x@x.fr"]), "s")
    ws.appels.clear()

    def generer(lab, dossier, s):
        raise preparer.ErreurFormat("étape illisible : test")
    monkeypatch.setattr(preparer, "generer", generer)
    assert preparer.reinitialiser(_cfg(["x@x.fr"]), "x@x.fr") == 7
    assert not [a for a in ws.appels if "delete" in a or "DROP SCHEMA" in a]
