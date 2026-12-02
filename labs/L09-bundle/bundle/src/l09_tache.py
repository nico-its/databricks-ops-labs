# Databricks notebook source
# Tâche d'exercice du lab L09 : ne fait rien d'autre qu'afficher son nom.
dbutils.widgets.text("nom", "tache")

# COMMAND ----------

print(f"tâche {dbutils.widgets.get('nom')} terminée")
