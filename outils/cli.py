"""Appels de la CLI `databricks` : commande, SQL (Statement API) et run de notebook."""
import json
import os
import re
import signal
import subprocess
import threading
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
    lignes: list[list[str | None]]
    message: str


class _Delai(Exception):
    pass


class _Inattendu(Exception):
    """Réponse de la CLI hors format attendu (code 7)."""


def _fin(code: int, message: str = "", lignes: list[list[str | None]] | None = None) -> Resultat:
    message = sans_secret(message)
    if message:
        journal(OUTIL, message)
    return Resultat(code, lignes or [], message)


def _classer(code_err: str, message: str) -> int:
    """Code de sortie : classe SQL entre crochets en tête de `message`, ou `PERMISSION_DENIED`."""
    if code_err == "PERMISSION_DENIED" or re.match(r"\s*\[INSUFFICIENT_PERMISSIONS\]", message):
        return 4
    if re.match(r"\s*\[(TABLE_OR_VIEW_NOT_FOUND|SCHEMA_NOT_FOUND)\]", message):
        return 5
    return 1


def _classer_texte(texte: str) -> int:
    """Comme _classer, sur un texte d'erreur de la CLI (JSON d'erreur REST ou texte brut)."""
    try:
        e = json.loads(texte)
        if isinstance(e, dict):
            return _classer(str(e.get("error_code", "")), str(e.get("message", "")))
    except ValueError:
        pass
    return _classer("", texte)


def env_sans_auth() -> dict[str, str]:
    """Environnement sans `DATABRICKS_*` (sauf CONFIG_FILE) : l'auth par variable l'emporte sur `-p`."""
    return {k: v for k, v in os.environ.items()
            if not k.startswith("DATABRICKS_") or k == "DATABRICKS_CONFIG_FILE"}


