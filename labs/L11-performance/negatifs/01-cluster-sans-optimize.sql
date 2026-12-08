BEGIN
  CREATE OR REPLACE TABLE ${schema}.l11_evenements AS SELECT * FROM formation.commun.evenements LIMIT 100000;
  ALTER TABLE ${schema}.l11_evenements CLUSTER BY (client_id);
END
