CREATE OR REPLACE TABLE ${schema}.l01_visite AS
SELECT current_user() AS u, current_metastore() AS m
