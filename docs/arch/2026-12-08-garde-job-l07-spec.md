# Garde sur le job l07 existant

> État du document : brouillon
> Auteur : auto (Claude), pour le formateur
> Date : 2026-12-08
> Périmètre : `outils/preparer.py` (`_job_id`, `_job_l07`), tests `tests/test_preparer.py`, `tests/faux_workspace.py`
> Niveau : S
> Documents liés : revue de sécurité de la branche `feat/outillage` (2026-12-08), `preparation/jobs/l07.json`, `docs/reference/constats-workspace.md`

## Historique des révisions

| Date | Résumé du changement | Besoin à l'origine |
| --- | --- | --- |
| 2026-12-08 | Première version | Constat de la revue de sécurité : un job `l07-<slug>` est accepté sur son seul nom |
| 2026-12-08 | Risque de course mis à jour après la revue finale | Revue finale de la branche |

## Grille de relecture

- [ ] Chap. 1 : objectifs vérifiables, toutes les parties prenantes citées
- [ ] Chap. 2 : chaque contrainte a une colonne d'impact
- [ ] Chap. 3 : frontière claire, interfaces externes avec leurs exigences de qualité
- [ ] Chap. 4 : les stratégies couvrent les objectifs qualité du 1.4 et les contraintes du chap. 2
- [ ] Chap. 5 : au moins un schéma, un emplacement pour chaque bloc de niveau 1
- [ ] Chap. 6 : chemin principal et chemins d'échec clés
- [ ] Chap. 9 : au moins 3 ADR, chacune avec au moins une conséquence négative
- [ ] Chap. 11 : chaque risque P0/P1 a un responsable et un moyen de vérification
- [ ] Chap. 12 : chaque sigle est défini

---

## 1. Introduction et objectifs

### 1.1 Contexte et problème

`preparer.py` tourne avec le profil formateur, admin du workspace. Pour chaque apprenant, il crée le job `l07-<slug>`, règle son `run_as` sur l'apprenant et lui donne `CAN_MANAGE_RUN` (`outils/preparer.py:192-217`). Quand un job de ce nom existe déjà, `_job_id` (`outils/preparer.py:183-189`) renvoie son id sans vérifier qui l'a créé ni ce qu'il exécute. `_job_l07` envoie alors un `jobs update` partiel, qui ne change que le `run_as` : les tâches du job existant restent en place.

Tout utilisateur non admin peut créer un job. L'apprenant A peut donc créer `l07-<slug de B>` avant la première préparation de B, avec une tâche qui pointe vers un notebook que A contrôle. L'admin passe ensuite le `run_as` à B. A, propriétaire du job, lance des runs, et son code s'exécute sous l'identité de B, avec les droits de B sur `formation.<slug de B>`. Les slugs sont prévisibles : ils viennent de la partie locale de l'adresse e-mail. Les fenêtres sont réalistes : la première préparation, un apprenant ajouté plus tard, une nouvelle session après `nettoyer.py`. Le correctif doit arriver avant le passage du dépôt en public, car la documentation publie la formule du slug.

### 1.2 Objectifs

- Refuser un job `l07-<slug>` existant que le profil formateur n'a pas créé : la préparation s'arrête avec le code 4.
- Refuser un job existant dont les tâches n'exécutent pas toutes le notebook `/Workspace/formation/notebooks/l07_ingestion` : code 4.
- En cas de refus, laisser le job intact (aucun `jobs update`, aucun `permissions update`) et journaliser son id et son créateur.
- Appliquer la même garde quand un job est retrouvé après un délai dépassé sur `jobs create`.
- Garder le comportement actuel quand on relance sur un job légitime : `run_as` et droits rejoués, pas de second job créé.

### 1.3 Hors objectifs

- Supprimer ou nettoyer automatiquement le job étranger (le formateur décide).
- Fermer la fenêtre `delete` → `create` dans `reinitialiser` (une course de quelques secondes, dans le même processus).
- Empêcher les apprenants de créer des jobs (réglage du workspace, hors du dépôt).
- Garder les jobs `l06` et `l09`, que les apprenants créent eux-mêmes sous leur propre identité.

