# Databricks notebook source
# Contrôle L07 : le dernier run de l07-<slug> a réussi après un run en échec, et le ticket donne la cause.
from databricks.sdk import WorkspaceClient
import re


def resultat(r):
    return r.state.result_state.value if r.state and r.state.result_state else None


def verifier():
    w = WorkspaceClient()
    s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
    jobs = list(w.jobs.list(name=f"l07-{s}"))
    if not jobs:
        return f"KO : job l07-{s} introuvable"
    runs = list(w.jobs.list_runs(job_id=jobs[0].job_id, limit=25))  # du plus récent au plus ancien
    if not runs:
        return "KO : aucun run"
    if runs[0].state.life_cycle_state.value not in ("TERMINATED", "INTERNAL_ERROR", "SKIPPED"):  # un échec de tâche peut finir en INTERNAL_ERROR
        return "KO : dernier run pas terminé"
    if resultat(runs[0]) != "SUCCESS":
        return "KO : dernier run en échec"
    if not any(resultat(r) == "FAILED" for r in runs[1:]):
        return "KO : aucun run en échec avant le run réussi"
    if not spark.catalog.tableExists(f"formation.{s}.l07_ticket"):
        return "KO : table l07_ticket absente"
    if not spark.sql(f"SELECT 1 FROM formation.{s}.l07_ticket WHERE trim(cause) <> ''").collect():
        return "KO : ticket sans cause"
    return "OK"


try:
    sortie = verifier()
except Exception as e:  # le contrôle ne lève jamais sur un état incomplet
    sortie = f"KO : contrôle impossible ({type(e).__name__})"
dbutils.notebook.exit(sortie)
