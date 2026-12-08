-- Lecture seule. Ne plante jamais : un état incomplet donne un KO lisible.
-- Lit DESCRIBE HISTORY (ALTER ... CLUSTER BY, puis OPTIMIZE qui porte les colonnes de clustering).
BEGIN
  DECLARE s STRING;
  SET s = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_');
  IF (SELECT count(*) FROM formation.information_schema.tables
      WHERE table_schema = s AND table_name = 'l11_evenements') = 0 THEN
    SELECT 'KO : table formation.<votre schéma>.l11_evenements absente' AS resultat;
  ELSE
    EXECUTE IMMEDIATE concat("SELECT CASE
      WHEN count_if(coalesce(operationParameters['newClusteringColumns'], '') LIKE '%client_id%'
                    OR coalesce(operationParameters['clusterBy'], '') LIKE '%client_id%') = 0
        THEN 'KO : liquid clustering absent (CLUSTER BY (client_id))'
      WHEN count_if(operation = 'OPTIMIZE' AND coalesce(operationParameters['clusterBy'], '') LIKE '%client_id%') = 0
        THEN 'KO : OPTIMIZE absent après CLUSTER BY'
      ELSE 'OK' END AS resultat
      FROM (DESCRIBE HISTORY formation.`", s, "`.l11_evenements)");
  END IF;
END
