# Guides pas à pas pour débutants : plan d'une page

> Livrable non code (ligne `deliver` du pipeline) : documentation seule, aucun changement d'outillage.
> Date : 2026-12-09.

## Problème

Constaté par l'opérateur le 2026-12-09 en se mettant à la place d'un apprenant :

- **Langage :** les pages actuelles (README, `demarrer-apprenant.md`, `preparer-une-session.md`) sont trop techniques.
- **Prérequis :** ils sont incomplets.
- **Notebooks introuvables :** dans le workspace, l'opérateur ne voyait que `/Workspace/formation/notebooks/l06_tache` et `l07_ingestion`. Ce sont deux notebooks internes, exécutés par les jobs. Ses dix notebooks de lab n'existaient pas, car son adresse ne figurait pas dans `apprenants`. Aucune page ne le dit.

## Décisions de l'opérateur

- **Deux parcours séparés :** un pour l'apprenant, un pour le formateur, chacun avec ses prérequis et un glossaire simple.
- **Distribution des notebooks inchangée :** ils restent déposés par `preparer`.
- **Import libre façon MS Learn écarté :** `preparer` reste nécessaire pour créer le schéma et les droits, et l'apprenant devrait remplacer lui-même son identifiant, ce qui l'expose à l'erreur.

## Livrables

1. **`docs/tutorial/parcours-apprenant.md`**
   - Prérequis : navigateur, compte et URL donnés par le formateur ; poste avec droits d'installation pour J2.
   - Étapes 0 à 4 :
     - se connecter ;
     - trouver Home > `formation` ;
     - Connect > Serverless ;
     - lancer une cellule ;
     - lire `OK` / `KO`.
   - Puis une fiche par lab dans l'ordre des jours, avec :
     - but en une phrase ;
     - durée ;
     - ce qu'on fait dans le notebook ;
     - ce qu'on fait dans l'interface ;
     - comment savoir que c'est réussi ;
     - piège connu.
   - Section « Ça ne marche pas » : symptôme vers action.
   - Glossaire en mots simples.
2. **`docs/tutorial/parcours-formateur.md`**
   - En cinq lignes : ce que contient le dépôt et qui fait quoi.
   - Liste de contrôle des prérequis.
   - Étapes datées :
     - J-7 : demandes à l'admin, outils ;
     - J-1 : `config.local.toml`, liste `apprenants`, `preparer`, vérification ;
     - jour J ;
     - après la session : `nettoyer`.
   - Encadré « Tester soi-même en apprenant » : ajouter son adresse à `apprenants`, puis relancer `preparer`.
   - Encadré « Ce que l'apprenant ne doit pas ouvrir » : `/Workspace/formation/notebooks`.
   - Renvoi vers `preparer-une-session.md` pour le détail technique.
3. **`README.md`**
   - Section d'accueil « Par où commencer » : deux liens, apprenant et formateur.
   - Le reste devient la partie « Pour aller plus loin ».
4. **`docs/tutorial/demarrer-apprenant.md`**
   - Remplacé par un renvoi vers `parcours-apprenant.md`, sans doublon.

## Règles d'écriture

- Français.
- Phrases courtes, à l'impératif.
- Un terme technique est défini à sa première apparition.
- Chaque clic est nommé avec le libellé exact de l'interface Databricks.
- Aucune valeur ITS : ni URL, ni adresse, ni identifiant. Le scan de confidentialité doit rendre 0.
- Les faits sur chaque lab sont repris des fichiers `labs/*/etapes/*.md`. Rien n'est inventé.

## Journalisation

Sans objet : aucun code.

## Vérification

- Un agent débutant suit les deux guides sans autre source et note les blocages. Les corrections sont faites, puis l'agent repasse.
- Tests : `python3 -m pytest -q` reste vert. Le lint `tests/test_etapes.py` lit aussi les liens.
- Scan : `python3 outils/scan_depot.py` rend 0.

## Hors périmètre

- Code, étapes des labs, lane.
- Import libre des notebooks.
- Capture d'écran.
