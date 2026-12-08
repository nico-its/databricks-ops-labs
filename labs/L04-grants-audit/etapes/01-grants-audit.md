# L04 - Grants et trace d'audit (45 min)

Objectif : accorder puis retirer un droit sur une table, et retrouver la trace de ces
changements dans le journal d'audit.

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

2. Accordez la lecture au groupe intégré `account users` (tous les utilisateurs du compte),
   puis vérifiez :

   ```sql
   GRANT SELECT ON TABLE formation.<votre_schéma>.clients TO `account users`;
   SHOW GRANTS ON TABLE formation.<votre_schéma>.clients;
   ```

3. Retirez ce droit, puis vérifiez qu'il a disparu :

   ```sql
   REVOKE SELECT ON TABLE formation.<votre_schéma>.clients FROM `account users`;
   SHOW GRANTS ON TABLE formation.<votre_schéma>.clients;
   ```

4. Retrouvez la trace des deux changements dans votre vue d'audit :

   ```sql
   SELECT event_time, action_name, request_params
   FROM formation.commun.mon_audit
   WHERE action_name = 'updatePermissions'
   ORDER BY event_time DESC;
   ```

Le journal d'audit système est alimenté avec du retard : environ 5 à 10 min, jusqu'à 15 min.
Attendez ce délai avant de lancer le contrôle ; si la requête de l'étape 4 ne rend pas encore
les deux changements (GRANT puis REVOKE), relancez-la plus tard. Ne relancez pas l'étape 1
après le GRANT : cela recrée la table et efface la preuve.

Contrôle : exécutez `controles/01.sql` dans le SQL Editor. Résultat attendu : `OK`. Si vous
obtenez `KO : audit non visible (latence), relancer plus tard`, le droit est bien retiré :
relancez le contrôle un peu plus tard.
