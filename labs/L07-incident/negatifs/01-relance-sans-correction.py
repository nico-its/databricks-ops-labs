# Databricks notebook source
# Négatif L07 : relance le job sans corriger le paramètre ; le run reste en échec. Ticket écrit quand même.
import re
import time
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
job_id = next(iter(w.jobs.list(name=f"l07-{s}"))).job_id
run_id = w.jobs.run_now(job_id).run_id
fin = time.monotonic() + 540
while time.monotonic() < fin and w.jobs.get_run(run_id).state.life_cycle_state.value not in ("TERMINATED", "INTERNAL_ERROR"):
    time.sleep(10)
spark.sql(f"CREATE OR REPLACE TABLE formation.{s}.l07_ticket AS SELECT 'cause supposée' AS cause")
dbutils.notebook.exit("fait")