### 1.4 Objectifs qualité

| Priorité | Objectif qualité | Scénario vérifiable |
| --- | --- | --- |
| P0 | Aucune élévation de privilèges entre apprenants par `l07` | Job existant dont le `creator_user_name` n'est pas le formateur : `preparer` renvoie 4, et aucun `jobs update` ni `permissions update jobs` n'est envoyé pour cet id |
| P0 | Aucune exécution d'un notebook étranger | Job existant créé par le formateur, mais avec une tâche dont le `notebook_path` diffère du chemin du modèle, ou sans `notebook_task` : code 4, job intact |
| P1 | Aucune régression quand on relance sur un job légitime | Deux passages de `preparer` à la suite sur un workspace propre : code 0, aucun `jobs create` au 2e passage, `run_as` rejoué (le test existant `test_preparer_rejoue_run_as_sur_job_existant` reste vert) |
| P2 | Refus diagnosticable | La ligne de journal contient le nom du job, son id et son créateur (masqués par `sans_secret` s'ils sont affichés dans un rapport) |

### 1.5 Parties prenantes

| Partie prenante | Préoccupation | Ce qu'elle attend du document |
| --- | --- | --- |
| Formateur (lance `preparer.py`) | Savoir pourquoi la préparation s'arrête et quoi faire | Code 4, message du journal, remède : vérifier puis supprimer le job |
| Apprenant B (victime) | Son schéma et son identité restent hors de portée d'un autre apprenant | Garantie que le `run_as` n'est posé que sur un job créé par le formateur |
| Relecteur sécurité (revue avant ship) | Le constat est fermé avant le passage en public | Critères de refus, tests qui prouvent le refus |

---

## 2. Contraintes d'architecture

| Type | Contrainte | Impact |
| --- | --- | --- |
| Technique | Bibliothèque standard Python seulement, CLI `databricks` ≥ 1.28.0 pilotée par `executer_cmd` | Le créateur et les tâches se lisent par `jobs list --name … --expand-tasks -o json`, l'identité par `current-user me` ; pas de SDK |
| Convention | Codes de sortie documentés : 4 = droit refusé **ou garde de sécurité** (`docs/howto/lancer-la-lane.md:40`) | Le refus reprend le code 4 au lieu d'un nouveau code (ADR-003) |
| Environnement d'exécution | L'API ajoute des clés par défaut aux tâches (`disabled`, `run_if`, `timeout_seconds`, `email_notifications` ; relevé le 2026-12-08) | Comparer tous les réglages à `l07.json` refuserait le job légitime : on ne compare que les champs de sécurité (ADR-002) |
| Convention | Journal à un seul niveau par `journal(OUTIL, …)` | `not-architecture-shaping` |
| Processus | Faux workspace `tests/faux_workspace.py` pour les tests (pas de réseau) | Le faux doit renvoyer `creator_user_name` et `settings.tasks`, et répondre à `current-user me` |

---

## 3. Contexte et périmètre

### 3.1 Frontière du système

Le périmètre est l'étape du job `l07` dans `preparer.py`, que `reinitialiser` réutilise. La garde lit, compare, puis soit laisse le flux existant continuer, soit l'arrête.

Éléments de la frontière :

- Elle fournit : une décision d'accepter ou de refuser un job `l07-<slug>` existant.
- Elle ne fournit pas : la suppression d'un job, une garde sur les autres jobs, un changement des réglages du workspace.

### 3.2 Acteurs et interfaces externes

| Objet externe | Type | Entrée | Sortie | Interface/canal | Exigence de qualité |
| --- | --- | --- | --- | --- | --- |
| API Jobs de Databricks | API externe | `--name l07-<slug>`, `--expand-tasks` | Liste `[{job_id, creator_user_name, settings{tasks[]}}]` | CLI `databricks jobs list -o json` (profil formateur) | Même délai qu'`executer_cmd` (180 s) ; sortie non JSON → code 7 |
| SCIM Me de Databricks | API externe | — | `{userName, …}` | CLI `databricks current-user me -o json` (profil formateur) | Lu seulement quand un job existe (un appel par apprenant concerné, sans cache) ; `userName` absent → code 7 |
| `preparation/jobs/l07.json` | Fichier | — | `tasks[].notebook_task.notebook_path` de référence | lecture locale | Source unique du chemin attendu |
| Formateur | Utilisateur | lance `preparer.py` / `reinitialiser` | code de sortie, lignes de `journal` | stdio | Message qui nomme le job et son créateur |

### 3.3 Dans le périmètre

- Lecture du créateur et des tâches du job existant dans `_job_id`.
- Comparaison avec l'identité du formateur et avec le chemin du modèle.
- Code 4 sans modifier le job, sur tous les chemins (premier passage, relance, relecture après délai).
- Tests et faux workspace.
- La ligne « code 4 » de `docs/howto/preparer-une-session.md`.

### 3.4 Hors périmètre

- Suppression automatique d'un job étranger (1.3).
- La course dans `reinitialiser` (1.3).
- Les jobs `l06` et `l09` (1.3).

---

## 4. Stratégie de solution

| Objectif qualité / contrainte | Stratégie | Détails |
| --- | --- | --- |
| P0 aucune élévation | Comparer `creator_user_name` au `userName` du profil formateur avant toute écriture sur le job | §5.2, ADR-002 |
| P0 aucun notebook étranger | Chaque tâche doit avoir un `notebook_task` dont le `notebook_path` est celui du modèle | §5.2, ADR-002 |
| Garde sur tous les chemins | Placer le contrôle dans `_job_id`, appelé par la relance et par la relecture après délai | ADR-001 |
| P1 aucune régression | Tolérer les clés par défaut ajoutées par l'API ; ne comparer que le créateur et le chemin du notebook | ADR-002 |
| Convention des codes de sortie | Refus = `Echec(4)`, avant toute écriture | ADR-003 |
| P2 refus diagnosticable | Ligne de `journal` : nom, id, créateur, raison | §6.2 |
| Contrainte stdlib + CLI | `jobs list --expand-tasks` et `current-user me` par `_json` | §5.1 |

---

## 5. Vue des blocs

### 5.1 Niveau 1

```mermaid
flowchart LR
  JL[_job_l07] --> JI[_job_id + garde]
  JI --> CLI[(CLI databricks)]
  JI --> MOD[l07.json]
  JI --> MOI[_formateur]
  MOI --> CLI
```

| Nom | Responsabilité | Interface externe | Dépendances | Exigence de qualité | Emplacement | Risque |
| --- | --- | --- | --- | --- | --- | --- |
| `_job_l07` | Créer ou rejouer le job l07 d'un apprenant ; **ne vérifie pas** lui-même l'origine du job (ADR-001) | `(cfg, email) -> None`, `Echec` | `_job_id`, `_cmd` | Inchangé pour un job légitime | `outils/preparer.py:192` | Faible |
| `_job_id` + garde | Trouver le job par son nom, le refuser s'il est étranger | `(cfg, nom) -> int \| None`, `Echec(4)`, `Echec(7)` | `_json`, `_formateur`, `l07.json` | Aucune écriture avant la décision | `outils/preparer.py:183` | Moyen (faux refus si les critères sont faux) |
| `_formateur` | `userName` du profil formateur, lu à la demande | `(cfg) -> str` | `_json("current-user", "me")` | 1 appel par job existant | `outils/preparer.py` (nouveau) | Faible |

### 5.2 Niveau 2 : la garde dans `_job_id`

Ordre :

1. `jobs list --name <nom> --expand-tasks -o json`.
2. 0 job → `None`. Plus d'un → `Echec(7)` (inchangé).
3. 1 job `j` :
   - `j.creator_user_name` différent de `_formateur(cfg)` → raison « créateur ».
   - Liste `tasks` vide, ou une tâche sans `notebook_task`, ou un `notebook_path` différent du chemin du modèle → raison « tâches ».
   - Une raison au moins → journal `job <nom> (<id>) refusé : <raison>, créateur <creator>`, puis `Echec(4)`.
4. Sinon, renvoyer `job_id`.

Chemin attendu : lu dans `preparation/jobs/l07.json` (`tasks[*].notebook_task.notebook_path`), jamais recopié dans le code.

---

## 6. Vue d'exécution

### 6.1 Chemin principal (relance sur un job légitime)

```mermaid
sequenceDiagram
  participant P as _job_l07
  participant G as _job_id (garde)
  participant C as CLI (profil formateur)
  P->>G: nom = l07-<slug>
  G->>C: jobs list --name nom --expand-tasks
  C-->>G: [{job_id, creator_user_name = formateur, tasks = [l07_ingestion]}]
  G->>C: current-user me
  C-->>G: userName = formateur
  G-->>P: job_id
  P->>C: jobs update {run_as}
  P->>C: permissions update jobs CAN_MANAGE_RUN
```

### 6.2 Chemin d'échec clé : job étranger (échec du contrôle de droits)

1. `_job_id` reçoit un job dont le `creator_user_name` est l'apprenant A, ou dont une tâche a pour `notebook_path` `/Users/A/x`.
2. Journal : `job l07-<slug> (<id>) refusé : créateur|tâches, créateur <creator>`.
3. `Echec(4)` remonte jusqu'à `preparer()`, qui renvoie 4 et ne traite aucun apprenant suivant.
4. Aucun `jobs update`, aucun `permissions update` sur cet id.
5. Remède du formateur (doc) : inspecter le job, le supprimer par `databricks jobs delete <id>`, puis relancer `preparer`.

Autres chemins d'échec : `current-user me` sans `userName`, ou job sans `creator_user_name` → `Echec(7)` (réponse inattendue, comportement existant de `_champ`).

### 6.3 Démarrage / relance

Aucun état persistant, aucun cache : `_formateur` relit l'identité à chaque job existant (YAGNI ; quelques appels par session).

---

## 7. Vue de déploiement

> Sans objet : script CLI local, sans unité de déploiement propre (niveau S).

## 8. Concepts transverses

> Sans objet comme chapitre à part : le journal suit la convention existante (un seul niveau, `journal`, §2), et les erreurs suivent la convention `Echec(code)` (ADR-003).

---

## 9. Décisions d'architecture

### ADR-001 : garde dans `_job_id` plutôt que dans `_job_l07`

- **Statut** : proposée
- **Contexte** : deux chemins acceptent un job existant : la relance (`outils/preparer.py:194`) et la relecture après un délai dépassé sur `jobs create` (`outils/preparer.py:209`). Le second est aussi une fenêtre où un job étranger peut apparaître. Garder un seul chemin laisse l'autre ouvert.
- **Décision** : le contrôle se trouve dans `_job_id`, donc tous les appelants sont gardés.
  - Option écartée A : contrôle dans `_job_l07` après `_job_id`. Pourquoi : il faudrait le répéter sur les deux chemins, et un futur chemin l'oublierait.
- **Conséquences** :
  - Positive : un seul endroit à tester ; tous les appelants sont couverts.
  - Négative : `_job_id` devient propre à l07 (chemin du modèle). C'est acceptable car il n'a pas d'autre appelant (`nettoyer` et `supprimer_objets` appellent `jobs list` directement).

### ADR-002 : critères = formateur créateur + chemin du notebook du modèle

- **Statut** : proposée
- **Contexte** : l'API ajoute des clés par défaut aux tâches (relevé le 2026-12-08 : `disabled`, `run_if`, `timeout_seconds`, `email_notifications`). L'attaque demande soit un job créé par A (A garde ses droits de propriétaire), soit une tâche qui exécute un notebook que A contrôle.
- **Décision** : accepter le job seulement si `creator_user_name` est le `userName` du profil formateur, ET si chaque tâche a un `notebook_task` dont le `notebook_path` est celui du modèle.
  - Option écartée A : comparaison complète avec `l07.json`. Pourquoi : les clés par défaut provoquent un faux refus à chaque relance légitime.
  - Option écartée B : le créateur seul. Pourquoi : un job créé autrefois par le formateur puis modifié par un autre admin ne serait pas vérifié sur ce qu'il exécute. Le contrôle du chemin coûte une ligne.
  - Option écartée C : une étiquette secrète dans les réglages. Pourquoi : quiconque peut voir le job lit ses étiquettes, elles ne prouvent donc rien.
- **Conséquences** :
  - Positive : ferme les deux conditions de l'attaque, sans faux refus.
  - Négative : les `base_parameters` ne sont pas contrôlés. Le formateur peut toujours changer la table source légitimement, et un apprenant ne peut pas modifier un job dont il n'est pas propriétaire (il n'a que `CAN_MANAGE_RUN`).
  - Négative : si deux formateurs se relaient avec des profils différents, un job créé par l'autre formateur est refusé (code 4). Le remède est de le supprimer puis de relancer.

