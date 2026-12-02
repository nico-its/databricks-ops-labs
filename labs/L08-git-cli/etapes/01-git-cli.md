# L08 - Git folder et CLI (45 min)

Objectif : installer la CLI Databricks sur votre poste, vous y connecter, et cloner le dépôt de la
formation dans un Git folder.

Votre identifiant est le nom de votre schéma, obtenu par
`SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`. Notez-le : `<slug>`.

1. Installez la CLI (version 1.28 ou plus) : `brew install databricks` (macOS) ou
   `winget install Databricks.DatabricksCLI` (Windows). Vérifiez avec `databricks --version`.

2. Connectez-vous en OAuth : `databricks auth login --host <URL de votre workspace> --profile formation`.
   Le navigateur s'ouvre, validez. Puis `export DATABRICKS_CONFIG_PROFILE=formation` (PowerShell :
   `$env:DATABRICKS_CONFIG_PROFILE="formation"`) : toutes les commandes suivantes, et le contrôle,
   utilisent ce profil. Testez : `databricks current-user me`.

3. Dans l'interface, cliquez **Workspace**, puis votre dossier personnel (`/Users/<vous>`), **Create**
   puis **Git folder**. Renseignez **Git repository URL** :
   `https://github.com/nico-its/databricks-ops-labs`, **Git provider** GitHub, laissez le nom proposé.
   Le dépôt est public : aucune authentification n'est nécessaire.

4. Ouvrez le Git folder : la branche `main` est affichée. Repérez le menu de branche et le bouton
   **Pull**. Vous ne poussez rien : le dépôt est en lecture seule.

5. Depuis votre terminal : `databricks jobs list --name l06-<slug>` doit renvoyer votre job de L06.
   Ajoutez `-o json` pour la sortie complète. Essayez aussi `databricks workspace list /Users/<vous>`.

Contrôle : lancez `bash controles/01.sh` sur votre poste (python3 requis). Résultat attendu : `OK`.
