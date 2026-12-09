# L08 - Git folder et CLI (45 min)

Objectif : installer la CLI Databricks sur votre poste, vous y connecter, et cloner le dépôt de la
formation dans un Git folder.

Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver.

Prérequis : le job `l06-<slug>` de L06 existe (étape 5).

1. Installez la CLI (version 1.28 ou plus) : `brew install databricks` (macOS) ou
   `winget install Databricks.DatabricksCLI` (Windows). Vérifiez avec `databricks --version`.

2. Connectez-vous en OAuth : `databricks auth login --host <URL de votre workspace> --profile formation`.
   Le navigateur s'ouvre, validez. Puis `export DATABRICKS_CONFIG_PROFILE=formation` (PowerShell :
   `$env:DATABRICKS_CONFIG_PROFILE="formation"`) : toutes les commandes suivantes, et le contrôle,
   utilisent ce profil. Testez : `databricks current-user me`.

3. Dans l'interface, cliquez **Workspace**, puis votre dossier personnel (`/Users/<vous>`), **Create**
   puis **Git folder**. Le Git folder doit être directement dans votre dossier personnel, pas dans
   un sous-dossier : le contrôle ne cherche pas plus bas. Renseignez **Git repository URL** :
   `https://github.com/nico-its/databricks-ops-labs`, **Git provider** GitHub, laissez le nom proposé.
   Le dépôt est public : aucune authentification n'est nécessaire.

4. Ouvrez le Git folder : la branche `main` est affichée. Repérez le menu de branche et le bouton
   **Pull**. Vous ne poussez rien : le dépôt est en lecture seule.

5. Depuis votre terminal : `databricks jobs list --name l06-<slug>` doit renvoyer votre job de L06.
   Ajoutez `-o json` pour la sortie complète. Essayez aussi `databricks workspace list /Users/<vous>`.

Contrôle : sur votre poste (python3 et git requis), récupérez le dépôt puis lancez le contrôle :

```bash
git clone https://github.com/nico-its/databricks-ops-labs && cd databricks-ops-labs/labs/L08-git-cli
bash controles/01.sh
```

Résultat attendu : `OK`. Sous Windows, lancez ces commandes dans Git Bash ou dans WSL (`bash` n'existe
pas dans PowerShell) ; sous WSL, refaites l'étape 2 dans WSL. Sous Windows, utilisez WSL ou Git Bash avec `python3`.
