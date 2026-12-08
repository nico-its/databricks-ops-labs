BEGIN
  CREATE OR REPLACE TABLE ${schema}.l11_evenements AS SELECT * FROM formation.commun.evenements LIMIT 100000;
  OPTIMIZE ${schema}.l11_evenements;
  ALTER TABLE ${schema}.l11_evenements CLUSTER BY (client_id);
END
