# L01 - Visite du workspace (30 min)

Objectif : repérer qui vous êtes pour Databricks et dans quel metastore vous travaillez.

Votre schéma est `formation.<votre_schéma>` : le nom est votre identifiant, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Remplacez
`<votre_schéma>` dans les requêtes ci-dessous (entre accents graves s'il commence par un chiffre).


1. Ouvrez le workspace. Dans la barre latérale, repérez **Workspace**, **Catalog**, **SQL Editor**,
   **Jobs & Pipelines** et **Compute**. Cliquez sur chacun une fois.
2. Dans **Catalog**, dépliez le catalog `formation` : vous y voyez le schéma `commun` (partagé,
   en lecture) et votre schéma personnel `formation.<votre_schéma>` (vous y avez tous les droits).
3. Ouvrez **SQL Editor**, choisissez le SQL warehouse proposé (s'il est arrêté, il démarre en
   une minute environ).
4. (Facultatif) Ouvrez l'**Assistant** (icône étincelle) si votre workspace l'a activé et demandez-lui
   d'expliquer ce que fait `SELECT current_user(), current_metastore()`. S'il est absent, passez.
5. Exécutez la requête suivante :

   ```sql
   CREATE OR REPLACE TABLE formation.<votre_schéma>.l01_visite AS
   SELECT current_user() AS u, current_metastore() AS m;
   ```

6. Vérifiez dans **Catalog** que la table `l01_visite` apparaît dans votre schéma.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`.
