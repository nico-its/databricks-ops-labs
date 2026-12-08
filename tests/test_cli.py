import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
import cli  # noqa: E402

FAUX = Path(__file__).resolve().parent / "faux_databricks.py"
HOTE = "dbc-9z8y7x6w-5v4u.cloud." + "databricks.com"
VERSION = {"args_contient": "--version", "stdout": "Databricks CLI v1.28.0\n"}


def _sql(state, **extra):
    return {"args_contient": "sql/statements", "stdout": json.dumps(
        {"statement_id": "s1", "status": {"state": state, **extra}, **(
            {"result": {"data_array": [["OK"]]}} if state == "SUCCEEDED" else {})})}


def _erreur(code_err, message):
    return _sql("FAILED", error={"error_code": code_err, "message": message})


@pytest.fixture
def scenario(tmp_path, monkeypatch):
    """Installe le faux `databricks` dans le PATH ; renvoie `poser(entrees, version=True)`."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    exe = bin_ / "databricks"
    exe.write_text(f"#!/bin/sh\nexec {sys.executable} {FAUX} \"$@\"\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(cli, "_version_ok", False)
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    fichier = tmp_path / "scenario.json"
    monkeypatch.setenv("FAUX_DATABRICKS_SCENARIO", str(fichier))
    monkeypatch.setenv("FAUX_DATABRICKS_LOG", str(tmp_path / "appels.log"))

    def poser(entrees, version=True):
        fichier.write_text(json.dumps(([VERSION] if version else []) + entrees))
    return poser


def test_executer_sql_ok(scenario):
    scenario([_sql("SUCCEEDED")])
    assert cli.executer_sql("p", "wh", "select 1") == cli.Resultat(0, [["OK"]], "")


def test_executer_sql_poll(scenario):
    scenario([_sql("PENDING"), {"args_contient": "statements/s1", "stdout": _sql("SUCCEEDED")["stdout"]}])
    assert cli.executer_sql("p", "wh", "select 1").code == 0


@pytest.mark.parametrize("err,msg", [
    ("BAD_REQUEST", "[INSUFFICIENT_PERMISSIONS] Insufficient privileges: x"),
    ("PERMISSION_DENIED", "denied"),
])
def test_executer_sql_droits(scenario, err, msg):
    scenario([_erreur(err, msg)])
    assert cli.executer_sql("p", "wh", "select 1").code == 4


def test_executer_sql_droits_rest(scenario):
    scenario([{"args_contient": "sql/statements", "code": 1,
               "stdout": json.dumps({"error_code": "PERMISSION_DENIED", "message": "no"})}])
    assert cli.executer_sql("p", "wh", "select 1").code == 4


@pytest.mark.parametrize("classe", ["TABLE_OR_VIEW_NOT_FOUND", "SCHEMA_NOT_FOUND"])
def test_executer_sql_dependance(scenario, classe):
    scenario([_erreur("BAD_REQUEST", f"[{classe}] The table or view x cannot be found")])
    assert cli.executer_sql("p", "wh", "select 1").code == 5


def test_executer_sql_relance_une_fois_sur_delai(scenario):
    # Délai pendant le sondage (statement_id connu, annulé) : une relance.
    lent = {"args_contient": "statements/s1", "dort": 3}
    scenario([_sql("PENDING"), lent, {"args_contient": "statements/s1/cancel"}, _sql("SUCCEEDED")])
    assert cli.executer_sql("p", "wh", "select 1", delai=0.3).code == 0
    cli._version_ok = False
    scenario([_sql("PENDING"), lent, {"args_contient": "statements/s1/cancel"}] * 2)
    assert cli.executer_sql("p", "wh", "select 1", delai=0.3).code == 3


def test_executer_sql_delai_du_post_sans_relance(scenario, tmp_path):
    scenario([{"args_contient": "sql/statements", "dort": 3}, _sql("SUCCEEDED")])
    assert cli.executer_sql("p", "wh", "select 1", delai=0.3).code == 3
    posts = [l for l in (tmp_path / "appels.log").read_text().splitlines() if "api post" in l]
    assert len(posts) == 1


def test_executer_sql_erreur_cli_au_sondage_annule(scenario, tmp_path):
    scenario([_sql("PENDING"), {"args_contient": "api get", "code": 1, "stdout": "Error: boom"},
              {"args_contient": "statements/s1/cancel"}])
    assert cli.executer_sql("p", "wh", "select 1").code == 1
    assert _appels(tmp_path) == []  # cancel consommé


def test_executer_sql_sondage_inattendu_annule(scenario, tmp_path):
    scenario([_sql("PENDING"), {"args_contient": "api get", "stdout": "pas du json"},
              {"args_contient": "statements/s1/cancel"}])
    assert cli.executer_sql("p", "wh", "select 1").code == 7
    assert _appels(tmp_path) == []


def test_erreur_cli_filtree(scenario, capsys):
    scenario([{"args_contient": "jobs", "code": 1, "stdout": f"Error: cannot reach {HOTE}"}])
    r = cli.executer_cmd("p", ["jobs", "list"])
    assert r.code == 1 and "databricks.com" not in r.message
    assert "databricks.com" not in capsys.readouterr().err


def test_version_cli_trop_vieille(scenario):
    scenario([{"args_contient": "--version", "stdout": "Databricks CLI v1.2.0\n"}], version=False)
    r = cli.executer_cmd("p", ["jobs", "list"])
    assert r.code == 5 and "1.28.0" in r.message


def _run(state, result):
    return {"args_contient": "get-run ", "stdout": json.dumps(
        {"state": {"life_cycle_state": state, "result_state": result}, "tasks": [{"run_id": 42}]})}


def test_notebook_ok(scenario):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("RUNNING", None), _run("TERMINATED", "SUCCESS"),
              {"args_contient": "get-run-output 42", "stdout": '{"notebook_output": {"result": "fini"}}'}])
    assert cli.executer_notebook("p", "/n", {"a": "b"}) == cli.Resultat(0, [["fini"]], "")


def test_notebook_failed(scenario):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("TERMINATED", "FAILED")])
    r = cli.executer_notebook("p", "/n", {})
    assert r.code == 1 and "FAILED" in r.message


def _appels(tmp_path):
    return json.loads((tmp_path / "scenario.json").read_text())


def test_notebook_timeout_annule_le_run(scenario, tmp_path):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("RUNNING", None),
              {"args_contient": "cancel-run 7"}])
    r = cli.executer_notebook("p", "/n", {}, delai=0)
    assert r.code == 3
    assert _appels(tmp_path) == []  # cancel-run consommé


@pytest.mark.parametrize("etat,res", [("TERMINATED", "TIMEDOUT"), ("INTERNAL_ERROR", None)])
def test_notebook_etats_en_echec(scenario, etat, res):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run(etat, res)])
    r = cli.executer_notebook("p", "/n", {})
    assert r.code == 1 and (res or etat) in r.message


def test_notebook_sans_tasks(scenario):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'},
              {"args_contient": "get-run ", "stdout": json.dumps(
                  {"state": {"life_cycle_state": "TERMINATED", "result_state": "SUCCESS"}})}])
    r = cli.executer_notebook("p", "/n", {})
    assert r.code == 7 and r.message.startswith("réponse CLI inattendue : ") and "tasks" in r.message


def test_cmd_relance_sur_delai(scenario):
    scenario([{"args_contient": "jobs", "dort": 3}, {"args_contient": "jobs", "stdout": "ok\n"}])
    assert cli.executer_cmd("p", ["jobs", "list"], delai=0.3) == cli.Resultat(0, [["ok"]], "")
    cli._version_ok = False
    scenario([{"args_contient": "jobs", "dort": 3}] * 2)
    assert cli.executer_cmd("p", ["jobs", "list"], delai=0.3).code == 3


def test_cmd_code_non_nul(scenario):
    scenario([{"args_contient": "jobs", "code": 1, "stdout": "boom"}])
    r = cli.executer_cmd("p", ["jobs", "list"])
    assert r.code == 1 and r.message == "boom"


@pytest.mark.parametrize("stdout", ['{"status": {"state": "SUCCEEDED"}}', '{"statement_id": "s1"}',
                                    '[1]', 'pas du json',
                                    '{"statement_id": "s1", "status": {"state": "SUCCEEDED"}, "result": null}'])
def test_sql_reponse_inattendue(scenario, stdout):
    scenario([{"args_contient": "sql/statements", "stdout": stdout}])
    r = cli.executer_sql("p", "wh", "select 1")
    assert r.code == 7 and "réponse CLI inattendue" in r.message


def test_sql_succes_sans_result(scenario):
    scenario([{"args_contient": "sql/statements", "stdout": json.dumps(
        {"statement_id": "s1", "status": {"state": "SUCCEEDED"}})}])
    assert cli.executer_sql("p", "wh", "select 1") == cli.Resultat(0, [], "")


def test_sql_resultat_tronque(scenario):
    scenario([{"args_contient": "sql/statements", "stdout": json.dumps(
        {"statement_id": "s1", "status": {"state": "SUCCEEDED"},
         "result": {"data_array": [["1"]], "next_chunk_internal_link": "/x"}})}])
    r = cli.executer_sql("p", "wh", "select 1")
    assert r.code == 7 and r.message == "résultat tronqué : plus d'un bloc"


def test_classe_ailleurs_que_en_tete_ignoree(scenario):
    scenario([_erreur("BAD_REQUEST", "Failed: [INSUFFICIENT_PERMISSIONS] plus loin")])
    assert cli.executer_sql("p", "wh", "select 1").code == 1


def test_version_verifiee_une_fois(scenario, tmp_path):
    scenario([{"args_contient": "jobs", "stdout": "a"}, {"args_contient": "jobs", "stdout": "b"},
              VERSION])  # 2e VERSION en réserve : une re-vérification ne ferait pas échouer l'appel
    assert cli.executer_cmd("p", ["jobs", "list"]).code == 0
    assert cli.executer_cmd("p", ["jobs", "list"]).code == 0
    appels = (tmp_path / "appels.log").read_text().splitlines()
    assert sum("--version" in a for a in appels) == 1


def test_lancer_retire_l_auth_de_l_environnement(monkeypatch):
    """`-p` ne l'emporte pas sur DATABRICKS_TOKEN/HOST : l'environnement est nettoyé."""
    monkeypatch.setenv("DATABRICKS_TOKEN", "x")
    monkeypatch.setenv("DATABRICKS_HOST", "h")
    monkeypatch.setenv("DATABRICKS_CONFIG_FILE", "/f")
    vu = {}

    def popen(*a, **kw):
        vu.update(kw)
        raise OSError("arrêt du test")
    monkeypatch.setattr(cli.subprocess, "Popen", popen)
    with pytest.raises(OSError):
        cli._lancer(["x"], 5)
    assert "DATABRICKS_TOKEN" not in vu["env"] and "DATABRICKS_HOST" not in vu["env"]
    assert vu["env"]["DATABRICKS_CONFIG_FILE"] == "/f"


@pytest.fixture
def cli_bloquee(tmp_path, monkeypatch):
    """Faux `databricks` qui dort 60 s et laisse un petit-enfant tenir stdout ; PID dans `pid`."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    exe = bin_ / "databricks"
    exe.write_text(f"#!/bin/sh\nsleep 60 &\necho $! > {tmp_path / 'pid'}\nsleep 60\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(cli, "_version_ok", True)
    # Veille macOS : time.monotonic (mach_absolute_time) s'arrête, les délais de subprocess aussi.
    monkeypatch.setattr(cli.subprocess, "_time", lambda: 0.0)
    return tmp_path / "pid"


def _mort(pid: int, delai: float = 5.0) -> bool:
    """Vrai si `pid` est mort ou zombie (tué, pas encore réclamé par son parent) avant `delai` s."""
    fin = time.time() + delai
    while True:
        try:
            os.kill(pid, 0)
            with open(f"/proc/{pid}/stat") as f:
                # comm peut contenir espaces et ')' : l'état suit la dernière ')'
                if f.read().rpartition(")")[2].split()[0] == "Z":
                    return True
        except ProcessLookupError:
            return True
        except OSError:  # pas de /proc (macOS) ou disparu entre-temps
            pass
        if time.time() >= fin:
            return False
        time.sleep(0.05)


def _dormeur():
    return subprocess.Popen(["sleep", "30"])


def test_mort_faux_pour_un_processus_vivant():
    p = _dormeur()
    try:
        assert not _mort(p.pid, 0.3)
    finally:
        p.kill()
        p.wait()


def test_mort_vrai_apres_kill():
    p = _dormeur()
    p.kill()
    p.wait()
    assert _mort(p.pid, 1)


@pytest.mark.skipif(not os.path.exists("/proc/self/stat"), reason="pas de /proc")
def test_mort_vrai_pour_un_zombie():
    p = _dormeur()
    p.kill()  # pas de wait : zombie
    try:
        assert _mort(p.pid, 1)
    finally:
        p.wait()


@pytest.mark.parametrize("appel", [lambda: cli.executer_cmd("p", ["x"], delai=1),
                                   lambda: cli.executer_sql("p", "wh", "select 1", delai=1)])
def test_delai_dur_en_temps_mur_groupe_tue(cli_bloquee, appel):
    debut = time.time()
    assert appel().code == 3
    assert time.time() - debut < 2 * 1 + 5  # deux essais de 1 s, plus la marge
    assert _mort(int(cli_bloquee.read_text()))  # petit-enfant tué avec le groupe


def test_sql_delai_annule_le_statement(monkeypatch):
    """Au délai, le statement est annulé (au mieux) avant la relance : rien ne reste à tourner sur l'entrepôt."""
    monkeypatch.setattr(cli, "_version_ok", True)
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    monkeypatch.setattr(cli, "_json", lambda args, profil, delai: {"statement_id": "s1",
                                                                    "status": {"state": "PENDING"}})
    vus = []

    def lancer(args, delai, **kw):
        vus.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")
    monkeypatch.setattr(cli, "_lancer", lancer)
    assert cli.executer_sql("p", "wh", "select 1", delai=0).code == 3
    assert vus == [["api", "post", "/api/2.0/sql/statements/s1/cancel", "-p", "p"]] * 2


def test_cmd_sans_relance_sur_delai(scenario, tmp_path):
    """`relance=False` (commande qui crée) : un seul essai, code 3."""
    scenario([{"args_contient": "jobs", "dort": 3}, {"args_contient": "jobs", "stdout": "ok\n"}])
    assert cli.executer_cmd("p", ["jobs", "create"], delai=0.3, relance=False).code == 3
    assert sum("jobs" in a for a in (tmp_path / "appels.log").read_text().splitlines()) == 1


def test_lancer_sortie_non_utf8():
    p = cli._lancer(["\\377ok\\n"], 5, commande=("printf",), env=dict(os.environ))
    assert p.returncode == 0 and p.stdout == "�ok\n"


def test_executer_script_masque_avant_de_tronquer(tmp_path):
    jeton = "da" + "pi" + "0123456789abcdef" * 2
    s = tmp_path / "s.sh"
    s.write_text(f"printf '%s %s' {'x' * 279} {jeton}\nexit 1\n")
    r = cli.executer_script([str(s)], dict(os.environ), 5)
    assert r.code == 1 and jeton[:12] not in r.message


# Value: protects=CLI databricks absente du PATH rend le code 5, sans exception; fails_when=OSError du lancement n'est plus capturée; why_new=seul le cas « version trop vieille » est testé; seam=none; no_claim=poste réel sans CLI (PATH vidé, pas de vraie installation)
def test_cli_absente_du_path_code_5(scenario, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "vide"))
    r = cli.executer_cmd("p", ["jobs", "list"])
    assert r.code == 5 and "injoignable" in r.message


