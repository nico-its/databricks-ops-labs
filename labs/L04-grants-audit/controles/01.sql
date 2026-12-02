-- Lecture seule : information_schema pour (a) le grant, formation.commun.mon_audit pour (b) la trace d'audit (un GRANT puis un REVOKE). Jamais d'erreur sur un état incomplet.
WITH a AS (
  SELECT count(*) AS n, count_if(request_params['changes'] LIKE '%"add":["SELECT"]%') AS ajouts,
         count_if(request_params['changes'] LIKE '%"remove":["SELECT"]%') AS retraits
  FROM formation.commun.mon_audit
  WHERE action_name = 'updatePermissions'
    AND event_time > current_timestamp() - INTERVAL 48 HOURS
    AND event_time > (SELECT max(created) FROM formation.information_schema.tables
                      WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients')
    AND request_params['securable_full_name'] = concat('formation.', regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_'), '.clients'))
SELECT CASE
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients') = 0
    THEN 'KO : table clients absente'
  WHEN (SELECT count(*) FROM formation.information_schema.table_privileges
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients'
          AND grantee = 'account users' AND privilege_type = 'SELECT') > 0
    THEN 'KO : SELECT encore accordé à account users'
  WHEN (SELECT n FROM a) = 0
    THEN 'KO : audit non visible (latence), relancer plus tard ; si vous n''avez pas fait le GRANT puis le REVOKE, faites l''étape 2'
  WHEN (SELECT ajouts FROM a) = 0 OR (SELECT retraits FROM a) = 0
    THEN 'KO : audit non visible (latence), relancer plus tard ; un seul changement de droits visible pour l''instant'
  ELSE 'OK' END AS resultat
