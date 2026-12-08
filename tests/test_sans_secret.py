"""Tests de sans_secret (porté d'un dépôt modèle interne, plus motifs Databricks)."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from sans_secret import sans_secret  # noqa: E402

UUID_T = "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"


def test_cles_sensibles():
    x = {"Password": 1, "TOKEN": 2, "access_token": 3, "refresh_token": 4, "secret": 5,
         "Kubeconfig": 6, "ok": [{"password": 7, "id": "a"}]}
    assert sans_secret(x) == {"ok": [{"id": "a"}]}


def test_fragments():
    x = {"previewPassword": 1, "adminCredentials": 2, "apiKey": 3,
         "x": {"client_secret_id": 4}, "tokenType": 5, "id": "a"}
    assert sans_secret(x) == {"x": {}, "id": "a"}


def test_url_identifiants():
    x = {"url": "https://u:mdp@h.io/x", "l": ["http://a:b@c"], "n": 3, "s": "pas d'url"}
    assert sans_secret(x) == {
        "url": "https://***@h.io/x", "l": ["http://***@c"], "n": 3, "s": "pas d'url"}


@pytest.mark.parametrize("cle", ["privateKey", "x-api-key", "API_KEY", "passphrase", "pwd",
                                 "Authorization", "cookie", "bearerValue", "jwt", "accessKey",
                                 "passwd", "kube_config", "tls.key", "ssh_key", "id_rsa", "ca.key",
                                 "pass", "auth", "mdp", "motDePasse", "signature", "sig", "otp",
                                 "DB_PASS", "basicAuth", "MYSQL_ROOT_PASS", ".dockerconfigjson"])
def test_cles_normalisees(cle):
    assert sans_secret({cle: "x", 7: "y"}) == {7: "y"}


@pytest.mark.parametrize("texte,attendu", [
    ("a https://u:p@h b ssh://g@h2", "a https://***@h b ssh://***@h2"),
    ("HTTPS://u:p@h", "HTTPS://***@h"),
    ("https://u:pa/ss@h.io", "https://***@h.io"),
    ("https://u:p@ss@h.io/x", "https://***@h.io/x"),
    ("git@github.com:o/r", "git@github.com:o/r"),
    ("https://h.io/x?token=abc&n=1", "https://h.io/x?token=***&n=1"),
    ("u?a=1&Password=x#f", "u?a=1&Password=***"),
    ("https://u:" + "p" * 600 + "@h/", "https://***@h/"),
    ("password=hunter2", "password=***"),
    ("x?q=1\nTOKEN=abc fin", "x?q=1\nTOKEN=*** fin"),
    ("Authorization: Bearer xyz.abc", "Authorization: ***"),
    ("en-tete Bearer xyz.abc", "en-tete Bearer ***"),
    ("credentials=S3 auth=S3 sig=S3 mdp=S3", "credentials=*** auth=*** sig=*** mdp=***"),
    ("design=ok passed=true", "design=ok passed=true"),
    ("n" * 70 + "_PASSWORD=S3", "n" * 70 + "_PASSWORD=***"),
    ("a -----BEGIN RSA PRIVATE KEY-----\nMIIab+/=\n-----END RSA PRIVATE KEY----- b",
     "a -----BEGIN RSA PRIVATE KEY-----***-----END RSA PRIVATE KEY----- b"),
    ("jeton eyJhbGc.eyJzdWI.c2ln-_x fin", "jeton *** fin"),
    ("eyJ seul", "eyJ seul"),
    ("https://h/x?id=1&key=abc", "https://h/x?id=1&key=***"),
    ("a=1;password=S3", "a=1;password=***"),
    ("user=bob,password=S3", "user=bob,password=***"),
    ("next=/cb?access_token=S3", "next=/cb?access_token=***"),
    ("--from-literal=password=S3 fin", "--from-literal=password=*** fin"),
    ("password=ab#cd", "password=***"),
    ("DB_PASS=S3", "DB_PASS=***"),
    ("-----BEGIN RSA PRIVATE KEY-----\nProc-Type: 4,ENCRYPTED\n\nCORPS\n-----END RSA PRIVATE KEY-----",
     "-----BEGIN RSA PRIVATE KEY-----***-----END RSA PRIVATE KEY-----"),
    ("-----BEGIN PGP PRIVATE KEY BLOCK-----\nCORPS\n-----END PGP PRIVATE KEY BLOCK-----",
     "-----BEGIN PGP PRIVATE KEY BLOCK-----***-----END PGP PRIVATE KEY BLOCK-----"),
    ("-----BEGIN PRIVATE KEY-----\nCORPS sans fin", "-----BEGIN PRIVATE KEY-----***"),
    ("stringData:\n  password: S3\n  user: bob", "stringData:\n  password: ***\n  user: bob"),
    ('{"token": "S3", "n": 1}', '{"token": "***", "n": 1}'),
    ("Authorization: Basic dXNlcg==", "Authorization: ***"),
    ("x-api-key: S3", "x-api-key: ***"),
    ("https://h:443/x", "https://h:443/x"),
    ("cle AKIAABCDEFGHIJKLMNOP et ghp_" + "a" * 36 + " fin", "cle *** et *** fin"),
])
def test_chaines(texte, attendu):
    assert sans_secret(texte) == attendu


def test_paires_nom_valeur_et_tuples():
    x = ({"name": "DB_PASSWORD", "value": "x"}, {"key": "ok", "value": "v"})
    assert sans_secret(x) == [{"name": "DB_PASSWORD", "value": "***"}, {"key": "ok", "value": "v"}]
    assert sans_secret({"Key": "password", "Value": "x"}) == {"Key": "password", "Value": "***"}
    assert sans_secret({"name": "db", "key": "dsn", "value": "x"}) == {
        "name": "db", "key": "dsn", "value": "***"}
    assert sans_secret({"name": "password", "Value": "a", "value": "b"}) == {
        "name": "password", "Value": "***", "value": "***"}


def test_objet_secret_kubernetes():
    x = {"kind": "Secret", "metadata": {"name": "reg"},
         "data": {".dockerconfigjson": "S3", "username": "S3", "tls.crt": "S3"},
         "stringData": {"user": "S3"}}
    assert sans_secret(x) == {
        "kind": "Secret", "metadata": {"name": "reg"},
        "data": {"username": "***", "tls.crt": "***"}, "stringData": {"user": "***"}}


@pytest.mark.parametrize("texte", ["a" * 200_000, "://" * 70_000, "?" + "k" * 200_000,
                                   ("x://" + "b" * 50) * 5000, "-eyJ" * 50_000, "eyJ." * 50_000,
                                   "-----BEGIN PRIVATE KEY-----" * 7_000, " a" * 100_000,
                                   ";" + "k" * 300 + "=" * 1000, "a=" * 100_000, "a: " * 70_000,
                                   "-----BEGIN PRIVATE KEY-----" * 7_000 + "-----END",
                                   "ghp_" * 50_000, '"a"' * 70_000, "dose" * 50_000,
                                   "a-" * 100_000, "0123456789abcdef-" * 20_000])
def test_temps_lineaire(texte):
    debut = time.monotonic()
    sans_secret(texte)
    assert time.monotonic() - debut < 1


def test_hote_databricks():
    r = sans_secret("https://dbc-1a2b3c4d-5e6f.cloud.databricks.com/x")
    assert "dbc-1a2b3c4d-5e6f" not in r


def test_jeton_databricks():
    assert "dapi0123" not in sans_secret("token " + "dapi" + "0123456789abcdef0123456789abcdef")
    assert "dose0123" not in sans_secret("s " + "dose" + "0123456789abcdef")


def test_uuid_tirets_et_soulignes():
    assert UUID_T not in sans_secret("formation." + UUID_T)
    assert "0f1e2d3c_4b5a" not in sans_secret("formation." + UUID_T.replace("-", "_"))
    assert sans_secret({"schema": "formation." + UUID_T}) == {"schema": "formation.***"}


def test_hote_multi_etiquettes_et_majuscules():
    assert "dbc-1" not in sans_secret("https://foo.dbc-1.cloud." + "databricks.com/x")
    assert "DBC-1" not in sans_secret("https://DBC-1.CLOUD." + "DATABRICKS.COM/x")


def test_dapi_dose_casse_et_underscore():
    assert "0123456789abcdef0123" not in sans_secret("x_" + "dapi" + "0123456789abcdef0123456789abcdef")
    assert "0123456789ABCDEF0123" not in sans_secret("DAPI" + "0123456789ABCDEF0123456789ABCDEF")
    assert "0123456789abcdef" not in sans_secret("Dose" + "0123456789abcdef")
