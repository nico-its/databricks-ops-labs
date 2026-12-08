import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from config import Config, ErreurFormat, charger_config  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent


def _toml(d):
    return "".join(f"{k} = {json.dumps(v)}\n" for k, v in d.items())  # JSON valide en TOML ici


COMPLETE = {"profil_formateur": "f", "profil_wu": "w", "email_wu": "e", "warehouse_id": "wh",
            "apprenants": ["a"], "depot_public": "d"}


def test_config_ok(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text(_toml(COMPLETE))
    assert charger_config(p) == Config(**COMPLETE)


def test_config_cle_manquante(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text(_toml({k: v for k, v in COMPLETE.items() if k != "warehouse_id"}))
    with pytest.raises(ErreurFormat):
        charger_config(p)


def test_config_toml_invalide(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text("pas = = toml")
    with pytest.raises(ErreurFormat):
        charger_config(p)


@pytest.mark.parametrize("val", ["a", ["a", 1]])
def test_config_apprenants_mal_formes(tmp_path, val):
    p = tmp_path / "c.toml"
    p.write_text(_toml({**COMPLETE, "apprenants": val}))
    with pytest.raises(ErreurFormat):
        charger_config(p)


def test_config_introuvable(tmp_path):
    with pytest.raises(ErreurFormat):
        charger_config(tmp_path / "absent.toml")


def test_config_exemple_se_charge():
    cfg = charger_config(RACINE / "config.exemple.toml")
    assert cfg.apprenants == ["prenom.nom@exemple.fr"]
    assert cfg.email_wu not in cfg.apprenants  # sinon la garde de la lane refuse (code 4)


@pytest.mark.parametrize("cle", [k for k in COMPLETE if k != "apprenants"])
@pytest.mark.parametrize("val", ["", "  ", 1, ["a"]])
def test_config_champ_chaine_non_vide(tmp_path, cle, val):
    p = tmp_path / "c.toml"
    p.write_text(_toml({**COMPLETE, cle: val}))
    with pytest.raises(ErreurFormat, match=cle):
        charger_config(p)
