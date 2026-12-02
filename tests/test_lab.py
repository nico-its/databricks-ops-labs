import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from config import ErreurFormat  # noqa: E402
from lab import Controle, Negatif, charger_lab, rendre  # noqa: E402

MINI = Path(__file__).resolve().parent / "fixtures" / "lab-mini"


@pytest.fixture
def copie(tmp_path):
    d = tmp_path / "lab"
    shutil.copytree(MINI, d)
    return d


def _modifier(d, ancien, nouveau):
    t = d / "lab.toml"
    assert ancien in t.read_text()
    t.write_text(t.read_text().replace(ancien, nouveau))


def test_charger_mini():
    lab = charger_lab(MINI)
    assert lab.id == "MINI" and lab.jour == "J1" and lab.duree_min == 10
    assert lab.controles == [Controle(1, MINI / "controles/01.sql", "sql")]
    assert lab.corriges == {1: MINI / "corriges/01.sql"}
    assert lab.negatifs == [Negatif(MINI / "negatifs/01-faux.sql", [1])]
    assert lab.droits[1].endswith("${schema}")


def test_sortes(copie):
    (copie / "controles/01.py").write_text("x")
    (copie / "corriges/01.py").write_text("x")
    _modifier(copie, "controles/01.sql", "controles/01.py")
    assert charger_lab(copie).controles[0].sorte == "notebook"
    (copie / "controles/01.sh").write_text("x")
    _modifier(copie, "controles/01.py", "controles/01.sh")
    assert charger_lab(copie).controles[0].sorte == "sh"


def test_extension_inconnue(copie):
    (copie / "controles/01.txt").write_text("x")
    _modifier(copie, "controles/01.sql", "controles/01.txt")
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_corrige_absent(copie):
    (copie / "corriges/01.sql").unlink()
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_negatif_echec_inexistant(copie):
    _modifier(copie, "echecs = [1]", "echecs = [2]")
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_jour_invalide(copie):
    _modifier(copie, 'jour = "J1"', 'jour = "J9"')
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_etape_manquante(copie):
    (copie / "etapes/01-a.md").unlink()
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_toml_absent_ou_invalide(tmp_path, copie):
    with pytest.raises(ErreurFormat):
        charger_lab(tmp_path)
    (copie / "lab.toml").write_text("id = ")
    with pytest.raises(ErreurFormat):
        charger_lab(copie)


def test_rendre():
    assert rendre("${schema}.t", {"schema": "formation.abc"}) == "formation.abc.t"
    with pytest.raises(ErreurFormat):
        rendre("${x}", {})
