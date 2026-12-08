#!/usr/bin/env bash
# Contrôle L09 : le job l09-<slug> existe et a un run SUCCESS. À lancer AVANT `bundle destroy`.
# À lancer sur votre poste, depuis bundle/ : bash ../controles/01.sh. Première ligne affichée : OK ou KO : <raison>.
ko() { echo "KO : $1"; exit 0; }
py() { python3 -c "$@"; }
command -v databricks >/dev/null 2>&1 || ko "CLI databricks introuvable"
command -v python3 >/dev/null 2>&1 || ko "python3 introuvable"
me=$(databricks current-user me -o json 2>/dev/null | py 'import json,sys; print(json.load(sys.stdin)["userName"])' 2>/dev/null)
[ -n "$me" ] || ko "identité illisible (databricks auth login, puis DATABRICKS_CONFIG_PROFILE)"
slug=$(py 'import re,sys; print(re.sub(r"[^a-z0-9]", "_", sys.argv[1].split("@")[0].lower()))' "$me")
id=$(databricks jobs list --name "l09-$slug" -o json 2>/dev/null | py 'import json,sys
j = json.loads(sys.stdin.read() or "[]") or []
print(j[0]["job_id"] if j else "")' 2>/dev/null)
[ -n "$id" ] || ko "job l09-$slug introuvable (bundle non déployé ?)"
n=$(databricks jobs list-runs --job-id "$id" -o json 2>/dev/null | py 'import json,sys
r = json.loads(sys.stdin.read() or "[]") or []
print(sum(1 for x in r if (x.get("state") or {}).get("result_state") == "SUCCESS"))' 2>/dev/null)
[ "${n:-0}" -ge 1 ] || ko "aucun run SUCCESS pour l09-$slug (bundle run ?)"
echo OK
