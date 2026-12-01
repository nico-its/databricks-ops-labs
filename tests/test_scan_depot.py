import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import scan_depot  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
# Valeurs assemblées à l'exécution : le scan ne doit pas se déclencher sur ce fichier.
UUID_F = "00000000-1111-2222-3333-" + "444444444444"
EMAIL = "x@its" + "group.com"
HOTE = "dbc-9z8y7x6w-5v4u.cloud." + "databricks.com"


def _fichier(tmp_path, texte):
    f = tmp_path / "f.txt"
    f.write_text(texte + "\n")
    return f


def test_uuid_de_compte(tmp_path):
    t = scan_depot.scanner([_fichier(tmp_path, "account_id=" + UUID_F)])
    assert len(t) == 1 and t[0].ligne == 1


def test_email_its(tmp_path):
    assert len(scan_depot.scanner([_fichier(tmp_path, EMAIL)])) == 1


def test_domaine_nu_sans_trouvaille(tmp_path):
    assert scan_depot.scanner([_fichier(tmp_path, "la regle vise @its" + "group.com")]) == []


def test_email_avec_partie_locale(tmp_path):
    assert len(scan_depot.scanner([_fichier(tmp_path, "prenom.nom" + "@its" + "group.com")])) == 1


def test_hote(tmp_path):
    assert len(scan_depot.scanner([_fichier(tmp_path, HOTE)])) == 1


def test_config_exemple_propre():
    assert scan_depot.scanner([RACINE / "config.exemple.toml"]) == []


def test_main_code_6(tmp_path):
    assert scan_depot.main([str(_fichier(tmp_path, EMAIL))]) == 6


def test_main_propre(tmp_path):
    assert scan_depot.main([str(_fichier(tmp_path, "rien"))]) == 0


def test_main_stdin(monkeypatch):
    import io
    monkeypatch.setattr(sys, "stdin", io.StringIO(EMAIL + "\n"))
    assert scan_depot.main(["--stdin"]) == 6
