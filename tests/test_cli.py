import json
import os
import stat
import sys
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
    scenario([{"args_contient": "sql/statements", "dort": 3}, _sql("SUCCEEDED")])
    assert cli.executer_sql("p", "wh", "select 1", delai=0.3).code == 0
    cli._version_ok = False
    scenario([{"args_contient": "sql/statements", "dort": 3}] * 2)
    assert cli.executer_sql("p", "wh", "select 1", delai=0.3).code == 3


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
