# Databricks notebook source
# Paramètres : table_source = table à compter (nom complet, formation.commun.* ou samples.*) ;
# schema = schéma de l'apprenant SANS catalogue (la sortie va dans formation.<schema>.l07_sortie).
# Le job tourne sous l'apprenant (run_as) : le schéma se déduit de son identité, le paramètre est seulement vérifié.
import re

dbutils.widgets.text("table_source", "")
dbutils.widgets.text("schema", "")

# COMMAND ----------

source = dbutils.widgets.get("table_source")
demande = dbutils.widgets.get("schema")
schema = spark.sql("SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')").first()[0]
if not re.fullmatch(r"(formation\.commun|samples\.\w+)\.\w+", source):
    raise ValueError(f"table_source refusée : {source!r} ; attendu formation.commun.<table> ou samples.<schéma>.<table>")
if demande not in ("", schema):
    raise ValueError(f"schema refusé : {demande!r} n'est pas votre schéma ({schema})")
n = spark.table(source).count()
spark.sql(f"CREATE TABLE IF NOT EXISTS formation.`{schema}`.l07_sortie (table_source STRING, n BIGINT)")
spark.sql(f"INSERT INTO formation.`{schema}`.l07_sortie VALUES ('{source}', {n})")
