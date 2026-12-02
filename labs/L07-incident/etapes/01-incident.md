# L07 - Diagnostic d'un incident de job (45 min)

Objectif : lire l'erreur d'un run en échec, relancer le job avec la bonne valeur, consigner la cause.

Votre identifiant est le nom de votre schéma, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Notez-le : `<slug>`.
Le job `l07-<slug>` existe déjà : il compte les lignes d'une table et écrit le résultat dans
`formation.<slug>.l07_sortie`.

1. Dans **Jobs & Pipelines**, ouvrez `l07-<slug>` et cliquez **Run now**. Le run échoue.

2. Onglet **Runs**, ouvrez le run en échec, puis la tâche `ingestion` : lisez le message d'erreur
   (**Error**) et la trace. Quelle table est introuvable ? Dans **Catalog**, `formation.commun` :
   quel est le vrai nom ?

3. Vous pouvez lancer le job mais pas le modifier. Cliquez la flèche à côté de **Run now**, puis
   **Run now with different parameters** : remplacez `table_source` par le nom complet de la table correcte (`formation.commun.<nom>`) et lancez.
   Attendez que le run passe au vert.

4. Dans **SQL Editor**, consignez la cause :

   ```sql
   CREATE OR REPLACE TABLE formation.<slug>.l07_ticket AS
     SELECT '<la cause, en une phrase>' AS cause;
   ```

Contrôle : ouvrez le notebook `/Workspace/formation/controles/L07/01` (lecture seule) et lancez-le
en serverless (**Run all**). Résultat attendu : `OK`.
