BEGIN
  CREATE OR REPLACE TABLE ${schema}.ventes AS SELECT * FROM samples.tpch.orders LIMIT 100;
  COMMENT ON TABLE ${schema}.ventes IS 'Extrait de 100 commandes de samples.tpch.orders';
  ALTER TABLE ${schema}.ventes SET TAGS ('domaine' = 'ventes');
END
