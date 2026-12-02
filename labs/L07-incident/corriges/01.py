# Databricks notebook source
# Corrigé L07 : produit le run en échec, relance avec la bonne table (paramètre du run), écrit le ticket.
import re
import time
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
job_id = next(iter(w.jobs.list(name=f"l07-{s}"))).job_id


def lancer(**params):
    run_id = w.jobs.run_now(job_id, notebook_params=params or None).run_id
    fin = time.monotonic() + 540
    while time.monotonic() < fin:
        etat = w.jobs.get_run(run_id).state
        if etat.life_cycle_state.value in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
            return etat.result_state.value if etat.result_state else etat.life_cycle_state.value
        time.sleep(10)
    w.jobs.cancel_run(run_id)
    return "TIMEOUT"


echec = lancer()
succes = lancer(table_source="formation.commun.evenements")
spark.sql(f"CREATE OR REPLACE TABLE formation.{s}.l07_ticket AS SELECT "
          "'table_source mal orthographiée (evenement au lieu de evenements)' AS cause")
dbutils.notebook.exit(f"{echec} puis {succes}")
