# databricks-ops-labs

Labs Databricks sur AWS pour la formation Ops. Outillage en Python (bibliothèque standard seulement) qui pilote la CLI `databricks`.

Dépôt privé jusqu'à la phase ship. Les valeurs propres à l'organisation vivent dans `config.local.toml` (ignoré par Git) ; voir `config.exemple.toml`.

Tests : `python3 -m pytest -q`. Scan de confidentialité : `python3 outils/scan_depot.py`. Hook : `git config core.hooksPath .githooks`.
