-- ~1 Go (20 M lignes). client_id déséquilibré : 80 % des lignes sur le client 0.
-- {lignes} vaut 20000000 par défaut ; LABS_LIGNES_L11 le réduit (essais).
CREATE OR REPLACE TABLE formation.commun.evenements AS
SELECT id AS evenement_id,
       CASE WHEN id % 10 < 8 THEN 0 ELSE id % 100000 END AS client_id,
       timestampadd(SECOND, CAST(id % 31536000 AS INT), TIMESTAMP '2026-01-01') AS horodatage,
       concat(md5(CAST(id AS STRING)), md5(CAST(id * 7 AS STRING))) AS charge
FROM range({lignes})
