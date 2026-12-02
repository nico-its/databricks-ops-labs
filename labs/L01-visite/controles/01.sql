-- Lecture seule. Ne plante jamais : un état incomplet donne un KO lisible.
BEGIN
  DECLARE s STRING;
  DECLARE n INT;
  SET s = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_');
  SET n = (SELECT count(*) FROM formation.information_schema.columns
           WHERE table_schema = s AND table_name = 'l01_visite' AND column_name IN ('u', 'm'));
  IF n < 2 THEN
    SELECT 'KO : table formation.<votre schéma>.l01_visite absente, ou sans les colonnes u et m' AS resultat;
  ELSE
    EXECUTE IMMEDIATE concat("SELECT CASE
      WHEN count(*) <> 1 THEN 'KO : la table doit contenir exactement 1 ligne'
      WHEN max(u) IS NULL OR max(u) <> current_user() THEN 'KO : la colonne u doit valoir current_user()'
      WHEN max(m) IS NULL THEN 'KO : la colonne m (metastore) est vide'
      ELSE 'OK' END AS resultat FROM formation.`", s, "`.l01_visite");
  END IF;
END
