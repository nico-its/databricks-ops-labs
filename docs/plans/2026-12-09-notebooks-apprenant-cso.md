# Audit sécurité (CSO) : notebooks apprenant

- Date : 2026-12-09
- Branche : `feat/notebooks-apprenant` (HEAD `4030044`), base `main`, mode diff (`git diff main...HEAD`, 29 fichiers, +1630/-82)
- Méthode : grille CSO (secrets, chaîne d'approvisionnement, CI, OWASP Top 10, STRIDE, injection, filtre faux positifs, seuil de confiance 8/10 pour les constats bloquants).
- Écart de méthode : la skill `/cso` n'est pas installée sur ce poste (« Unknown skill: cso »). La grille a été appliquée à la main, sans le moteur de la skill. Pas de Codex.
- Limites : `config.local.toml` non ouvert, aucune commande `databricks`. Rien n'est vérifié sur le workspace réel dans cet audit.
- Références : `docs/arch/2026-12-09-notebooks-apprenant-spec.md` (§8.1), `docs/plans/2026-12-09-notebooks-apprenant-review.md` (dispositions).

## Verdict

**Ne bloque pas le ship.** Aucun constat Critique, Élevé ou Moyen. 2 constats Bas et 3 informations.

Le constat I1 de la revue (identité `..` menant à une suppression récursive hors du Home) est corrigé par `36a63d1`. Vérifié en local sur `verifier_slugs` : `..`, `.`, `a..b@x.fr`, `.a@x.fr`, `a@x.fr/..`, `@`, `a@..`, `x@./` sont refusés ; `a@x.fr` est accepté.

Preuves exécutées :

- `python3.15 -m pytest -q` : 410 passed, 1 skipped (faux workspace seulement).
- Recherche de secrets dans les lignes ajoutées (adresses, hôtes `*.cloud.databricks.com`, jetons `dapi…`, identifiants longs) : seules des adresses fictives de test (`x@x.fr`, `a.b@x.fr`). `config.local.toml` est ignoré par `.gitignore:1` et absent du diff.

## Surface d'attaque touchée par la branche

| Élément | Avant | Après |
|---|---|---|
| Écriture dans les Homes apprenants | aucune (hors `.bundle/l09-bundle` supprimé) | `mkdirs` + `import` sous `/Users/<email>/formation` par le profil formateur |
| Droits posés | `CAN_USE` warehouse, `CAN_MANAGE_RUN` job l07 | + `CAN_MANAGE` de l'apprenant seul sur son dossier `formation` (`preparer.py:290`) |
| Suppression récursive | `.bundle/l09-bundle` | + `/Users/<email>/formation` (`preparer.py:395`) |
| Code exécuté avec des droits élevés | contrôles publiés sous `/Workspace/formation` (CAN_READ `users`, garde `_verifier_dossier_ferme`) | inchangé |
| Dépendances, CI | — | aucune nouvelle dépendance (stdlib `textwrap`, `tempfile`), aucun fichier CI touché |

Points vérifiés sans constat :

- **Injection de commande** : la CLI reçoit une liste d'arguments, sans shell. L'e-mail passe `_PRINCIPAL` (`[\w.@+-]+`) puis la règle e-mail/UUID (`preparer.py:52-56`).
- **Injection SQL** : le slug ne contient que `[a-z0-9_]` (`identite.py`), et les littéraux numériques sont refusés (`preparer.py:59`). Le SQL des notebooks n'est pas exécuté par `preparer` : il est seulement importé.
- **Élévation de privilège** : aucun chemin ne fait exécuter un notebook du Home apprenant par le formateur ou par le WU. La lane joue les contrôles du dépôt sous `profil_wu` (`lane.py:45-56`). Le job l07 exécute `/Workspace/formation/notebooks/l07_ingestion` avec `run_as` = l'apprenant (`preparer.py:249`). Un apprenant qui modifie sa copie du contrôle ne trompe que lui-même : la lane ne lit pas cette copie.
- **Isolation entre apprenants** : le droit vise `_acl(email, …)` seul. Un apprenant ne peut rien déposer dans le Home d'un autre, donc pas de pré-positionnement croisé.
- **Fichiers temporaires** : `tempfile.TemporaryDirectory()` (mode 0700, supprimé en sortie). Le contenu n'est pas secret (slug et texte public du dépôt).
- **Journal** : les nouvelles lignes citent le slug, pas l'e-mail ni le contenu du notebook (spec §8.3 respectée).
- **Garde du dossier partagé** : `_verifier_dossier_ferme` et `ACL_DOSSIER` sont inchangés (spec §8.1).
- **Perte de données** : la suppression du travail de l'apprenant au nettoyage et à `--reinitialiser` est voulue et documentée (`docs/tutorial/demarrer-apprenant.md:11`, `docs/howto/preparer-une-session.md:46` et `:53`).

## Constats

### B1. Le formateur peut créer le Home d'un apprenant jamais connecté

- Gravité : Bas. Confiance : 5/10 (comportement de l'API non vérifié).
- Fichier : `outils/preparer.py:287` (`workspace mkdirs /Users/{email}/formation`).
- Scénario : un apprenant listé ne s'est jamais connecté, ou son adresse est en casse mixte dans la configuration alors que son Home réel est en minuscules. `mkdirs` crée `/Users/<email>` avec le formateur pour propriétaire. `CAN_MANAGE` n'est posé que sur `formation`. Si l'adresse n'est pas un principal du workspace, `permissions update` échoue (`Echec`) après la création : un dossier orphelin, propriété de l'admin, reste dans `/Users`.
- Impact : disponibilité et fonctionnel (L08 étape 3 crée un Git folder dans le Home). Aucune fuite ni élévation : le dossier créé n'est lisible que par l'admin.
- Correctif : avant `mkdirs`, lire `workspace get-status /Users/<email>`. S'il est absent, journaliser « Home absent : l'apprenant doit se connecter une fois » et passer en code 4, sans rien créer. Vérification à ajouter à la Task 4 sur le workspace réel (déjà listée « hors constats » dans la revue).

### B2. Tout « already exists » est tenu pour « notebook gardé »

- Gravité : Bas. Confiance : 8/10.
- Fichier : `outils/preparer.py:299`.
- Scénario : l'apprenant crée lui-même un dossier ou un fichier nommé `L04-grants-audit` dans son dossier `formation`. L'import échoue sur « already exists ». `preparer` journalise « gardé » et rend 0, alors que l'apprenant n'a pas son notebook.
- Impact : l'apprenant ne nuit qu'à lui-même (déni de service sur son propre support). Rien ne touche un autre apprenant ni le formateur. La revue l'a déjà classé M3 et accepté.
- Correctif (optionnel) : exiger que le message cite le chemin exact importé, ou vérifier `object_type == NOTEBOOK` par `workspace get-status`.

## Informations (aucune action requise)

- **I-1. Réponse de L07 lisible dans le notebook** (`outils/cahier.py:49-61`, `labs/L07-incident/controles/01.py`) : sujet pédagogique, pas de sécurité. L'opérateur a déjà tranché « garder + avertir » (avertissement dans `labs/L07-incident/etapes/01-incident.md`). Aucune décision nouvelle.
- **I-2. Copie modifiable du contrôle** : l'apprenant a `CAN_MANAGE` et peut réécrire son contrôle pour afficher `OK`. La note de la lane reste fondée sur les contrôles du dépôt. Aucune évaluation ne se fie à la copie de l'apprenant. À garder en tête si un jour la lane « joue le notebook comme corrigé » (TODOS.md, phase 2) : elle devra alors lire une copie servie depuis `/Workspace/formation`, pas celle du Home.
- **I-3. Chaîne d'approvisionnement du contenu** : le texte des notebooks vient de `labs/*/etapes/*.md` d'un dépôt public. Un contributeur externe ne peut l'atteindre que par une PR fusionnée. Le SQL importé tourne ensuite sous l'identité de l'apprenant, pas sous celle du formateur. Garder la revue obligatoire des PR qui touchent `labs/` et `preparation/` (pratique actuelle).

## Décisions posées

Aucune décision nouvelle. Si l'opérateur veut traiter B1 avant la session réelle, l'option recommandée est la garde « Home absent → code 4 sans création », sinon une vérification manuelle lors de la Task 4.

## Dispositions (2026-12-09)

- La skill `/cso` n'est pas installée sur ce poste : sa grille a été appliquée à la main.
- B1 : non vérifiable sans vrai apprenant ; reporté dans `TODOS.md` (vérification à la première session).
- B2 : accepté (M3 de la revue de code).
