"""Appels de la CLI `databricks` : commande, SQL (Statement API) et run de notebook."""
import json
import re
import subprocess
import time
from dataclasses import dataclass

from journal import journal
from sans_secret import sans_secret

CLI_MIN = (1, 28, 0)
OUTIL = "cli"
SONDAGE_NOTEBOOK = 10  # secondes entre deux get-run
ETATS_ECHEC = {"INTERNAL_ERROR", "SKIPPED"}
_version_ok = False  # vérifiée une fois par processus


@dataclass
class Resultat:
    """Code de sortie (0 ok, 1 échec, 3 délai, 4 droits, 5 dépendance), lignes, message filtré."""
    code: int
    lignes: list[list[str]]
    message: str


class _Delai(Exception):
    pass


def _fin(code: int, message: str = "", lignes: list[list[str]] | None = None) -> Resultat:
    message = sans_secret(message)
    if message:
        journal(OUTIL, message)
    return Resultat(code, lignes or [], message)


def _classer(texte: str) -> int:
    """Code de sortie d'une erreur de la CLI ou de la Statement API."""
    if "PERMISSION_DENIED" in texte or "[INSUFFICIENT_PERMISSIONS]" in texte:
        return 4
    if re.search(r"\[(TABLE_OR_VIEW_NOT_FOUND|SCHEMA_NOT_FOUND)\]", texte):
        return 5
    return 1


def _lancer(args: list[str], delai: float) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["databricks", *args], capture_output=True, text=True, timeout=delai)
    except subprocess.TimeoutExpired as e:
        raise _Delai from e


def _verifier_version() -> Resultat | None:
    """None si la CLI est assez récente, sinon le Resultat d'échec (code 5)."""
    global _version_ok
    if _version_ok:
        return None
    try:
        p = _lancer(["--version"], 30)
    except (_Delai, OSError) as e:
        return _fin(5, f"CLI databricks injoignable: {type(e).__name__}")
    m = re.search(r"v?(\d+)\.(\d+)\.(\d+)", p.stdout)
    if not m or tuple(map(int, m.groups())) < CLI_MIN:
        return _fin(5, f"CLI databricks trop ancienne ou illisible (minimum {'.'.join(map(str, CLI_MIN))}): "
                       f"{p.stdout.strip()}")
    _version_ok = True
    return None


def _json(args: list[str], profil: str, delai: float) -> dict:
    """Appel CLI, sortie JSON ; lève _Delai, ou ValueError(texte d'erreur) si échec."""
    p = _lancer([*args, "-p", profil], delai)
    if p.returncode != 0:
        raise ValueError((p.stdout + p.stderr).strip() or f"code {p.returncode}")
    try:
        return json.loads(p.stdout)
    except ValueError as e:
        raise ValueError(f"sortie non JSON: {p.stdout[:200]}") from e


def executer_cmd(profil: str, args: list[str], delai: int = 180) -> Resultat:
    """Lance `databricks <args> -p <profil>` ; `lignes == [[sortie]]`."""
    if (echec := _verifier_version()):
        return echec
    try:
        p = _lancer([*args, "-p", profil], delai)
    except _Delai:
        return _fin(3, f"délai de {delai} s dépassé")
    if p.returncode != 0:
        texte = (p.stdout + p.stderr).strip()
        return _fin(_classer(texte), texte)
    return Resultat(0, [[p.stdout.strip()]], "")


def _statement(profil: str, warehouse_id: str, sql: str, delai: float) -> Resultat:
    fin = time.monotonic() + delai
    corps = json.dumps({"warehouse_id": warehouse_id, "statement": sql, "wait_timeout": "50s"})
    r = _json(["api", "post", "/api/2.0/sql/statements", "--json", corps], profil, delai)
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        if time.monotonic() >= fin:
            raise _Delai
        time.sleep(2)
        r = _json(["api", "get", f"/api/2.0/sql/statements/{r['statement_id']}"], profil,
                  max(fin - time.monotonic(), 1))
    statut = r.get("status", {})
    if statut.get("state") == "SUCCEEDED":
        return Resultat(0, r.get("result", {}).get("data_array", []), "")
    err = statut.get("error", {})
    texte = f"{err.get('error_code', '')} {err.get('message', statut.get('state'))}"
    return _fin(_classer(texte), texte)


def executer_sql(profil: str, warehouse_id: str, sql: str, delai: int = 180) -> Resultat:
    """Exécute `sql` sur l'entrepôt ; une relance sur délai, puis code 3. NULL reste None."""
    if (echec := _verifier_version()):
        return echec
    for essai in (1, 2):
        try:
            return _statement(profil, warehouse_id, sql, delai)
        except _Delai:
            journal(OUTIL, f"délai SQL dépassé (essai {essai}/2)")
        except ValueError as e:
            texte = str(e)
            return _fin(_classer(texte), texte)
    return _fin(3, f"délai de {delai} s dépassé deux fois")


def executer_notebook(profil: str, chemin_workspace: str, parametres: dict[str, str],
                      delai: int = 600) -> Resultat:
    """Soumet un run serverless du notebook, attend l'état terminal ; `lignes == [[sortie]]`."""
    if (echec := _verifier_version()):
        return echec
    fin = time.monotonic() + delai
    corps = json.dumps({"run_name": "labs-outils", "tasks": [{"task_key": "c", "notebook_task": {
        "notebook_path": chemin_workspace, "base_parameters": parametres}}]})
    try:
        run_id = _json(["jobs", "submit", "--no-wait", "-o", "json", "--json", corps], profil, 60)["run_id"]
        while True:
            run = _json(["jobs", "get-run", str(run_id), "-o", "json"], profil, 60)
            etat = run.get("state", {})
            if etat.get("life_cycle_state") in {"TERMINATED"} | ETATS_ECHEC:
                break
            if time.monotonic() >= fin:
                return _fin(3, f"run {run_id} non terminé après {delai} s")
            time.sleep(SONDAGE_NOTEBOOK)
        resultat = etat.get("result_state") or etat["life_cycle_state"]
        if etat["life_cycle_state"] != "TERMINATED" or resultat != "SUCCESS":
            return _fin(1, f"run {run_id} {resultat}: {etat.get('state_message', '')}")
        sortie = _json(["jobs", "get-run-output", str(run["tasks"][0]["run_id"]), "-o", "json"], profil, 60)
        return Resultat(0, [[sortie.get("notebook_output", {}).get("result", "")]], "")
    except _Delai:
        return _fin(3, "délai dépassé pendant l'appel CLI")
    except (ValueError, KeyError) as e:
        texte = str(e)
        return _fin(_classer(texte), texte)
