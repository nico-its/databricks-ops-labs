# Tutoriel : créer un lab et le prouver avec la lane

Vous allez écrire un lab minimal, le faire charger par l'outillage, puis le rejouer sous l'identité d'un apprenant. À la fin, vous aurez un lab `L99` dont la lane dit `VERT`.

## Ce qu'il faut

- Le dépôt cloné, Python 3.11 ou plus (bibliothèque standard et `pytest`), la CLI `databricks` 1.28.0 ou plus récente.
- Pour les étapes 1 à 4 : rien d'autre. Pour l'étape 5 : une session préparée (voir [Préparer une session](../howto/preparer-une-session.md)).

## Étape 1 : créer l'arborescence

```bash
mkdir -p labs/L99-essai/{etapes,controles,corriges,negatifs}
```

## Étape 2 : écrire le contrôle

Le contrôle est une requête que l'apprenant colle dans le SQL editor. Elle rend `OK`, ou `KO : <motif>`.

```bash
cat > labs/L99-essai/controles/01.sql <<'SQL'
SELECT CASE WHEN count(*) = 1 THEN 'OK' ELSE 'KO : table l99_essai absente' END
FROM formation.information_schema.tables
WHERE table_schema = regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')
  AND table_name = 'l99_essai'
SQL
```

Un contrôle ne contient jamais `${schema}` : il calcule le schéma depuis `current_user()`.

## Étape 3 : écrire la consigne, le corrigé et le négatif

```bash
cat > labs/L99-essai/etapes/01-essai.md <<'MD'
# L99 - Essai (10 min)

Créez la table `l99_essai` dans votre schéma, puis lancez `controles/01.sql`. Résultat attendu : `OK`.
MD
echo 'CREATE OR REPLACE TABLE ${schema}.l99_essai AS SELECT 1 AS x' > labs/L99-essai/corriges/01.sql
echo 'DROP TABLE IF EXISTS ${schema}.l99_essai' > labs/L99-essai/negatifs/01-sans-table.sql
```

Le corrigé est l'état attendu après l'étape : la lane le joue à la place de l'apprenant. Le négatif est une mauvaise solution plausible : la lane vérifie que le contrôle devient `KO`.

## Étape 4 : déclarer le lab

```bash
cat > labs/L99-essai/lab.toml <<'TOML'
id = "L99"
titre = "Essai"
jour = "J1"
duree_min = 10
etapes = ["etapes/01-essai.md"]
droits = ["USE CATALOG formation", "ALL PRIVILEGES ON SCHEMA ${schema}"]

[[controles]]
numero = 1
fichier = "controles/01.sql"

[[negatifs]]
script = "negatifs/01-sans-table.sql"
echecs = [1]
TOML
python3 -c "import sys; sys.path.insert(0,'outils'); from pathlib import Path; from lab import charger_lab; print(charger_lab(Path('labs/L99-essai')).id)"
```

Sortie attendue : `L99`. Une erreur de format affiche la cause (code 7) ; la liste complète des règles est dans la [référence du format](../reference/format-lab.md).

## Étape 5 : prouver le lab

Après `python3 outils/preparer.py --session essai --config config.local.toml` :

```bash
python3 outils/lane.py labs/L99-essai
```

Sortie attendue : `L99: VERT (code 0, … s)`, et un rapport dans `rapports/`. Si le résultat est `ROUGE`, la ligne qui suit nomme l'étape et le contrôle en cause.

## Ce que vous avez construit

Un lab complet : consigne, contrôle, corrigé, négatif. La lane le rejoue sous l'identité non admin du service principal de test, ce qui prouve qu'un apprenant ordinaire peut le réussir. Pour comprendre ce choix, lisez [Pourquoi une lane](../explanation/pourquoi-une-lane.md). Pour l'exécuter en routine, lisez [Lancer la lane](../howto/lancer-la-lane.md). Supprimez `labs/L99-essai` avant de commiter.
