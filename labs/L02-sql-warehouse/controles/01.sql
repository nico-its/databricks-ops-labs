-- Lecture seule. Le texte des requêtes est masqué dans l'historique pour un apprenant : on s'appuie sur le type de requête (SHOW).
SELECT CASE
  WHEN count_if(h.warehouse_id IS NOT NULL) > 0 THEN 'OK'
  WHEN count(*) > 0 THEN 'KO : SHOW SCHEMAS trouvé, mais pas exécuté sur un SQL warehouse (notebook ?)'
  ELSE 'KO : aucun SHOW SCHEMAS depuis la création de votre schéma (24 h max) ; attendez quelques minutes, historique en retard'
END AS resultat
FROM formation.commun.mes_requetes h
WHERE h.statement_type = 'SHOW'
  AND h.start_time > current_timestamp() - INTERVAL 24 HOURS
  AND h.start_time > coalesce((SELECT max(created) FROM formation.information_schema.schemata
                               WHERE schema_name = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')), TIMESTAMP '1970-01-01')
