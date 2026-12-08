# Databricks notebook source
# Même requête que le corrigé, mais lancée depuis un notebook serverless : warehouse_id reste NULL.
spark.sql("SHOW SCHEMAS IN formation").collect()
dbutils.notebook.exit("fait")
