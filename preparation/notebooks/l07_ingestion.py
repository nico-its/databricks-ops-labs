# Databricks notebook source
# Paramètres : table_source = table à compter (nom complet) ;
# schema = schéma de l'apprenant SANS catalogue (la sortie va dans formation.<schema>.l07_sortie).
dbutils.widgets.text("table_source", "")
dbutils.widgets.text("schema", "")

# COMMAND ----------

source = dbutils.widgets.get("table_source")
schema = dbutils.widgets.get("schema")
n = spark.table(source).count()
spark.sql(f"CREATE TABLE IF NOT EXISTS formation.{schema}.l07_sortie (table_source STRING, n BIGINT)")
spark.sql(f"INSERT INTO formation.{schema}.l07_sortie VALUES ('{source}', {n})")
