# Databricks notebook source
dbutils.widgets.text("table_source", "")
dbutils.widgets.text("schema", "")

# COMMAND ----------

source = dbutils.widgets.get("table_source")
schema = dbutils.widgets.get("schema")
n = spark.table(source).count()
spark.sql(f"CREATE TABLE IF NOT EXISTS {schema}.l07_sortie (table_source STRING, n BIGINT)")
spark.sql(f"INSERT INTO {schema}.l07_sortie VALUES ('{source}', {n})")
