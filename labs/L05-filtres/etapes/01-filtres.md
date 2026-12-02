# L05 - Row filter et column mask (30 min)

Objectif : restreindre les lignes visibles d'une table et masquer une colonne, avec des fonctions du metastore.

Votre schéma est `formation.<votre_schéma>` : le nom est votre identifiant, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Remplacez
`<votre_schéma>` dans les requêtes ci-dessous (entre accents graves s'il commence par un chiffre).

1. Dans **SQL Editor**, créez la table `clients` (données fictives, domaine `exemple.fr`) :

   ```sql
   CREATE OR REPLACE TABLE formation.<votre_schéma>.clients AS
     SELECT * FROM VALUES
       (1, 'alice@exemple.fr', 'nord'), (2, 'bruno@exemple.fr', 'sud'),
       (3, 'chloe@exemple.fr', 'nord'), (4, 'denis@exemple.fr', 'ouest')
     AS t(id, email, region);
   ```

2. Créez deux fonctions : l'une décide si une ligne est visible, l'autre masque l'e-mail
   pour tout le monde sauf les membres du groupe `admins` :

   ```sql
   CREATE OR REPLACE FUNCTION formation.<votre_schéma>.f_region(region STRING)
     RETURN region = 'nord' OR is_account_group_member('admins');
   CREATE OR REPLACE FUNCTION formation.<votre_schéma>.m_email(email STRING)
     RETURN CASE WHEN is_account_group_member('admins') THEN email ELSE '***' END;
   ```

3. Attachez-les à la table :

   ```sql
   ALTER TABLE formation.<votre_schéma>.clients SET ROW FILTER formation.<votre_schéma>.f_region ON (region);
   ALTER TABLE formation.<votre_schéma>.clients ALTER COLUMN email SET MASK formation.<votre_schéma>.m_email;
   ```

4. Lisez `SELECT * FROM formation.<votre_schéma>.clients` : vous voyez seulement les lignes
   `nord`, e-mail masqué (`***`). Dans **Catalog**, ouvrez `clients` : le filtre et le masque
   apparaissent dans **Overview**.

Un masque sans filtre de lignes ne suffit pas : le contrôle exige les deux.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`.