def _lancer(args: list[str], delai: float, commande: tuple[str, ...] = ("databricks",),
            env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Lance `commande args` (la CLI par défaut) ; au-delà de `delai` secondes de temps mur, tue son groupe et lève _Delai.

    Temps mur et non `timeout=` : sous macOS l'horloge monotone de subprocess s'arrête pendant la
    veille, un délai de 180 s y a duré ~1 h. Le groupe est tué pour qu'aucun descendant ne garde
    les tubes ouverts.
    """
    p = subprocess.Popen([*commande, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, errors="replace", env=env if env is not None else env_sans_auth(), start_new_session=True)
    sorties: dict[str, str] = {}
    lecteurs = [threading.Thread(target=lambda n=n, f=f: sorties.__setitem__(n, f.read()), daemon=True)
                for n, f in (("out", p.stdout), ("err", p.stderr))]
    for t in lecteurs:
        t.start()
    fin = time.time() + delai
    while any(t.is_alive() for t in lecteurs) or p.poll() is None:
        if time.time() >= fin:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            raise _Delai
        for t in lecteurs:
            t.join(0.05)
    return subprocess.CompletedProcess(p.args, p.returncode, sorties["out"], sorties["err"])


def executer_script(args: list[str], env: dict[str, str], delai: float) -> Resultat:
    """Lance `bash args` avec `env` ; code 3 au-delà de `delai` s (groupe tué), 1 si non nul.

    `lignes == [[première ligne de stdout]]`. En échec, le message est masqué puis tronqué à 300
    caractères : tronquer d'abord laisserait lisible le début d'un secret coupé à la limite.
    """
    try:
        p = _lancer(args, delai, commande=("bash",), env=env)
    except _Delai:
        return Resultat(3, [], f"délai de {delai} s dépassé")
    if p.returncode:
        return Resultat(1, [], sans_secret((p.stdout + p.stderr).strip())[:300])
    return Resultat(0, [[p.stdout.splitlines()[0] if p.stdout.strip() else ""]], "")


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
    """Appel CLI, sortie JSON objet ; lève _Delai, ValueError(texte d'erreur) ou _Inattendu."""
    p = _lancer([*args, "-p", profil], delai)
    if p.returncode != 0:
        raise ValueError((p.stdout + p.stderr).strip() or f"code {p.returncode}")
    try:
        r = json.loads(p.stdout)
    except ValueError as e:
        raise _Inattendu(f"sortie non JSON: {p.stdout[:200]}") from e
    if not isinstance(r, dict):
        raise _Inattendu(f"objet JSON attendu, reçu {type(r).__name__}")
    return r


def _cle(d: dict, cle: str):
    if cle not in d:
        raise _Inattendu(f"clé '{cle}'")
    return d[cle]


def _inattendu(e: _Inattendu) -> Resultat:
    return _fin(7, f"réponse CLI inattendue : {e}")


def executer_cmd(profil: str, args: list[str], delai: int = 180, relance: bool = True) -> Resultat:
    """Lance `databricks <args> -p <profil>` ; `lignes == [[sortie]]`. Une relance sur délai.

    Une commande qui crée passe `relance=False` : un délai rend alors le code 3 sans second essai.
    """
    if (echec := _verifier_version()):
        return echec
    essais = (1, 2) if relance else (1,)
    for essai in essais:
        try:
            p = _lancer([*args, "-p", profil], delai)
        except _Delai:
            journal(OUTIL, f"délai dépassé (essai {essai}/{len(essais)})")
            continue
        if p.returncode != 0:
            texte = (p.stdout + p.stderr).strip()
            return _fin(_classer_texte(texte), texte)
        return Resultat(0, [[p.stdout.strip()]], "")
    return _fin(3, f"délai de {delai} s dépassé ({len(essais)} essai(s))")


def _statut(r: dict) -> dict:
    statut = _cle(r, "status")
    if not isinstance(statut, dict):
        raise _Inattendu("'status' n'est pas un objet")
    return statut


def _statement(profil: str, warehouse_id: str, sql: str, delai: float) -> Resultat:
    fin = time.time() + delai
    corps = json.dumps({"warehouse_id": warehouse_id, "statement": sql, "wait_timeout": "50s"})
    try:
        r = _json(["api", "post", "/api/2.0/sql/statements", "--json", corps], profil, delai)
    except _Delai:
        # Pas de statement_id : rien à annuler, et une relance pourrait exécuter deux fois le SQL.
        journal(OUTIL, "délai SQL dépassé sur la soumission, pas de relance")
        return _fin(3, f"délai de {delai} s dépassé à la soumission SQL")
    id_ = _cle(r, "statement_id")
    try:
        while _statut(r).get("state") in ("PENDING", "RUNNING"):
            if time.time() >= fin:
                raise _Delai
            time.sleep(2)
            r = _json(["api", "get", f"/api/2.0/sql/statements/{id_}"], profil, max(fin - time.time(), 1))
    except _Delai:
        # Sans annulation, la relance laisserait tourner deux fois la même requête sur l'entrepôt.
        _annuler(profil, f"statement {id_}", ["api", "post", f"/api/2.0/sql/statements/{id_}/cancel"])
        raise
    except (_Inattendu, ValueError):
        # Même raison : ne pas laisser la requête tourner sur l'entrepôt.
        _annuler(profil, f"statement {id_}", ["api", "post", f"/api/2.0/sql/statements/{id_}/cancel"])
        raise
    except BaseException:
        # OSError, interruption clavier : même raison, puis on propage tel quel.
        _annuler(profil, f"statement {id_}", ["api", "post", f"/api/2.0/sql/statements/{id_}/cancel"])
        raise
    statut = _statut(r)
    if statut.get("state") == "SUCCEEDED":
        res = r.get("result", {})
        if not isinstance(res, dict):
            raise _Inattendu("'result' n'est pas un objet")
        if res.get("next_chunk_internal_link"):
            return _fin(7, "résultat tronqué : plus d'un bloc")
        return Resultat(0, res.get("data_array", []), "")
    err = statut.get("error", {})
    if not isinstance(err, dict):
        raise _Inattendu("'status.error' n'est pas un objet")
    message = str(err.get("message", statut.get("state")))
    return _fin(_classer(str(err.get("error_code", "")), message), message)


def executer_sql(profil: str, warehouse_id: str, sql: str, delai: int = 180) -> Resultat:
    """Exécute `sql` sur l'entrepôt ; une relance sur délai, puis code 3. NULL reste None."""
    if (echec := _verifier_version()):
        return echec
    for essai in (1, 2):
        try:
            return _statement(profil, warehouse_id, sql, delai)
        except _Delai:
            journal(OUTIL, f"délai SQL dépassé (essai {essai}/2)")
        except _Inattendu as e:
            return _inattendu(e)
        except ValueError as e:
            texte = str(e)
            return _fin(_classer_texte(texte), texte)
    return _fin(3, f"délai de {delai} s dépassé deux fois")


def _annuler(profil: str, quoi: str, args: list[str]) -> None:
    """Annule `quoi` par `databricks args` (au mieux, sans relance) pour ne pas laisser tourner de calcul."""
    journal(OUTIL, f"annulation du {quoi}")
    try:
        p = _lancer([*args, "-p", profil], 60)
        if p.returncode != 0:
            journal(OUTIL, f"annulation du {quoi} échouée: {sans_secret((p.stdout + p.stderr).strip())}")
    except (_Delai, OSError) as e:
        journal(OUTIL, f"annulation du {quoi} échouée: {type(e).__name__}")


def _annuler_run(profil: str, run_id, fini: bool) -> None:
    """Annule le run soumis, sauf si aucun run n'existe ou si son état terminal a été vu."""
    if run_id is not None and not fini:
        _annuler(profil, f"run {run_id}", ["jobs", "cancel-run", str(run_id)])


def executer_notebook(profil: str, chemin_workspace: str, parametres: dict[str, str],
                      delai: int = 600) -> Resultat:
    """Soumet un run serverless du notebook, attend l'état terminal ; `lignes == [[sortie]]`.

    Pas de relance sur délai : le run est annulé (au mieux) et le code est 3.
    """
    if (echec := _verifier_version()):
        return echec
    fin = time.time() + delai
    corps = json.dumps({"run_name": "labs-outils", "tasks": [{"task_key": "c", "notebook_task": {
        "notebook_path": chemin_workspace, "base_parameters": parametres},
        "timeout_seconds": int(delai)}]})
    run_id = None
    fini = False  # état terminal vu : plus rien à annuler
    try:
        run_id = _cle(_json(["jobs", "submit", "--no-wait", "-o", "json", "--json", corps], profil, 60),
                      "run_id")
        while True:
            run = _json(["jobs", "get-run", str(run_id), "-o", "json"], profil, 60)
            etat = run.get("state", {})
            if not isinstance(etat, dict):
                raise _Inattendu("'state' n'est pas un objet")
            if etat.get("life_cycle_state") in {"TERMINATED"} | ETATS_ECHEC:
                fini = True
                break
            if time.time() >= fin:
                _annuler(profil, f"run {run_id}", ["jobs", "cancel-run", str(run_id)])
                return _fin(3, f"run {run_id} non terminé après {delai} s")
            time.sleep(SONDAGE_NOTEBOOK)
        resultat = etat.get("result_state") or etat["life_cycle_state"]
        if etat["life_cycle_state"] != "TERMINATED" or resultat != "SUCCESS":
            return _fin(1, f"run {run_id} {resultat}: {etat.get('state_message', '')}")
        taches = _cle(run, "tasks")
        if not isinstance(taches, list) or not taches or not isinstance(taches[0], dict):
            raise _Inattendu("clé 'tasks' vide ou mal formée")
        sortie = _json(["jobs", "get-run-output", str(_cle(taches[0], "run_id")), "-o", "json"], profil, 60)
        res = sortie.get("notebook_output", {})
        if not isinstance(res, dict):
            raise _Inattendu("'notebook_output' n'est pas un objet")
        return Resultat(0, [[res.get("result", "")]], "")
    except _Delai:
        _annuler_run(profil, run_id, fini)
        return _fin(3, "délai dépassé pendant l'appel CLI")
    except _Inattendu as e:
        _annuler_run(profil, run_id, fini)
        return _inattendu(e)
    except ValueError as e:
        _annuler_run(profil, run_id, fini)
        texte = str(e)
        return _fin(_classer_texte(texte), texte)
    except BaseException:
        # OSError, interruption clavier : annuler le run (sauf état terminal vu), puis propager.
        _annuler_run(profil, run_id, fini)
        raise