# Value: protects=l'échec de cancel-run ne masque pas le code 3 du délai; fails_when=un cancel-run non nul change ou fait lever le code; why_new=le test existant n'exerce que l'annulation réussie; seam=none; no_claim=annulation réelle côté workspace (faux CLI)
def test_notebook_timeout_annulation_echouee_garde_code_3(scenario):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("RUNNING", None),
              {"args_contient": "cancel-run 7", "code": 1, "stdout": "refusé"}])
    assert cli.executer_notebook("p", "/n", {}, delai=0).code == 3


# Value: protects=un 'state' de run qui n'est pas un objet donne le code 7; fails_when=la garde isinstance(etat, dict) saute et lève AttributeError; why_new=test_notebook_sans_tasks ne couvre que 'tasks'; seam=none; no_claim=forme réelle des réponses jobs get-run (faux CLI)
def test_notebook_state_mal_forme_code_7(scenario):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'},
              {"args_contient": "get-run ", "stdout": '{"state": "TERMINATED"}'}])
    r = cli.executer_notebook("p", "/n", {})
    assert r.code == 7 and "state" in r.message


def test_notebook_corps_submit_porte_timeout_seconds(scenario, tmp_path):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("TERMINATED", "FAILED")])
    cli.executer_notebook("p", "/n", {}, delai=123)
    submit = next(l for l in (tmp_path / "appels.log").read_text().splitlines() if "submit" in l)
    assert json.loads(submit.split("--json ", 1)[1].rsplit(" -p ", 1)[0])["tasks"][0]["timeout_seconds"] == 123


