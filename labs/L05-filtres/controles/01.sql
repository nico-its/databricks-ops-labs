-- Lecture seule, uniquement via information_schema : jamais d'erreur sur un état incomplet.
SELECT CASE
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients') = 0
    THEN 'KO : table clients absente'
  WHEN (SELECT count(*) FROM formation.information_schema.row_filters
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients') = 0
    THEN 'KO : row filter absent sur clients'
  WHEN (SELECT count(*) FROM formation.information_schema.column_masks
        WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_') AND table_name = 'clients' AND column_name = 'email') = 0
    THEN 'KO : column mask absent sur clients.email'
  ELSE 'OK' END AS resultat
