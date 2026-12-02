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
    (copie / "corriges/01.py").write_text((copie / "corriges/01.sql").read_text())
    (copie / "corriges/01.sql").unlink()
    _modifier(copie, "controles/01.sql", "controles/01.py")
    assert charger_lab(copie).controles[0].sorte == "notebook"
    (copie / "controles/01.sh").write_text("x")
    (copie / "corriges/01.py").unlink()
    (copie / "corriges/01.sh").write_text("x")
    _modifier(copie, "controles/01.py", "controles/01.sh")
    assert charger_lab(copie).controles[0].sorte == "sh"


def test_extension_inconnue(copie):
    (copie / "controles/01.txt").write_text("x")
    _modifier(copie, "controles/01.sql", "controles/01.txt")
    with pytest.raises(ErreurFormat, match="extension inconnue"):
        charger_lab(copie)


def test_corrige_absent(copie):
    (copie / "corriges/01.sql").unlink()
    with pytest.raises(ErreurFormat, match="corrigé absent"):
        charger_lab(copie)


def test_negatif_echec_inexistant(copie):
    _modifier(copie, "echecs = [1]", "echecs = [2]")
    with pytest.raises(ErreurFormat, match=r"contrôles inconnus \[2\]"):
        charger_lab(copie)


def test_jour_invalide(copie):
    _modifier(copie, 'jour = "J1"', 'jour = "J9"')
    with pytest.raises(ErreurFormat, match="jour invalide"):
        charger_lab(copie)


def test_etape_manquante(copie):
    (copie / "etapes/01-a.md").unlink()
    with pytest.raises(ErreurFormat, match="fichier absent"):
        charger_lab(copie)


def test_toml_absent_ou_invalide(tmp_path, copie):
    with pytest.raises(ErreurFormat, match="lab illisible"):
        charger_lab(tmp_path)
    (copie / "lab.toml").write_text("id = ")
    with pytest.raises(ErreurFormat, match="lab illisible"):
        charger_lab(copie)


def test_rendre():
    assert rendre("${schema}.t", {"schema": "formation.abc"}) == "formation.abc.t"
    with pytest.raises(ErreurFormat, match="variable inconnue: x"):
        rendre("${x}", {})


@pytest.mark.parametrize("texte", ["${schema", "a ${ b", "${a-b}"])
def test_rendre_dollar_accolade_restant(texte):
    with pytest.raises(ErreurFormat, match="non fermé"):
        rendre(texte, {"schema": "s"})


def test_controle_en_double(copie):
    with (copie / "lab.toml").open("a") as f:
        f.write('\n[[controles]]\nnumero = 1\nfichier = "controles/01.sql"\n')
    with pytest.raises(ErreurFormat, match="contrôle 1 en double"):
        charger_lab(copie)


def test_corrige_ambigu(copie):
    (copie / "corriges/01.sh").write_text("x")
    with pytest.raises(ErreurFormat, match="corrigé ambigu"):
        charger_lab(copie)


def test_corrige_bak_ignore(copie):
    (copie / "corriges/01.sql.bak").write_text("x")
    assert charger_lab(copie).corriges == {1: copie / "corriges/01.sql"}
    (copie / "corriges/01.sql").unlink()
    with pytest.raises(ErreurFormat, match="corrigé absent"):
        charger_lab(copie)


@pytest.mark.parametrize("ancien,nouveau", [
    ('"etapes/01-a.md"', '"../x.md"'),
    ('"controles/01.sql"', '"../x.sql"'),
    ('"negatifs/01-faux.sql"', '"../x.sql"'),
    ('"etapes/01-a.md"', '"/etc/hosts"'),
])
def test_chemin_hors_lab(copie, ancien, nouveau):
    (copie.parent / "x.md").write_text("x")
    (copie.parent / "x.sql").write_text("x")
    _modifier(copie, ancien, nouveau)
    with pytest.raises(ErreurFormat, match="hors du lab"):
        charger_lab(copie)


@pytest.mark.parametrize("ancien,nouveau,motif", [
    ("duree_min = 10", "duree_min = true", "duree_min"),
    ("duree_min = 10", 'duree_min = "10"', "duree_min"),
    ('droits = ["USE CATALOG formation", ', "droits = [1, ", "droits"),
    ("echecs = [1]", "echecs = [true]", "liste d'entiers"),
    ("echecs = [1]", 'echecs = ["1"]', "liste d'entiers"),
    ("echecs = [1]", "echecs = []", "echecs vide"),
])
def test_types(copie, ancien, nouveau, motif):
    _modifier(copie, ancien, nouveau)
    with pytest.raises(ErreurFormat, match=motif):
        charger_lab(copie)


@pytest.mark.parametrize("id_", ["../x", "l01", "L 1", ""])
def test_id_invalide(copie, id_):
    _modifier(copie, 'id = "MINI"', f'id = "{id_}"')
    with pytest.raises(ErreurFormat, match="id invalide"):
        charger_lab(copie)


def test_attente_ok_s(copie):
    assert charger_lab(copie).attente_ok_s == 0
    _modifier(copie, 'id = "MINI"', 'id = "MINI"\nattente_ok_s = 90')
    assert charger_lab(copie).attente_ok_s == 90
    _modifier(copie, "attente_ok_s = 90", "attente_ok_s = -1")
    with pytest.raises(ErreurFormat, match="attente_ok_s"):
        charger_lab(copie)
    _modifier(copie, "attente_ok_s = -1", 'attente_ok_s = "90"')
    with pytest.raises(ErreurFormat, match="attente_ok_s"):
        charger_lab(copie)


def test_controle_avec_variable(copie):
    (copie / "controles/01.sql").write_text("SELECT '${schema}'")
    with pytest.raises(ErreurFormat, match="contrôle avec variable"):
        charger_lab(copie)


def test_controle_syntaxe_shell_permise(copie):
    (copie / "controles/01.sql").write_text("echo ${DEPOT_PUBLIC:-x} ${HOME}")
    charger_lab(copie)
    (copie / "controles/01.sql").write_text("echo ${depot_public}")
    with pytest.raises(ErreurFormat, match="contrôle avec variable"):
        charger_lab(copie)


def test_motif_negatif(copie):
    assert charger_lab(copie).negatifs[0].motif is None
    _modifier(copie, "echecs = [1]", 'echecs = [1]\nmotif = "raison"')
    assert charger_lab(copie).negatifs[0].motif == "raison"
    for mauvais in ('""', "3"):
        _modifier(copie, 'motif = "raison"' if mauvais == '""' else "motif = " + '""', "motif = " + mauvais)
        with pytest.raises(ErreurFormat, match="motif"):
            charger_lab(copie)
