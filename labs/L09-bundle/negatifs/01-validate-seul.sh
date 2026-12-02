#!/usr/bin/env bash
# Négatif L09 : validate sans déploiement.
set -e
cd "$(dirname "$0")/../bundle"
databricks bundle validate --var slug="$SLUG" >/dev/null
