# Démarrer en tant qu'apprenant

Cette page vous guide avant votre premier lab. Le formateur vous donne l'URL du workspace et votre compte : ils ne figurent pas dans ce dépôt.

## Trouver votre notebook

1. Connectez-vous au workspace avec l'URL et le compte du formateur.
2. Ouvrez **Workspace > Home > formation**.
3. Ouvrez le notebook du lab du jour (par exemple `L01-visite`).

Votre dossier `formation` est supprimé en fin de session : copiez ce que vous voulez garder.

## Trouver votre identifiant (`<slug>`)

Dans un notebook, votre identifiant est déjà en place dans les requêtes. Hors notebook, lancez :

```sql
SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')
```

L08 et L09 se jouent au terminal : la requête sort des étapes, pas du parcours.

## Ordre des labs

| Jour | Labs |
|---|---|
| J1 | L01 visite, L02 SQL warehouse, L03 metastore, L04 grants et audit, L05 filtres, L06 job multi-tâches, L11 performance |
| J2 | L08 Git et CLI, L09 bundle |
| J3 | L07 incident |

## Dérouler un notebook

- Avant le premier Run, rattachez le notebook à un calcul : en haut du notebook, cliquez **Connect** et choisissez **Serverless**.
- **Run all** exécute toutes les cellules dans l'ordre, pour la première passe seulement. Ensuite, relancez la cellule voulue, pas Run all : Run all recrée la table `clients` et, en L04, relance la fenêtre d'audit.
- L04 et L05 partagent la table `clients` : faites L04 avant L05, et ne rejouez pas L04 après L05.
- Une cellule « à compléter » contient `<à compléter>` : elle s'arrête en erreur. Complétez-la, puis relancez-la. En L05, cette cellule crée aussi `m_email`.
- La dernière cellule est le contrôle, sauf en L08 et L09 : leur contrôle se lance au terminal, le notebook n'a pas de cellule de contrôle. Ailleurs, elle affiche `OK` si le lab est réussi, ou `KO : …` avec la raison (en L06 et L07, la sortie s'écrit `Notebook exited: OK`).
- Run all rend `KO` sur L02, L06 et L07 tant que les gestes dans l'interface (SQL Editor, Jobs) ne sont pas faits : c'est normal. Faites ces gestes, puis relancez la dernière cellule.
- Les dossiers `corriges/` et `negatifs/` du dépôt sont réservés au formateur.

## Glossaire

- [metastore](https://docs.databricks.com/aws/en/data-governance/unity-catalog/) : registre central des données et des droits.
- [catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/) : premier niveau de rangement (ici `formation`).
- [schéma](https://docs.databricks.com/aws/en/data-governance/unity-catalog/) : second niveau, dans un catalog ; le vôtre porte votre identifiant.
- slug : votre identifiant, dérivé de votre adresse ; il nomme votre schéma.
- [SQL warehouse](https://docs.databricks.com/aws/en/compute/sql-warehouse/) : compute pour exécuter du SQL.
- [serverless](https://docs.databricks.com/aws/en/compute/serverless/) : compute géré par Databricks, sans cluster à créer.
- [system tables](https://docs.databricks.com/aws/en/admin/system-tables/) : tables d'audit et d'usage fournies par Databricks.
- [lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage) : suivi de l'origine et de l'usage des données.
- [grant](https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/) : droit accordé à un utilisateur ou un groupe.
- [row filter / column mask](https://docs.databricks.com/aws/en/tables/row-and-column-filters) : restreindre les lignes ou masquer une colonne.
- [liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) : organisation des fichiers d'une table pour accélérer les filtres.
- [Asset Bundle](https://docs.databricks.com/aws/en/dev-tools/bundles/) : description YAML d'un job déployable.
- [Git folder](https://docs.databricks.com/aws/en/repos/) : dossier du workspace relié à un dépôt Git.
