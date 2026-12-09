# L09 - Bundle : validate, deploy, run, destroy (60 min)

Objectif : déployer un job décrit en YAML avec un Databricks Asset Bundle, le lancer, puis tout supprimer.

Prérequis : CLI connectée (L08, `DATABRICKS_CONFIG_PROFILE` défini) et clone du dépôt fait en L08. `<slug>` est votre identifiant
(voir la page apprenant). Sur votre poste, dans le clone du dépôt fait au contrôle de L08 (sinon
`git clone https://github.com/nico-its/databricks-ops-labs`), placez-vous dans
`databricks-ops-labs/labs/L09-bundle/bundle`. Sous Windows, utilisez Git Bash ou WSL, comme en L08.

1. Lisez `databricks.yml` : le job `l09-${var.slug}`, sa tâche notebook (`src/l09_tache.py`, serverless
   car aucun cluster n'est déclaré) et la cible `dev`. L'hôte n'y figure pas : il vient de votre profil.

2. Validez : `databricks bundle validate --var slug=<slug>`. Résultat attendu : `Validation OK!`.

3. Déployez : `databricks bundle deploy -t dev --var slug=<slug>`. Les fichiers partent dans
   `/Users/<vous>/.bundle/l09-bundle/dev` et le job est créé. Vérifiez dans **Jobs & Pipelines** :
   `l09-<slug>` est là. Le nom n'a pas de préfixe `[dev …]` : la cible n'utilise pas `mode: development`.

4. Lancez : `databricks bundle run l09 -t dev --var slug=<slug>`. La commande attend la fin du run
   (jusqu'à 5 min, démarrage serverless inclus) et doit finir en `SUCCESS`.

5. Contrôle (avant l'étape 6), depuis le dossier `bundle` : `bash ../controles/01.sh`. Résultat attendu : `OK`.

6. Nettoyez : `databricks bundle destroy -t dev --var slug=<slug>`, confirmez par `y`. Le job et
   les fichiers déployés disparaissent ; vérifiez que `l09-<slug>` n'est plus dans **Jobs & Pipelines**.
