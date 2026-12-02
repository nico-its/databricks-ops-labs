-- Lecture seule : information_schema pour (a) le grant, formation.commun.mon_audit pour (b) la trace d'audit. Jamais d'erreur sur un état incomplet.
SELECT CASE
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients') = 0
    THEN 'KO : table clients absente'
  WHEN (SELECT count(*) FROM formation.information_schema.table_privileges
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients'
          AND grantee = 'account users' AND privilege_type = 'SELECT') > 0
    THEN 'KO : SELECT encore accordé à account users'
  WHEN (SELECT count(*) FROM formation.commun.mon_audit
        WHERE action_name = 'updatePermissions'
          AND event_time > current_timestamp() - INTERVAL 48 HOURS
          AND event_time > (SELECT max(created) FROM formation.information_schema.tables
                            WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients')
          AND request_params['securable_full_name'] = concat('formation.', regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_'), '.clients')) = 0
    THEN 'KO : audit non visible (latence), relancer plus tard ; ou GRANT et REVOKE jamais exécutés'
  ELSE 'OK' END AS resultat
