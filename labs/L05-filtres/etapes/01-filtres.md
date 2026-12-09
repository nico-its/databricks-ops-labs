# L05 - Row filter et column mask (30 min)

Objectif : restreindre les lignes visibles d'une table et masquer une colonne, avec des fonctions du metastore.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

1. Dans le notebook, créez la table `clients` (données fictives, domaine `exemple.fr`) :

   ```sql
   CREATE OR REPLACE TABLE formation.`<slug>`.clients AS
     SELECT * FROM VALUES
       (1, 'alice@exemple.fr', 'nord'), (2, 'bruno@exemple.fr', 'sud'),
       (3, 'chloe@exemple.fr', 'nord'), (4, 'denis@exemple.fr', 'ouest')
     AS t(id, email, region);
   ```

2. Créez deux fonctions : l'une décide si une ligne est visible, l'autre masque l'e-mail
   pour tout le monde sauf les membres du groupe `admins` :

   ```sql
   -- À compléter : f_region rend vrai pour les lignes `nord`, ou pour un membre du groupe `admins`
   CREATE OR REPLACE FUNCTION formation.`<slug>`.f_region(region STRING)
     RETURN <à compléter>;
   CREATE OR REPLACE FUNCTION formation.`<slug>`.m_email(email STRING)
     RETURN CASE WHEN is_account_group_member('admins') THEN email ELSE '***' END;
   ```

3. Attachez-les à la table :

   ```sql
   ALTER TABLE formation.`<slug>`.clients SET ROW FILTER formation.`<slug>`.f_region ON (region);
   ALTER TABLE formation.`<slug>`.clients ALTER COLUMN email SET MASK formation.`<slug>`.m_email;
   ```

4. Lisez ``SELECT * FROM formation.`<slug>`.clients `` : vous voyez seulement les lignes
   `nord`, e-mail masqué (`***`). Dans **Catalog**, ouvrez `clients` : le filtre et le masque
   apparaissent dans **Overview**.

Piège : un compte admin voit tout. Faites ce lab avec votre compte apprenant.

Un masque sans filtre de lignes ne suffit pas : le contrôle exige les deux.

Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.sql`). Résultat attendu : `OK`.
