# Databricks notebook source
# Négatif L06 : planification laissée active (UNPAUSED) ; pas de run, la lane supprime le job ensuite.
import re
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
    schedule=CronSchedule(quartz_cron_expression="0 0 0 29 2 ? 2096", timezone_id="Europe/Paris",
                          pause_status=PauseStatus.UNPAUSED),
)
dbutils.notebook.exit("fait")