### ADR-003 : refus = code 4, job intact, pas de suppression automatique

- **Statut** : proposée
- **Contexte** : le code 4 veut déjà dire « garde de sécurité » pour la lane. Supprimer automatiquement le job étranger ferait disparaître un objet créé par l'apprenant, et avec lui la trace de la tentative.
- **Décision** : `Echec(4)` avant toute écriture. Le job reste en place, le formateur le supprime à la main.
  - Option écartée A : nouveau code 8. Pourquoi : il double le sens de 4 (« garde de sécurité ») et allonge la table documentée sans rien apporter.
  - Option écartée B : supprimer puis recréer. Pourquoi : cela efface la preuve, et cela répare en silence une situation que le formateur doit connaître.
- **Conséquences** :
  - Positive : la tentative reste visible et peut être examinée ; les codes documentés ne changent pas.
  - Négative : la préparation s'arrête au premier job étranger. Les apprenants suivants ne sont pas préparés tant qu'on ne relance pas.

---

## 10. Exigences de qualité

> Sans objet comme chapitre complet (niveau S). Les scénarios du 1.4 servent de référence d'acceptation. Chacun correspond à un test dans `tests/test_preparer.py` : créateur étranger → 4 et aucune écriture ; chemin étranger → 4 et aucune écriture ; tâche sans `notebook_task` → 4 ; job étranger retrouvé après un délai sur `create` → 4 ; relance légitime → 0 (tests existants).

