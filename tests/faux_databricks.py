#!/usr/bin/env python3
"""Faux `databricks` pour les tests : rejoue FAUX_DATABRICKS_SCENARIO (fichier JSON).

Le fichier est une liste `{args_contient, stdout, code, dort}` ; chaque appel consomme la
première entrée dont `args_contient` figure dans les arguments joints.
"""
import json
import os
import sys
import time

chemin = os.environ["FAUX_DATABRICKS_SCENARIO"]
with open(chemin) as f:
    scenario = json.load(f)
vu = " ".join(sys.argv[1:])
if "FAUX_DATABRICKS_LOG" in os.environ:
    with open(os.environ["FAUX_DATABRICKS_LOG"], "a") as f:
        f.write(vu + "\n")
for i, e in enumerate(scenario):
    if e.get("args_contient", "") in vu:
        del scenario[i]
        with open(chemin, "w") as f:
            json.dump(scenario, f)
        time.sleep(e.get("dort", 0))
        sys.stdout.write(e.get("stdout", ""))
        sys.exit(e.get("code", 0))
sys.stderr.write("faux_databricks: aucune entree pour: " + vu + "\n")
sys.exit(99)
