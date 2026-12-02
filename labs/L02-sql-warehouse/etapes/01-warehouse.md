# L02 - SQL warehouse et historique (30 min)

Objectif : lancer une requête sur un SQL warehouse et la retrouver dans l'historique.

1. Ouvrez **Compute**, onglet **SQL warehouses** : repérez le warehouse du workspace, son
   **Size**, son **Auto stop** et son état (Running / Stopped).
2. Ouvrez **SQL Editor** et sélectionnez ce warehouse.
3. Exécutez la requête suivante :

   ```sql
   SHOW SCHEMAS IN formation
   ```

4. Ouvrez **Query History** dans la barre latérale : retrouvez votre requête, sa durée et
   le warehouse utilisé.
5. Une requête lancée depuis un notebook serverless n'utilise pas de SQL warehouse : elle ne
   compte pas pour ce lab.

Note : le texte de vos requêtes est masqué dans l'historique système ; le contrôle reconnaît donc la requête par son type (`SHOW`) et non par un commentaire. Toute commande `SHOW` lancée sur le warehouse convient.

L'historique peut avoir quelques minutes de retard. Si le contrôle répond `KO`, attendez
puis relancez-le.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`.