def test_notebook_erreur_cli_au_get_run_annule(scenario, tmp_path):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'},
              {"args_contient": "get-run ", "code": 1, "stdout": "Error: boom"},
              {"args_contient": "cancel-run 7"}])
    assert cli.executer_notebook("p", "/n", {}).code == 1
    assert _appels(tmp_path) == []


def test_notebook_etat_malforme_annule(scenario, tmp_path):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'},
              {"args_contient": "get-run ", "stdout": '{"state": 3}'},
              {"args_contient": "cancel-run 7"}])
    assert cli.executer_notebook("p", "/n", {}).code == 7
    assert _appels(tmp_path) == []


def test_notebook_get_run_output_en_echec_sans_annulation(scenario, tmp_path):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("TERMINATED", "SUCCESS"),
              {"args_contient": "get-run-output 42", "code": 1, "stdout": "Error: boom"},
              {"args_contient": "cancel-run 7"}])
    assert cli.executer_notebook("p", "/n", {}).code == 1
    assert len(_appels(tmp_path)) == 1  # cancel-run non consommé


def _piege(monkeypatch, motif, exc):
    """Remplace `_lancer` : lève `exc` sur l'appel contenant `motif`, note les autres."""
    reel, vus = cli._lancer, []

    def faux(args, delai):
        if motif in " ".join(args):
            raise exc
        vus.append(list(args))
        return reel(args, delai)
    monkeypatch.setattr(cli, "_lancer", faux)
    return vus


