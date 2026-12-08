# Databricks notebook source
# Contrôle L06 : le job l06-<slug> a 2 tâches chaînées, des relances, une alerte, une planification en pause et un run réussi.
from databricks.sdk import WorkspaceClient
import re


def verifier():
    w = WorkspaceClient()
    s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
    jobs = list(w.jobs.list(name=f"l06-{s}"))
    if not jobs:
        return f"KO : job l06-{s} introuvable"
    j = w.jobs.get(jobs[0].job_id)
    taches = j.settings.tasks or []
    if len(taches) != 2:
        return f"KO : {len(taches)} tâche(s) au lieu de 2"
    a, b = taches
    if a.depends_on:  # a est la tâche sans dépendance, b doit en dépendre
        a, b = b, a
    if not any(d.task_key == a.task_key for d in (b.depends_on or [])):
        return "KO : la seconde tâche ne dépend pas de la première"
    if a.max_retries != 2:
        return f"KO : max_retries de la première tâche = {a.max_retries}"
    if not (j.settings.email_notifications and j.settings.email_notifications.on_failure):
        return "KO : aucune alerte email on_failure au niveau du job (Job notifications, pas de la tâche)"
    pl = j.settings.schedule
    if pl is None:
        return "KO : aucune planification"
    if pl.pause_status is None or pl.pause_status.value != "PAUSED":
        return "KO : planification non en pause"
    if not any(r.state and r.state.result_state and r.state.result_state.value == "SUCCESS"
               for r in w.jobs.list_runs(job_id=j.job_id, limit=25)):
        return "KO : aucun run réussi"
    return "OK"


try:
    resultat = verifier()
except Exception as e:  # le contrôle ne lève jamais sur un état incomplet
    resultat = f"KO : contrôle impossible ({type(e).__name__})"
dbutils.notebook.exit(resultat)
