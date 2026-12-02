-- Lecture seule, uniquement via information_schema : jamais d'erreur sur un état incomplet.
SELECT CASE
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = '${slug}' AND table_name = 'ventes' AND table_type <> 'VIEW') = 0
    THEN 'KO : table ${schema}.ventes absente'
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = '${slug}' AND table_name = 'ventes' AND trim(coalesce(comment, '')) <> '') = 0
    THEN 'KO : la table ventes n''a pas de commentaire'
  WHEN (SELECT count(*) FROM formation.information_schema.table_tags
        WHERE schema_name = '${slug}' AND table_name = 'ventes' AND tag_name = 'domaine') = 0
    THEN 'KO : la table ventes n''a pas de tag domaine'
  WHEN (SELECT count(*) FROM formation.information_schema.tables
        WHERE table_schema = '${slug}' AND table_name = 'v_ventes' AND table_type = 'VIEW') = 0
    THEN 'KO : vue ${schema}.v_ventes absente'
  ELSE 'OK' END AS resultat
