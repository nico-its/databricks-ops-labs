# L11 - Performance : Query profile, CLUSTER BY, OPTIMIZE (45 min)

Objectif : lire un Query profile, puis accélérer une requête de filtre avec le liquid clustering.

Votre schéma est `formation.<votre_schéma>` : le nom est votre identifiant, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Remplacez
`<votre_schéma>` dans les requêtes ci-dessous (entre accents graves s'il commence par un chiffre).

1. Dans **SQL Editor**, copiez la table partagée (~20 M lignes, `client_id` déséquilibré) :

   ```sql
   CREATE OR REPLACE TABLE formation.<votre_schéma>.l11_evenements AS
     SELECT * FROM formation.commun.evenements;
   ```

2. Lancez la requête lente et notez la durée :

   ```sql
   SELECT count(*), max(horodatage) FROM formation.<votre_schéma>.l11_evenements WHERE client_id = 4242;
   ```

3. Ouvrez **Query History**, cliquez la requête, puis **See query profile** : relevez
   **Files read** et **Bytes read** (tous les fichiers sont lus : aucun filtrage possible).

4. Ajoutez le liquid clustering sur la colonne filtrée, puis réorganisez les fichiers.
   L'ordre compte : `CLUSTER BY` d'abord, `OPTIMIZE` ensuite.

   ```sql
   ALTER TABLE formation.<votre_schéma>.l11_evenements CLUSTER BY (client_id);
   OPTIMIZE formation.<votre_schéma>.l11_evenements;
   ```

5. Relancez la requête de l'étape 2, ouvrez son Query profile et comparez **Files read** et
   **Bytes read** : le data skipping écarte presque tous les fichiers. Dans **Catalog**, onglet
   **Details** de la table, vérifiez les clustering columns.

Un `CLUSTER BY` sans `OPTIMIZE` ne réécrit pas les fichiers existants : le gain est nul.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`.
