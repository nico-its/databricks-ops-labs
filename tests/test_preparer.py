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
           "CREATE VIEW formation.commun.mon_audit", "CREATE VIEW formation.commun.mes_requetes",
           "CREATE OR REPLACE TABLE formation.commun.evenements", "workspace import",
           "CREATE SCHEMA IF NOT EXISTS formation.a_b",
           "GRANT USE CATALOG ON CATALOG formation TO `a.b@x.fr`",
           "GRANT USE SCHEMA, SELECT ON SCHEMA formation.commun TO `a.b@x.fr`",
           "GRANT ALL PRIVILEGES ON SCHEMA formation.a_b TO `a.b@x.fr`",
           "permissions update warehouses wh1", "jobs create", "permissions update jobs",
           "CREATE SCHEMA IF NOT EXISTS formation.c", "GRANT ALL PRIVILEGES ON SCHEMA formation.c TO `c@x.fr`")
    assert any("GRANT ALL PRIVILEGES ON SCHEMA formation.11111111_2222_3333_4444_555555555555 TO `" + WU
               in a for a in ws.appels)  # le WU de test est préparé aussi
    perm = [a for a in ws.appels if a.startswith("permissions update jobs")]
    assert '"user_name": "a.b@x.fr"' in perm[0] and '"CAN_MANAGE_RUN"' in perm[0]
    assert any('"service_principal_name": "' + WU in a for a in perm)
    job = ws.jobs["l07-a_b"][1]
    assert job["tasks"][0]["notebook_task"]["base_parameters"]["table_source"] == "formation.commun.evenement"


def test_preparer_rejoue_sans_ecraser_job(ws):
    cfg = _cfg(["x@x.fr"])
    assert preparer.preparer(cfg, "s") == 0
    ws.appels.clear()
    assert preparer.preparer(cfg, "s") == 0
    assert not [a for a in ws.appels if "jobs create" in a or "jobs reset" in a or "CREATE" in a
                or "GRANT" in a or "workspace import" in a]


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
    _ordre(ws.appels, "DROP SCHEMA IF EXISTS formation.x CASCADE", "CREATE SCHEMA IF NOT EXISTS formation.x")
    assert "jobs delete 1" in ws.appels and "jobs delete 2" in ws.appels
    assert [a for a in ws.appels if a.startswith("repos delete")] == ["repos delete 7"]
    assert "schema:x" in ws.existe
