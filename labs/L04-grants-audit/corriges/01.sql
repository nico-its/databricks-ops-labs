BEGIN
  CREATE OR REPLACE TABLE ${schema}.clients AS
    SELECT * FROM VALUES
      (1, 'alice@exemple.fr', 'nord'), (2, 'bruno@exemple.fr', 'sud'),
      (3, 'chloe@exemple.fr', 'nord'), (4, 'denis@exemple.fr', 'ouest')
    AS t(id, email, region);
  GRANT SELECT ON TABLE ${schema}.clients TO `account users`;
  REVOKE SELECT ON TABLE ${schema}.clients FROM `account users`;
END
