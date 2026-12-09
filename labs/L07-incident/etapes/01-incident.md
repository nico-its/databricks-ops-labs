# L07 - Diagnostic d'un incident de job (45 min)

Objectif : lire l'erreur d'un run en échec, relancer le job avec la bonne valeur, consigner la cause.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

Prérequis : le job `l07-<slug>` est créé par le formateur ; s'il est absent de **Jobs & Pipelines**, prévenez-le.

Le job `l07-<slug>` compte les lignes d'une table et écrit le résultat dans
``formation.`<slug>`.l07_sortie ``.

1. Dans **Jobs & Pipelines**, ouvrez `l07-<slug>` et cliquez **Run now**. Le run échoue.

2. Onglet **Runs**, ouvrez le run en échec, puis la tâche `ingestion` : lisez le message d'erreur
   (**Error**) et la trace. Quelle table est introuvable ? Dans **Catalog**, `formation.commun` :
   quel est le vrai nom ?

3. Vous pouvez lancer le job mais pas le modifier. Cliquez la flèche à côté de **Run now**, puis
   **Run now with different parameters** : remplacez `table_source` par le nom complet de la table correcte (`formation.commun.<nom>`) et lancez.
   Attendez que le run passe au vert.

4. Dans le notebook, consignez la cause :

   ```sql
   -- À compléter : la cause en une phrase, entre apostrophes ; doublez une apostrophe (`''`) dans votre phrase
   CREATE OR REPLACE TABLE formation.`<slug>`.l07_ticket AS
     SELECT <à compléter> AS cause;
   ```

Ne lisez pas la dernière cellule avant d'avoir trouvé la table : elle contient la réponse.

Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.py`). Résultat attendu : `OK`.