---

## 11. Risques et dette technique

### 11.1 Risques

| Risque | Déclencheur | Impact | Atténuation | Vérification | Responsable | Priorité |
| --- | --- | --- | --- | --- | --- | --- |
| Faux refus du job légitime | `creator_user_name` et `userName` diffèrent de format (casse, SP) | Préparation bloquée au code 4 | Comparaison exacte, vérifiée sur le workspace réel (deux adresses e-mail pour un profil utilisateur) | Passage réel de `preparer` après la fusion, code 0 | Formateur | P1 |
| Apprenants non préparés après un refus | Job étranger sur un apprenant en début de liste | Session à moitié préparée | Message avec le remède ; la relance est idempotente | Test : refus → 4, puis suppression → 0 | Formateur | P2 |
| Course dans `reinitialiser` | A crée le job entre `delete` et `create` (quelques secondes) | Job étranger refusé (code 4) par la garde ; reste un déni de service (préparation bloquée) | Garde dans `_job_id` (ADR-001) | — | Formateur | P2 |

### 11.2 Dette technique

Cette solution n'ajoute aucune dette technique.

---

## 12. Glossaire

| Terme | Sens | Synonymes / anglais | Où il apparaît |
| --- | --- | --- | --- |
| WU | Utilisateur du workspace : identité non admin | workspace user | §1.1 |
| SP | Service principal : identité non humaine | service principal | §11.1 |
| `run_as` | Identité sous laquelle tournent les runs d'un job | run as | §1.1, §6.1 |
| `CAN_MANAGE_RUN` | Droit de lancer et d'annuler les runs d'un job | — | §1.1 |
| Slug | Identifiant tiré de la partie locale de l'e-mail, `[a-z0-9_]` | — | §1.1 |
| Garde | Contrôle qui refuse avant toute écriture | guard | §4, §5.2 |
| Modèle | `preparation/jobs/l07.json` | template | §3.2, ADR-002 |
| CLI | Outil en ligne de commande `databricks` | command-line interface | §2 |
| SCIM | API d'identité (`current-user me`) | System for Cross-domain Identity Management | §3.2 |
