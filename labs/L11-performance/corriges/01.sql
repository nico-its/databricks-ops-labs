BEGIN
  CREATE OR REPLACE TABLE ${schema}.l11_evenements AS SELECT * FROM formation.commun.evenements;
  ALTER TABLE ${schema}.l11_evenements CLUSTER BY (client_id);
  OPTIMIZE ${schema}.l11_evenements;
END
