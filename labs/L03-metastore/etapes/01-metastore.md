# L03 - Metastore : table, commentaire, tag, vue (30 min)

Objectif : créer dans votre schéma une table documentée et une vue, et les retrouver dans le metastore.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

1. Dans le notebook, créez la table `ventes` à partir de l'exemple fourni par Databricks :

   ```sql
   CREATE OR REPLACE TABLE formation.`<slug>`.ventes AS SELECT * FROM samples.tpch.orders LIMIT 100;
   ```

2. Ajoutez un commentaire et un tag :

   ```sql
   COMMENT ON TABLE formation.`<slug>`.ventes IS 'Extrait de 100 commandes';
   ALTER TABLE formation.`<slug>`.ventes SET TAGS ('domaine' = 'ventes');
   ```

3. Créez une vue `v_ventes` qui expose deux colonnes de la table :

   ```sql
   CREATE OR REPLACE VIEW formation.`<slug>`.v_ventes AS SELECT o_orderkey, o_totalprice FROM formation.`<slug>`.ventes;
   ```

4. Dans **Catalog**, ouvrez `ventes` : onglets **Overview** (commentaire, tag), **Details**
   (Managed ou External, emplacement) et **Lineage**. Comparez avec `v_ventes`.

Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.sql`). Résultat attendu : `OK`.
