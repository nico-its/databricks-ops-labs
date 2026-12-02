#!/usr/bin/env bash
# Corrigé L08 : Git folder sous /Users/<moi> par la CLI, et job l06-<slug> présent (créé s'il manque : la lane remet les jobs à neuf).
set -e
me=$(databricks current-user me -o json | python3 -c 'import json,sys; print(json.load(sys.stdin)["userName"])')
url=${DEPOT_PUBLIC:-https://github.com/nico-its/databricks-ops-labs}
databricks repos create "$url" gitHub --path "/Users/$me/$(basename "$url" .git)" >/dev/null
if [ "$(databricks jobs list --name "l06-$SLUG" -o json | python3 -c 'import json,sys; print(len(json.loads(sys.stdin.read() or "[]") or []))')" = 0 ]; then
  databricks jobs create --json '{"name": "l06-'"$SLUG"'", "tasks": [{"task_key": "extraire", "notebook_task": {"notebook_path": "/Workspace/Shared/formation/notebooks/l06_tache"}}]}' >/dev/null
fi
