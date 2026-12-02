-- Lecture seule. Ne plante jamais : un état incomplet donne un KO lisible.
BEGIN
  DECLARE n INT;
  SET n = (SELECT count(*) FROM formation.information_schema.columns
           WHERE table_schema = '${slug}' AND table_name = 'l01_visite' AND column_name IN ('u', 'm'));
  IF n < 2 THEN
    SELECT 'KO : table ${schema}.l01_visite absente, ou sans les colonnes u et m' AS resultat;
  ELSE
    EXECUTE IMMEDIATE "SELECT CASE
      WHEN count(*) <> 1 THEN 'KO : la table doit contenir exactement 1 ligne'
      WHEN max(u) IS NULL OR max(u) <> current_user() THEN 'KO : la colonne u doit valoir current_user()'
      WHEN max(m) IS NULL THEN 'KO : la colonne m (metastore) est vide'
      ELSE 'OK' END AS resultat FROM ${schema}.l01_visite";
  END IF;
END
