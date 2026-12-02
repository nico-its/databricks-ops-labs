#!/usr/bin/env bash
# Contrôle L08 : un Git folder du dépôt de la formation sous /Users/<moi>/, et le job l06-<slug> visible en CLI.
# À lancer sur votre poste : bash controles/01.sh. Première ligne affichée : OK ou KO : <raison>.
ko() { echo "KO : $1"; exit 0; }
py() { python3 -c "$@"; }
command -v databricks >/dev/null 2>&1 || ko "CLI databricks introuvable"
command -v python3 >/dev/null 2>&1 || ko "python3 introuvable"
me=$(databricks current-user me -o json 2>/dev/null | py 'import json,sys; print(json.load(sys.stdin)["userName"])' 2>/dev/null)
[ -n "$me" ] || ko "identité illisible (databricks auth login, puis DATABRICKS_CONFIG_PROFILE)"
slug=$(py 'import re,sys; print(re.sub(r"[^a-z0-9]", "_", sys.argv[1].split("@")[0].lower()))' "$me")
url=${DEPOT_PUBLIC:-https://github.com/nico-its/databricks-ops-labs}
ids=$(databricks workspace list "/Users/$me" -o json 2>/dev/null | py 'import json,sys
for o in json.load(sys.stdin):
    if (o.get("directory_info") or {}).get("is_git_folder"): print(o["object_id"])' 2>/dev/null)
trouve=
for id in $ids; do
  databricks repos get "$id" -o json 2>/dev/null | py 'import json,sys
n = lambda u: u.rstrip("/").removesuffix(".git")
r = json.load(sys.stdin)
sys.exit(0 if n(r.get("url", "")) == n(sys.argv[1]) and r.get("path", "").startswith("/Users/" + sys.argv[2] + "/") else 1)' "$url" "$me" && trouve=1
done
[ -n "$trouve" ] || ko "Git folder de $url absent de /Users/$me"
n=$(databricks jobs list --name "l06-$slug" -o json 2>/dev/null | py 'import json,sys; print(len(json.loads(sys.stdin.read() or "[]") or []))' 2>/dev/null)
[ "$n" = 1 ] || ko "job l06-$slug introuvable en CLI (${n:-0} trouvé)"
echo OK