def test_notebook_oserror_au_sondage_annule_le_run(scenario, tmp_path, monkeypatch):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, {"args_contient": "cancel-run 7"}])
    _piege(monkeypatch, "get-run ", OSError("boom"))
    with pytest.raises(OSError):
        cli.executer_notebook("p", "/n", {})
    assert _appels(tmp_path) == []  # cancel-run consommé


def test_statement_interruption_au_sondage_annule(scenario, tmp_path, monkeypatch):
    scenario([_sql("PENDING"), {"args_contient": "statements/s1/cancel"}])
    _piege(monkeypatch, "api get", KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        cli.executer_sql("p", "wh", "select 1")
    assert _appels(tmp_path) == []


def test_notebook_timeout_seconds_entier(scenario, monkeypatch):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("TERMINATED", "FAILED")])
    vus = _piege(monkeypatch, "jamais", OSError())
    cli.executer_notebook("p", "/n", {}, delai=90.0)
    soumission = next(v for v in vus if v[:2] == ["jobs", "submit"])
    corps = json.loads(soumission[soumission.index("--json") + 1])
    t = corps["tasks"][0]["timeout_seconds"]
    assert t == 90 and isinstance(t, int)


# Généré par /gstack-ship (audit de couverture, étape 7).
# Value: protects=un OSError au lancement de l'annulation ne transforme pas le délai du run en exception (code 3);
#   fails_when=_annuler cesse de capturer OSError; why_new=seuls cancel réussi et cancel non nul sont testés;
#   seam=none; no_claim=annulation réelle côté workspace (faux CLI, OSError simulée)
def test_notebook_delai_annulation_oserror_garde_code_3(scenario, monkeypatch):
    scenario([{"args_contient": "submit", "stdout": '{"run_id": 7}'}, _run("RUNNING", None)])
    _piege(monkeypatch, "cancel-run", OSError("boom"))
    assert cli.executer_notebook("p", "/n", {}, delai=0).code == 3


# Généré par /gstack-ship (audit de couverture, étape 7).
# Value: protects=OSError à la soumission (aucun run_id) se propage sans cancel-run sur un run inexistant;
#   fails_when=la garde run_id is None de _annuler_run saute; why_new=les tests BaseException ont tous un run_id;
#   seam=none; no_claim=comportement réel de la CLI à la soumission (faux CLI, OSError simulée)
def test_notebook_oserror_a_la_soumission_sans_annulation(scenario, monkeypatch):
    scenario([])
    vus = _piege(monkeypatch, "submit", OSError("boom"))
    with pytest.raises(OSError):
        cli.executer_notebook("p", "/n", {})
    assert not [v for v in vus if "cancel-run" in v]
