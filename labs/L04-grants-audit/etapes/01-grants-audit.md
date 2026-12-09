# L04 - Grants et trace d'audit (45 min)

Objectif : accorder puis retirer un droit sur une table, et retrouver la trace de ces
changements dans le journal d'audit.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

1. Dans le notebook, créez la table `clients` (données fictives, domaine `exemple.fr`) :

   ```sql
   CREATE OR REPLACE TABLE formation.`<slug>`.clients AS
     SELECT * FROM VALUES
       (1, 'alice@exemple.fr', 'nord'), (2, 'bruno@exemple.fr', 'sud'),
       (3, 'chloe@exemple.fr', 'nord'), (4, 'denis@exemple.fr', 'ouest')
     AS t(id, email, region);
   ```

2. Accordez la lecture au groupe intégré `account users` (tous les utilisateurs du compte),
   puis vérifiez :

   ```sql
   GRANT SELECT ON TABLE formation.`<slug>`.clients TO `account users`;
   SHOW GRANTS ON TABLE formation.`<slug>`.clients;
   ```

3. Retirez ce droit, puis vérifiez qu'il a disparu :

   ```sql
   -- À compléter : retirez le droit accordé à l'étape 2 (indice : l'inverse de GRANT … TO est REVOKE … FROM)
   <à compléter>;
   SHOW GRANTS ON TABLE formation.`<slug>`.clients;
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
après le GRANT : cela recrée la table et efface la preuve. Après la première passe, relancez
la cellule voulue, pas Run all (il recrée `clients`). La table `clients` est aussi celle de L05 :
faites L04 avant L05 et ne rejouez pas L04 après L05.

Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.sql`). Résultat
attendu : `OK`. Si vous obtenez `KO : audit non visible (latence), relancer plus tard`, le droit est bien retiré :
relancez le contrôle un peu plus tard.
