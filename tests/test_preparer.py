import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import preparer  # noqa: E402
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
           "permissions set directories 4242", "workspace import /Workspace/formation/notebooks/",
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
