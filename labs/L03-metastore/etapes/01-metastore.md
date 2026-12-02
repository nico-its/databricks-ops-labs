# L03 - Metastore : table, commentaire, tag, vue (30 min)

Objectif : créer dans votre schéma une table documentée et une vue, et les retrouver dans le metastore.

Votre schéma est `formation.<votre_schéma>` : le nom est votre identifiant, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Remplacez
`<votre_schéma>` dans les requêtes ci-dessous (entre accents graves s'il commence par un chiffre).


1. Dans **SQL Editor**, créez la table `ventes` à partir de l'exemple fourni par Databricks :

   ```sql
   CREATE OR REPLACE TABLE formation.<votre_schéma>.ventes AS SELECT * FROM samples.tpch.orders LIMIT 100;
   ```

2. Ajoutez un commentaire et un tag :

   ```sql
   COMMENT ON TABLE formation.<votre_schéma>.ventes IS 'Extrait de 100 commandes';
   ALTER TABLE formation.<votre_schéma>.ventes SET TAGS ('domaine' = 'ventes');
   ```

3. Créez une vue `v_ventes` qui expose deux colonnes de la table :

   ```sql
   CREATE OR REPLACE VIEW formation.<votre_schéma>.v_ventes AS SELECT o_orderkey, o_totalprice FROM formation.<votre_schéma>.ventes;
   ```

4. Dans **Catalog**, ouvrez `ventes` : onglets **Overview** (commentaire, tag), **Details**
   (Managed ou External, emplacement) et **Lineage**. Comparez avec `v_ventes`.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`.
