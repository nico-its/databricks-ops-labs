BEGIN
  CREATE OR REPLACE TABLE ${schema}.clients AS
    SELECT * FROM VALUES
      (1, 'alice@exemple.fr', 'nord'), (2, 'bruno@exemple.fr', 'sud'),
      (3, 'chloe@exemple.fr', 'nord'), (4, 'denis@exemple.fr', 'ouest')
    AS t(id, email, region);
  CREATE OR REPLACE FUNCTION ${schema}.f_region(region STRING)
    RETURN region = 'nord' OR is_account_group_member('admins');
  CREATE OR REPLACE FUNCTION ${schema}.m_email(email STRING)
    RETURN CASE WHEN is_account_group_member('admins') THEN email ELSE '***' END;
  ALTER TABLE ${schema}.clients SET ROW FILTER ${schema}.f_region ON (region);
  ALTER TABLE ${schema}.clients ALTER COLUMN email SET MASK ${schema}.m_email;
END
