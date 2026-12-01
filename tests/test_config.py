import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from config import Config, ErreurFormat, charger_config  # noqa: E402

COMPLETE = {"profil_formateur": "f", "profil_wu": "w", "email_wu": "e", "warehouse_id": "wh",
            "apprenants": ["a"], "depot_public": "d"}


def test_config_ok(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(COMPLETE))
    assert charger_config(p) == Config(**COMPLETE)


def test_config_cle_manquante(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({k: v for k, v in COMPLETE.items() if k != "warehouse_id"}))
    with pytest.raises(ErreurFormat):
        charger_config(p)


def test_config_racine_pas_objet(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("[1]")
    with pytest.raises(ErreurFormat):
        charger_config(p)


@pytest.mark.parametrize("val", ["a", ["a", 1], None])
def test_config_apprenants_mal_formes(tmp_path, val):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({**COMPLETE, "apprenants": val}))
    with pytest.raises(ErreurFormat):
        charger_config(p)
