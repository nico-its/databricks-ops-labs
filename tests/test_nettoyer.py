import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import nettoyer  # noqa: E402
import preparer  # noqa: E402
from config import Config  # noqa: E402
from faux_workspace import FauxWorkspace  # noqa: E402

CFG = Config("f", "w", "11111111-2222-3333-4444-555555555555", "wh1", ["x@x.fr"], "https://exemple.invalide/d")


@pytest.fixture
def ws(monkeypatch):
    w = FauxWorkspace()
    w.brancher(monkeypatch, preparer)
    return w


def test_nettoyer_garde_warehouse(ws):
    preparer.preparer(CFG, "s")
    ws.jobs["l06-x"] = (1, {})
    assert nettoyer.nettoyer(CFG, "s", False) == 0
    assert not [a for a in ws.appels if "warehouses delete" in a]
    assert "DROP SCHEMA IF EXISTS formation.`x` CASCADE" in " ".join(ws.appels)
    assert not ws.jobs


def test_nettoyer_orphelins_24h(ws):
    ws.lignes_sql["information_schema.schemata WHERE schema_name LIKE"] = [["lane_vieux", "25"], ["lane_neuf", "1"]]
    ms = lambda h: int((time.time() - h * 3600) * 1000)
    ws.jobs_liste = [{"job_id": 5, "created_time": ms(30), "settings": {"name": "lane-a"}},
                     {"job_id": 6, "created_time": ms(1), "settings": {"name": "lane-b"}},
                     {"job_id": 9, "created_time": ms(30), "settings": {"name": "autre"}}]
    assert nettoyer.nettoyer(CFG, "s", True) == 0
    drops = [a for a in ws.appels if "DROP SCHEMA" in a and "lane_" in a]
    assert len(drops) == 1 and "formation.`lane_vieux`" in drops[0]
    assert "jobs delete 5" in ws.appels
    assert "jobs delete 6" not in ws.appels and "jobs delete 9" not in ws.appels


def test_nettoyer_ignore_created_null(ws, capsys):
    ws.lignes_sql["information_schema.schemata WHERE schema_name LIKE"] = [["lane_x", None]]
    assert nettoyer.nettoyer(CFG, "s", True) == 0
    assert not [a for a in ws.appels if "DROP SCHEMA" in a and "lane_x" in a]
    assert "lane_x" in capsys.readouterr().err
