import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))
from cahier import generer  # noqa: E402
from config import ErreurFormat  # noqa: E402
from lab import charger_lab  # noqa: E402

LABS = sorted(p.parent for p in (RACINE / "labs").glob("*/lab.toml"))
SEP = "-- COMMAND ----------"


def _sans_magic(l):
    return "" if l == "-- MAGIC" else l.removeprefix("-- MAGIC ")


@pytest.mark.parametrize("d", LABS, ids=lambda d: d.name)
def test_controle_identique(d):
    lab = charger_lab(d); out = generer(lab, d, "a_b"); c = lab.controles[0]
    texte = c.chemin.read_text(encoding="utf-8")
    if c.sorte == "sql":
        assert out.endswith(SEP + "\n\n" + texte)  # cellule à part entière, octet pour octet
    elif c.sorte == "notebook":
        cellule = out.rsplit(SEP + "\n\n", 1)[1]
        lignes = cellule.splitlines()
        assert lignes[0] == "-- MAGIC %python"
        assert "\n".join(_sans_magic(l) for l in lignes[1:]) == "\n".join(texte.splitlines()[1:])  # sans « # Databricks notebook source »
    else:
        assert "bash labs/" not in out and "exécutez la cellule suivante" not in out  # la commande est dans l'étape
        assert out.rsplit(SEP, 1)[1].strip()  # dernière cellule = celle de l'étape
        assert "controles/01.sh" in out


@pytest.mark.parametrize("d", LABS, ids=lambda d: d.name)
def test_slug_substitue(d):
    lab = charger_lab(d); out = generer(lab, d, "a_b")
    corps = out.rsplit(SEP, 1)[0]
    assert out.startswith("-- Databricks notebook source\n") and "<slug>" not in corps


def _lab(tmp_path, etape):
    (tmp_path / "etapes").mkdir()
    (tmp_path / "controles").mkdir()
    (tmp_path / "corriges").mkdir()
    (tmp_path / "etapes" / "01.md").write_text(etape, encoding="utf-8")
    (tmp_path / "controles" / "01.sql").write_text("SELECT 'OK';\n")
    (tmp_path / "corriges" / "01.sql").write_text("SELECT 1;\n")
    (tmp_path / "lab.toml").write_text(
        'id = "LX"\ntitre = "t"\njour = "J1"\nduree_min = 5\netapes = ["etapes/01.md"]\n'
        'droits = []\n[[controles]]\nnumero = 1\nfichier = "controles/01.sql"\n')
    return charger_lab(tmp_path)


def test_bloc_sql_devient_cellule(tmp_path):
    lab = _lab(tmp_path, "# T\n\n1. Faites :\n\n   ```sql\n   SELECT 1;\n     SELECT 2;\n   ```\n")
    out = generer(lab, tmp_path, "s")
    assert f"{SEP}\n\nSELECT 1;\n  SELECT 2;\n\n{SEP}" in out
    assert "-- MAGIC ```sql" not in out


def test_bloc_sql_editeur_reste_markdown(tmp_path):
    lab = _lab(tmp_path, "# T\n\n```sql editeur\nSELECT 1;\n```\n")
    out = generer(lab, tmp_path, "s")
    assert "-- MAGIC ```sql editeur\n-- MAGIC SELECT 1;\n-- MAGIC ```" in out


def test_bloc_non_ferme(tmp_path):
    lab = _lab(tmp_path, "# T\n\n```sql\nSELECT 1;\n")
    with pytest.raises(ErreurFormat, match="LX"):
        generer(lab, tmp_path, "s")


def test_ancien_jeton_refuse(tmp_path):
    lab = _lab(tmp_path, "# T\n\nUtilisez <votre_schéma>.\n")
    with pytest.raises(ErreurFormat, match="votre_schéma"):
        generer(lab, tmp_path, "s")


def test_a_completer_conserve():
    d = RACINE / "labs" / "L04-grants-audit"
    out = generer(charger_lab(d), d, "a_b")
    assert "<à compléter>;" in out


def test_controle_py_espaces_exacts(tmp_path):
    _lab(tmp_path, "# T\n")
    py = tmp_path / "controles" / "01.py"
    py.write_text("# Databricks notebook source\nx = 1   \n    \nprint(x)\n")
    lab = _lab_py(tmp_path)
    cellule = generer(lab, tmp_path, "s").rsplit(SEP + "\n\n", 1)[1].splitlines()
    assert cellule[1:] == ["-- MAGIC x = 1   ", "-- MAGIC     ", "-- MAGIC print(x)"]


def _lab_py(tmp_path):
    (tmp_path / "corriges" / "01.sql").unlink()
    (tmp_path / "corriges" / "01.py").write_text("x = 1\n")
    t = tmp_path / "lab.toml"
    t.write_text(t.read_text().replace("01.sql", "01.py"))
    return charger_lab(tmp_path)


@pytest.mark.parametrize("d", LABS, ids=lambda d: d.name)
def test_controle_sans_redite(d):
    assert "exécutez la cellule suivante" not in generer(charger_lab(d), d, "a_b")


def test_bloc_sql_vide_sans_cellule(tmp_path):
    lab = _lab(tmp_path, "# T\n\n```sql\n\n```\n")
    out = generer(lab, tmp_path, "s")
    assert out.count(SEP) == 2  # titre Markdown + contrôle, aucune cellule SQL vide


def test_controle_py_sans_entete_garde_premiere_ligne(tmp_path):
    _lab(tmp_path, "# T\n")
    (tmp_path / "controles" / "01.py").write_text("x = 1\nprint(x)\n")
    lab = _lab_py(tmp_path)
    cellule = generer(lab, tmp_path, "s").rsplit(SEP + "\n\n", 1)[1].splitlines()
    assert cellule[1:] == ["-- MAGIC x = 1", "-- MAGIC print(x)"]


# Value: protects=étape disparue après chargement -> ErreurFormat nommant le lab (code 7), pas une trace OSError; fails_when=OSError retiré du except de generer; why_new=seuls bloc non fermé et ancien jeton passent par ce except; seam=none; no_claim=fichier non UTF-8 (UnicodeDecodeError, non couvert)
def test_etape_absente_erreur_format(tmp_path):
    lab = _lab(tmp_path, "# T\n")
    (tmp_path / "etapes" / "01.md").unlink()
    with pytest.raises(ErreurFormat, match=r"étape illisible \(LX\)"):
        generer(lab, tmp_path, "s")


# Value: protects=étape non UTF-8 -> ErreurFormat « étape illisible » (code 7), pas une trace; fails_when=generer n'attrape plus UnicodeDecodeError; why_new=aucun test d'encodage; seam=none; no_claim=none beyond protects
def test_etape_non_utf8_erreur_format(tmp_path):
    lab = _lab(tmp_path, "# T\n")
    (tmp_path / "etapes" / "01.md").write_bytes("# Étape\n".encode("latin-1"))
    with pytest.raises(ErreurFormat, match=r"étape illisible \(LX\)"):
        generer(lab, tmp_path, "s")
