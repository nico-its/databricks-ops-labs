# databricks-ops-labs

## Par où commencer

| Vous êtes | Lisez |
|---|---|
| **Apprenant** : vous suivez la formation | [Parcours apprenant, pas à pas](docs/tutorial/parcours-apprenant.md) : se connecter, trouver ses notebooks, faire les dix labs dans l'ordre |
| **Formateur** : vous préparez et animez la session | [Parcours formateur, pas à pas](docs/tutorial/parcours-formateur.md) : prérequis, configuration, préparation, nettoyage |

## Pour aller plus loin

Labs Databricks sur AWS pour la formation Ops : dix labs (L01 à L09, L11) et un outillage en Python 3.11 ou plus (`tomllib` ; bibliothèque standard seulement) qui pilote la CLI `databricks` (1.28.0 minimum). Chaque lab est prouvé par une lane qui le rejoue sous l'identité d'un utilisateur non admin.

Les valeurs propres à l'organisation vivent dans `config.local.toml` (ignoré par Git) ; voir `config.exemple.toml`. Le dépôt est public : L08 le clone sans authentification.

## Les labs

| Jour | Labs |
|---|---|
| J1 | L01 visite, L02 SQL warehouse, L03 metastore, L04 grants et audit, L05 filtres, L06 job multi-tâches, L11 performance |
| J2 | L08 Git et CLI, L09 bundle |
| J3 | L07 incident |

La consigne de chaque lab est dans `labs/<lab>/etapes/`.

## Commandes

```bash
python3 outils/preparer.py --session <nom> --config config.local.toml   # après chaque pull
caffeinate -i python3 outils/lane.py labs/L01-visite                     # ou --tous
python3 outils/nettoyer.py --session <nom> --config config.local.toml    # après la session
python3 -m pytest -q                                                     # tests de l'outillage
python3 outils/scan_depot.py                                             # scan de confidentialité (0 = propre)
git config core.hooksPath .githooks                                      # hook pre-push (scan)
```

## Documentation

| Type | Document |
|---|---|
| Tutoriel | [Parcours apprenant, pas à pas](docs/tutorial/parcours-apprenant.md) |
| Tutoriel | [Parcours formateur, pas à pas](docs/tutorial/parcours-formateur.md) |
| Tutoriel | [Créer un lab et le prouver](docs/tutorial/creer-un-lab.md) |
| How-to | [Préparer une session](docs/howto/preparer-une-session.md) |
| How-to | [Lancer la lane](docs/howto/lancer-la-lane.md) |
| Explication | [Pourquoi une lane de preuve](docs/explanation/pourquoi-une-lane.md) |
| Référence | [Format d'un lab](docs/reference/format-lab.md) |
| Référence | [Constats sur le workspace](docs/reference/constats-workspace.md) |

Conception : `docs/arch/` (spécifications), `docs/plans/` (plans et revues), `docs/adrs/` (décisions d'architecture). Reporté en v2 : `TODOS.md`.
