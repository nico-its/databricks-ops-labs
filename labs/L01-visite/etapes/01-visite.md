# L01 - Visite du workspace (30 min)

Objectif : repérer qui vous êtes pour Databricks et dans quel metastore vous travaillez.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

1. Ouvrez le workspace. Dans la barre latérale, repérez **Workspace**, **Catalog**, **SQL Editor**,
   **Jobs & Pipelines** et **Compute**. Cliquez sur chacun une fois.
2. Dans **Catalog**, dépliez le catalog `formation` : vous y voyez le schéma `commun` (partagé,
   en lecture) et votre schéma personnel ``formation.`<slug>` `` (vous y avez tous les droits).
3. Ouvrez **SQL Editor**, choisissez le SQL warehouse proposé (s'il est arrêté, il démarre en
   une minute environ).
4. (Facultatif) Ouvrez l'**Assistant** (icône étincelle) si votre workspace l'a activé et demandez-lui
   d'expliquer ce que fait `SELECT current_user(), current_metastore()`. S'il est absent, passez.
5. Dans le notebook, exécutez la requête suivante :

   ```sql
   CREATE OR REPLACE TABLE formation.`<slug>`.l01_visite AS
   SELECT current_user() AS u, current_metastore() AS m;
   ```

6. Vérifiez dans **Catalog** que la table `l01_visite` apparaît dans votre schéma.

Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.sql`). Résultat attendu : `OK`.
