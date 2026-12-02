#!/usr/bin/env bash
# Négatif L08 : Git folder créé sous /Workspace/Shared au lieu de /Users/<moi>.
set -e
url=${DEPOT_PUBLIC:-https://github.com/nico-its/databricks-ops-labs}
databricks repos create "$url" gitHub --path "/Workspace/Shared/l08-$SLUG" >/dev/null
