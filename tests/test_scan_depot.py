import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import scan_depot  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
# Valeurs assemblées à l'exécution : le scan ne doit pas se déclencher sur ce fichier.
UUID_F = "00000000-aaaa-bbbb-cccc-" + "dddddddddddd"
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


def _its(local="prenom.nom"):
    return local + "@" + "mail.its" + "group.com"


def test_hote_multi_etiquettes_et_majuscules(tmp_path):
    for h in ("foo.dbc-1.cloud." + "databricks.com", "DBC-1.CLOUD." + "DATABRICKS.COM"):
        assert len(scan_depot.scanner([_fichier(tmp_path, "https://" + h)])) == 1


def test_uuid_nu_tirets_et_soulignes(tmp_path):
    for u in (UUID_F, UUID_F.replace("-", "_"), "ACCOUNT ID is " + UUID_F.upper(), "account " + "x" * 60 + UUID_F):
        assert [t.motif for t in scan_depot.scanner([_fichier(tmp_path, u)])] == ["uuid"], u


def test_uuid_factices_toleres(tmp_path):
    for u in ("00000000-1111-2222-3333-" + "444444444444", "11111111_2222_3333_4444_" + "555555555555",
              "0f1e2d3c-4b5a-6978-8796-" + "a5b4c3d2e1f0", "0F1E2D3C_aaaa_bbbb_cccc_" + "dddddddddddd"):
        assert scan_depot.scanner([_fichier(tmp_path, u)]) == [], u


HEX16 = "0123456789" + "abcdef"


def test_warehouse_id(tmp_path):
    for texte in ("warehouse_id = " + HEX16, "WAREHOUSE " + "x" * 30 + HEX16, "warehouse:\n  " + HEX16):
        t = scan_depot.scanner([_fichier(tmp_path, texte)])
        assert [x.motif for x in t] == ["warehouse"] and t[0].ligne == 1, texte
    assert scan_depot.scanner([_fichier(tmp_path, "warehouse " + "x" * 60 + HEX16)]) == []
    assert scan_depot.scanner([_fichier(tmp_path, "warehouse " + HEX16 + "0")]) == []  # 17 hex : pas un id
    assert scan_depot.scanner([_fichier(tmp_path, 'warehouse_id = "' + "0" * 16 + '"')]) == []  # factice


def test_workspace_id_o(tmp_path):
    t = scan_depot.scanner([_fichier(tmp_path, "https://h/?o=" + "1234567890")])
    assert [x.motif for x in t] == ["workspace"]
    assert scan_depot.scanner([_fichier(tmp_path, "?o=abc")]) == []


def test_hote_its_nu(tmp_path):
    for h in ("intranet.its" + "group.com", "https://its" + "group.com/x", "A.ITS" + "GROUP.COM"):
        assert [x.motif for x in scan_depot.scanner([_fichier(tmp_path, h)])] == ["its"], h


def test_dapi_dose_casse_et_underscore(tmp_path):
    for jeton in ("x_" + "dapi" + "0123456789abcdef0123456789abcdef", "DAPI" + "0123456789ABCDEF0123456789ABCDEF",
                  "Dose" + "0123456789abcdef"):
        assert len(scan_depot.scanner([_fichier(tmp_path, jeton)])) >= 1


def test_sous_domaine_its(tmp_path):
    assert len(scan_depot.scanner([_fichier(tmp_path, _its())])) == 1


def test_exemption_limitee_a_la_fixture(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_depot, "RACINE", tmp_path)
    (tmp_path / "tests").mkdir()
    f = tmp_path / "tests" / "test_sans_secret.py"
    f.write_text("-----BEGIN PRIVATE " + "KEY-----\n")
    assert scan_depot.scanner([f]) == []
    f.write_text("x = '" + "dapi" + "0123456789abcdef0123456789abcdef'\n")
    assert len(scan_depot.scanner([f])) == 1
    g = tmp_path / "autre.py"
    g.write_text("-----BEGIN PRIVATE " + "KEY-----\n")
    assert len(scan_depot.scanner([g])) == 1


def test_exemption_via_stdin_git_log(monkeypatch):
    import io
    diff = "+++ b/tests/test_sans_secret.py\n+-----BEGIN PRIVATE " + "KEY-----\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(diff))
    assert scan_depot.main(["--stdin"]) == 0


def test_chemin_illisible_code_7(tmp_path):
    assert scan_depot.main([str(tmp_path / "absent.txt")]) == 7


def test_exemple_reel_non_tolere(tmp_path, monkeypatch):
    # une vraie valeur écrite dans config.exemple.toml reste une trouvaille
    f = tmp_path / "config.exemple.toml"
    f.write_text('hote = "https://' + "abc.cloud." + 'databricks.com"\n')
    assert len(scan_depot.scanner([f])) == 1
