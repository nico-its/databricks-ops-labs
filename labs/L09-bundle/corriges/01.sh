#!/usr/bin/env bash
# Corrigé L09 : validate, deploy, run du bundle (profil via DATABRICKS_CONFIG_PROFILE).
set -e
cd "$(dirname "$0")/../bundle"
databricks bundle validate --var slug="$SLUG" >/dev/null
databricks bundle deploy -t dev --var slug="$SLUG" >/dev/null
databricks bundle run l09 -t dev --var slug="$SLUG" >/dev/null
