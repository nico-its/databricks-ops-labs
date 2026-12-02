# Databricks notebook source
# Corrigé L06 : crée le job l06-<slug> (2 tâches, relances, alerte, planification en pause) et le lance une fois.
import re
import time
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import (CronSchedule, JobEmailNotifications, NotebookTask, PauseStatus, Task,
                                         TaskDependency)

w = WorkspaceClient()
s = re.sub(r"[^a-z0-9]", "_", w.current_user.me().user_name.split("@")[0].lower())
nb = "/Workspace/Shared/formation/notebooks/l06_tache"
j = w.jobs.create(
    name=f"l06-{s}",
    tasks=[
        Task(task_key="extraire", max_retries=2, notebook_task=NotebookTask(notebook_path=nb, base_parameters={"nom": "extraire"})),
        Task(task_key="charger", depends_on=[TaskDependency(task_key="extraire")],
             notebook_task=NotebookTask(notebook_path=nb, base_parameters={"nom": "charger"})),
    ],
    email_notifications=JobEmailNotifications(on_failure=["formation@exemple.fr"]),
    schedule=CronSchedule(quartz_cron_expression="0 0 6 * * ?", timezone_id="Europe/Paris",
                          pause_status=PauseStatus.PAUSED),
)
run_id = w.jobs.run_now(j.job_id).run_id
fin = time.monotonic() + 540
while time.monotonic() < fin:
    etat = w.jobs.get_run(run_id).state
    if etat.life_cycle_state.value in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
        break
    time.sleep(10)
else:
    w.jobs.cancel_run(run_id)
    dbutils.notebook.exit("run non terminé en 540 s")
dbutils.notebook.exit(f"run {etat.result_state}")
