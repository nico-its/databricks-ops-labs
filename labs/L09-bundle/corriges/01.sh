#!/usr/bin/env bash
# Corrigé L09 : validate, deploy, run du bundle (profil via DATABRICKS_CONFIG_PROFILE).
set -e
cd "$(dirname "$0")/../bundle"
# La remise à neuf supprime les fichiers déployés ; l'état local (.databricks) les croirait encore envoyés.
rm -rf .databricks
databricks bundle validate --var slug="$SLUG" >/dev/null
databricks bundle deploy -t dev --var slug="$SLUG" >/dev/null
databricks bundle run l09 -t dev --var slug="$SLUG" >/dev/null
