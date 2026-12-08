import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import nettoyer  # noqa: E402
import preparer  # noqa: E402
from cli import Resultat  # noqa: E402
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
    assert nettoyer.nettoyer(CFG, "s") == 0
    assert not [a for a in ws.appels if "warehouses delete" in a]
    assert "DROP SCHEMA IF EXISTS formation.`x` CASCADE" in " ".join(ws.appels)
    assert not ws.jobs


def test_nettoyer_continue_apres_une_identite_en_echec(ws, monkeypatch, capsys):
    cfg = Config("f", "w", CFG.email_wu, "wh1", ["x@x.fr", "y@x.fr"], CFG.depot_public)
    preparer.preparer(cfg, "s")
    ws.jobs["l06-x"] = (1, {})
    orig = ws.cmd

    def cmd(profil, args, delai=180, relance=True):
        if args[:3] == ["jobs", "delete", "1"]:
            ws.appels.append(" ".join(args))
            return Resultat(4, [], "refusé")
        return orig(profil, args, delai, relance)
    monkeypatch.setattr(preparer, "executer_cmd", cmd)
    assert nettoyer.nettoyer(cfg, "s") == 4
    assert "sql: DROP SCHEMA IF EXISTS formation.`y` CASCADE" in ws.appels  # identité suivante nettoyée
    assert "identités restantes: x@x.fr" in capsys.readouterr().err


def test_nettoyer_refuse_collision_de_slug(ws):
    assert nettoyer.nettoyer(Config("f", "w", CFG.email_wu, "wh1", ["a.b@x.fr", "a_b@x.fr"], "d"), "s") == 7
    assert ws.appels == []


def test_nettoyer_config_invalide(ws, tmp_path):
    (tmp_path / "c.toml").write_text("pas = = toml")
    assert nettoyer.main(["--session", "s", "--config", str(tmp_path / "c.toml")]) == 7
    assert ws.appels == []


# Value: protects=nettoyer.main lit la config puis supprime les objets de la session et rend 0; fails_when=main n'appelle plus nettoyer ou perd le code; why_new=seul le cas config invalide de main est testé; seam=none; no_claim=CLI réelle (faux workspace)
def test_main_nettoie_la_session(ws, tmp_path):
    preparer.preparer(CFG, "s")
    f = tmp_path / "c.toml"
    f.write_text('profil_formateur="f"\nprofil_wu="w"\nemail_wu="11111111-2222-3333-4444-555555555555"\n'
                 'warehouse_id="wh1"\napprenants=["x@x.fr"]\ndepot_public="https://exemple.invalide/d"\n')
    assert nettoyer.main(["--session", "s", "--config", str(f)]) == 0
    assert "DROP SCHEMA IF EXISTS formation.`x` CASCADE" in " ".join(ws.appels)
