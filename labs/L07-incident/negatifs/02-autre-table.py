# Databricks notebook source
# Négatif L07 : run en échec, puis run réussi mais sur une autre table que formation.commun.evenements.
# Le job tourne sous l'apprenant (run_as) : il faut une table que l'apprenant lit, et que le notebook
# accepte (formation.commun.* ou samples.*) ; samples.nyctaxi.trips remplit les deux conditions.
import re
import time
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
job_id = next(iter(w.jobs.list(name=f"l07-{s}"))).job_id


def lancer(**params):
    run_id = w.jobs.run_now(job_id, notebook_params=params or None).run_id
    fin = time.monotonic() + 540
    while time.monotonic() < fin and w.jobs.get_run(run_id).state.life_cycle_state.value not in ("TERMINATED", "INTERNAL_ERROR"):
        time.sleep(10)


lancer()
lancer(table_source="samples.nyctaxi.trips")
spark.sql(f"CREATE OR REPLACE TABLE formation.{s}.l07_ticket AS SELECT 'cause supposée' AS cause")
dbutils.notebook.exit("fait")
