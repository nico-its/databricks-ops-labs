# L06 - Job multi-tâches (45 min)

Objectif : construire un job de deux tâches chaînées, avec relances, alerte et planification en pause.

Votre identifiant est le nom de votre schéma, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Notez-le : `<slug>`.

1. Dans **Jobs & Pipelines**, cliquez **Create** puis **Job**. Nommez le job `l06-<slug>`.

2. Première tâche : **Task name** `extraire`, **Type** Notebook, **Path**
   `/Workspace/formation/notebooks/l06_tache`, **Compute** serverless. Dans **Parameters**,
   ajoutez `nom` = `extraire`. Réglez **Retries** à 2.

3. Cliquez **Add task** : **Task name** `charger`, même notebook, paramètre `nom` = `charger`.
   Dans **Depends on**, choisissez `extraire`.

4. Dans le panneau de droite, **Job notifications** (niveau du job, pas de la tâche) : ajoutez l'adresse `formation@exemple.fr`
   sur l'événement **Failure** (adresse fictive).

5. Toujours à droite, **Schedules & Triggers** : **Add trigger**, type **Scheduled**, une exécution
   quotidienne à 6 h. Mettez le déclencheur en pause (**Pause**) : la formation ne doit pas
   consommer de compute en continu.

6. Cliquez **Run now**. Dans l'onglet **Runs**, ouvrez le run : les deux tâches passent au vert,
   `charger` après `extraire`.

Contrôle : ouvrez le notebook `/Workspace/formation/controles/L06/01` (lecture seule) et lancez-le
en serverless (**Run all**). Résultat attendu : `OK`.
