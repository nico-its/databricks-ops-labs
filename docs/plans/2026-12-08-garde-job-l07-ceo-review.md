# Revue CEO : garde sur le job l07 existant

> Revue par `/plan-ceo-review` le 2026-12-08, branche `feat/outillage` (99e7494).
> Plan : `docs/plans/2026-12-08-garde-job-l07-plan.md`. Spec : `docs/arch/2026-12-08-garde-job-l07-spec.md`.
> Mode : SCOPE REDUCTION, choisi dans la demande. Décisions : l'option recommandée est retenue d'office (consigne de l'opérateur pour les pipelines de labs : ne demander que le périmètre, la pédagogie ou l'irréversible).

## Étape 0

**0A. Prémisse.** Le vrai problème : un apprenant peut exécuter son code sous l'identité d'un autre, parce que `preparer.py` adopte un job `l07-<slug>` sur son seul nom (`outils/preparer.py:183-202`). Le plan traite ce problème lui-même, pas un symptôme. Ne rien faire coûte cher : la formule du slug sera publique au passage en public du dépôt, et la fenêtre « première préparation » s'ouvre à chaque session.

**0B. Code existant réutilisé.** `_json` / `_champ` / `_lire` (lecture et code 7), `Echec` (codes), `journal` (journal), `RACINE / "jobs" / "l07.json"` (déjà lu à la création), la convention du code 4 « garde de sécurité » (`docs/howto/lancer-la-lane.md:40`), et la lecture de `current-user me` (modèle : `outils/lane.py:89`). Rien n'est reconstruit.

**0C. Rêve à 12 mois.**
```
  ACTUEL                         CE PLAN                         IDÉAL 12 MOIS
  job adopté sur son nom    -->  adopté si créé par le      -->  objets de formation créés et
  (élévation entre               formateur et s'il exécute       vérifiés par le formateur seul ;
  apprenants)                    le notebook du modèle           création de jobs réservée aux admins
                                                                 (réglage workspace) ou SP dédié
```
Le plan avance vers l'idéal sans le bloquer.

**0E. Mode.** SCOPE REDUCTION (choix explicite). Le plan touche 4 fichiers (`outils/preparer.py`, `tests/faux_workspace.py`, `tests/test_preparer.py`, `docs/howto/preparer-une-session.md`), sous tous les seuils.

Mode : SCOPE REDUCTION ; décisions approuvées : C1, C2 (ci-dessous). Ce mode cherche le cœur minimal ; ici, le plan en est déjà proche.

**0G. Réductions proposées.**

| ID et propriétaire | Contrat et preuve | Actuel | Proposé | Statut | Approbation exacte et périmètre |
|---|---|---|---|---|---|
| C1 (Section 3) | ADR-002 de la spec : contrôle du chemin du notebook en plus du créateur | dans le plan | couper le contrôle du chemin, garder le créateur seul | refusée (garder) | Option recommandée « garder » retenue d'office : une ligne de code, elle ferme l'objectif P0 n°2 de la spec 1.4 |
| C2 (Section 9) | Tâche 2 : vérification sur le workspace réel | dans le plan | couper | refusée (garder) | Option recommandée « garder » retenue d'office : c'est la seule preuve contre le faux refus (risque P1 de la spec 11.1) |
| C3 (Section 6) | Le faux workspace ignore `--expand-tasks` | absent | le faux renvoie `settings` sans `tasks` si le drapeau manque | approuvée | Option recommandée retenue d'office ; appliquée à l'étape 1 de la tâche 1 du plan |

## Lignes de réalité

- REALITY: premise-table pass 4 prémisses vérifiées (adoption sur le nom `outils/preparer.py:186-189` ; mise à jour partielle `:202` ; champs `creator_user_name` et `settings.tasks` renvoyés par `jobs list --expand-tasks`, relevé du 2026-12-08 ; code 4 = garde `docs/howto/lancer-la-lane.md:40`), unverified=0
- REALITY: already-done pass aucun commit sur `outils/preparer.py` depuis le 2026-12-08 `outils/preparer.py:183`
- REALITY: surface-check pass `databricks jobs list --name --expand-tasks` et `current-user me` vérifiés par `--help` et par appel réel `outils/lane.py:89`
- REALITY: binding-decisions pass aucune décision de branche enregistrée ; les ADR-001 à 003 de la spec ne contredisent pas `TODOS.md` `TODOS.md:1`
- REALITY: numbers pass délai de 180 s repris d'executer_cmd `outils/cli.py:155`
- REALITY: deferred-asks pass aucune issue liée ; la course de `reinitialiser` est un hors objectif explicite (spec 1.3) `outils/preparer.py:320`
- REALITY: pr-count pass une seule PR, `feat/outillage` → `main`, ce correctif inclus `docs/plans/2026-12-08-garde-job-l07-plan.md:1`

## Section 1 : architecture

```
  preparer() -> _apprenant() -> _job_l07() -> _job_id() --[garde]--> jobs list --name --expand-tasks
                                     |              |                 current-user me (si 1 job)
                                     |              +-- l07.json (chemin attendu)
                                     +-- jobs update / permissions update   (seulement si la garde accepte)
```
Chemins des données dans `_job_id` : nominal (1 job conforme → id) ; nul (0 job → None, création) ; vide (`tasks` vide ou absent → refus « tâches ») ; erreur (CLI en échec → `Echec(code)` via `_ok` ; JSON inattendu → 7). Pas de nouvel état. Couplage ajouté : `_job_id` dépend de `l07.json`, accepté par l'ADR-001. Retour arrière : `git revert` d'un commit, aucune donnée à migrer.
Aucun problème trouvé.

## Section 2 : erreurs et reprises

```
  CHEMIN                 | CE QUI PEUT ÉCHOUER                 | CLASSE
  -----------------------|-------------------------------------|-----------
  _job_id: jobs list     | délai, droit, CLI absente           | Echec(3/4/5) via _ok
                         | sortie non JSON, clé job_id absente | Echec(7)
                         | creator_user_name absent            | Echec(7) (_champ)
                         | job étranger (créateur ou tâches)   | Echec(4) NOUVEAU
  _formateur             | userName absent, sortie non JSON    | Echec(7)
                         | délai / droit                        | Echec(3/4)

  CLASSE     | REPRISE ? | ACTION                                       | LE FORMATEUR VOIT
  Echec(4)   | N (voulu) | arrêt avant toute écriture, ligne de journal | code 4 + « job … refusé : … »
  Echec(7)   | N (voulu) | arrêt                                        | code 7 + « réponse inattendue de … »
```
Aucun `except` fourre-tout ajouté. Aucun manque.

## Section 3 : sécurité et menaces

| Menace | Probabilité | Impact | Couverte ? |
|---|---|---|---|
| Job pré-créé par un apprenant sous le nom d'un autre | Moyenne | Élevé | Oui (créateur) |
| Job créé par le formateur puis modifié par un autre admin | Faible | Élevé | Oui (chemin, C1 gardé) |
| Variante de casse `L07-<slug>` (le filtre `--name` ignore la casse, d'après `--help`) | Moyenne | Élevé | Oui : le job est renvoyé puis refusé sur son créateur |
| Job étranger à côté du job légitime : 2 résultats → code 7, préparation bloquée | Moyenne | Faible (blocage seulement) | Hors périmètre (déni de service, pas d'élévation) ; message existant « jobs l07 en double » |
| Course dans `reinitialiser` | Faible | Élevé | Hors objectif (spec 1.3) |

Aucun nouveau secret, aucune nouvelle dépendance, aucune injection (le nom de job passe en argument de liste, sans shell).

## Section 4 : données et cas limites

`ENTRÉE (jobs list) -> VALIDATION (nombre, job_id, créateur, tâches) -> DÉCISION -> ÉCRITURE (update, permissions)`
Chemins de traverse : liste vide → création ; plus d'un job → 7 ; `settings` sans `tasks` → refus (le test le couvre, et C3 rend le faux fidèle) ; tâche `spark_python_task` → refus ; clés par défaut de l'API → acceptées (test dédié). Pas d'ordre asynchrone : appels séquentiels dans un même processus. Aucune interaction utilisateur nouvelle.
Aucun cas non traité dans le périmètre.

## Section 5 : qualité du code

Le plan suit les assistants existants. `_formateur` sans cache est volontaire (YAGNI, spec 6.3). Moins de 5 branches ajoutées à `_job_id`.
Aucun problème trouvé.

## Section 6 : tests

Constat C3 : le faux workspace renvoyait les mêmes réglages avec ou sans `--expand-tasks`. Un oubli du drapeau passait donc les tests, puis refusait tous les jobs légitimes sur le workspace réel. Correctif approuvé et porté au plan (tâche 1, étape 1).

| Comportement | Test | Assertion | no_claim |
|---|---|---|---|
| Créateur étranger | `test_job_l07_createur_etranger_refuse` | code 4, aucune écriture sur 900, journal | comportement réel des droits Databricks (faux workspace ; unitaire) |
| Notebook étranger | `test_job_l07_notebook_etranger_refuse` | code 4, aucune écriture | idem |
| Liste de tâches vide, tâche en plus, tâche sans notebook | 3 tests | code 4 | idem |
| Clés par défaut de l'API | `test_job_l07_legitime_avec_cles_par_defaut_accepte` | code 0, droits posés | liste exacte des clés futures de l'API |
| Délai puis job étranger | `test_job_l07_delai_puis_job_etranger_refuse` | code 4, pas de droits | aucune au-delà de ce qu'il protège |
| Identité illisible | `test_job_l07_formateur_illisible` | code 7 | aucune au-delà de ce qu'il protège |
| Format réel du créateur | tâche 2 (passage réel) | code 0 deux fois | aucune au-delà de ce qu'il protège |

## Section 7 : performance

Un appel `current-user me` de plus par apprenant dont le job existe : quelques secondes par session.
Aucun problème trouvé.

## Section 8 : observabilité

La ligne de refus nomme le job, son id, son créateur et la raison ; le remède figure dans le howto (tâche 1, étape 6).
Aucun manque.

## Section 9 : déploiement

Aucun déploiement : outil local. Ordre : fusion, puis tâche 2 sur le workspace réel. Retour arrière : revert.
Aucun risque supplémentaire.

## Section 10 : trajectoire

Réversibilité 5/5. Aucune dette ajoutée. Le couplage `_job_id` ↔ `l07.json` est documenté (ADR-001).

## Section 11 : design

SKIPPED (pas de périmètre UI).

## Avis extérieur

Désactivé (`codex_reviews: disabled`, choix de l'opérateur : pas de Codex). Aucune revue externe.

## Hors périmètre

- Couper le contrôle du chemin (C1) : refusé, l'objectif P0 n°2 le demande.
- Couper la vérification réelle (C2) : refusée, c'est la seule preuve contre le risque P1.
- Déni de service par un job en double (code 7) : rejeté du périmètre, il n'y a pas d'élévation ; le message existe déjà.
- Course de `reinitialiser` : hors objectif dans la spec (1.3).

## Ce qui existe déjà

`_json`, `_champ`, `_lire`, `Echec`, `journal`, `l07.json`, le code 4 de garde, `current-user me` (lane) : tous réutilisés.

## Écart avec l'idéal

Le plan ferme l'élévation par adoption. Reste, pour l'idéal : réserver la création de jobs aux admins du workspace (réglage, hors dépôt).

## Registre des modes d'échec

```
  CHEMIN    | MODE D'ÉCHEC         | REPRISE ? | TEST ? | VU PAR L'UTILISATEUR | JOURNALISÉ ?
  _job_id   | job étranger         | N (arrêt) | O      | code 4 + message     | O
  _job_id   | réponse inattendue   | N (arrêt) | O      | code 7 + message     | O
  _formateur| userName absent      | N (arrêt) | O      | code 7 + message     | O
```
Aucune lacune critique.

## Implementation Tasks

- [ ] **T1 (P1, humain : ~10 min / CC : ~2 min)** : `tests/faux_workspace.py`. Renvoyer `settings` sans `tasks` quand `--expand-tasks` manque.
  - Constat d'origine : Section 6, C3.
  - Fichiers : `tests/faux_workspace.py`.
  - Vérification : `python3 -m pytest -q` est vert, et un oubli du drapeau fait échouer `test_job_l07_legitime_avec_cles_par_defaut_accepte`.

_Aucune nouvelle tâche pour les sections 1, 2, 3, 4, 5, 7, 8, 9 et 10._

## Préparation de l'approbation

Approval readiness: PASS. Lignes C1, C2 et C3 : option recommandée retenue d'office, conformément à la consigne de l'opérateur.

## Résumé

```
  +====================================================================+
  |            MEGA PLAN REVIEW — COMPLETION SUMMARY                   |
  +====================================================================+
  | Mode selected        | SCOPE REDUCTION                             |
  | System Audit         | branche propre, revue /review du 04/12 STALE|
  | Step 0               | 2 coupes proposées et refusées, 1 correctif |
  | Section 1  (Arch)    | 0 issues found                              |
  | Section 2  (Errors)  | 6 error paths mapped, 0 GAPS                |
  | Section 3  (Security)| 1 issue (DoS, out of scope), 0 High open    |
  | Section 4  (Data/UX) | 6 edge cases mapped, 0 unhandled            |
  | Section 5  (Quality) | 0 issues found                              |
  | Section 6  (Tests)   | Diagram produced, 1 gap (fixed: C3)         |
  | Section 7  (Perf)    | 0 issues found                              |
  | Section 8  (Observ)  | 0 gaps found                                |
  | Section 9  (Deploy)  | 0 risks flagged                             |
  | Section 10 (Future)  | Reversibility: 5/5, debt items: 0           |
  | Section 11 (Design)  | SKIPPED (no UI scope)                       |
  +--------------------------------------------------------------------+
  | NOT in scope         | written (4 items)                           |
  | What already exists  | written                                     |
  | Dream state delta    | written                                     |
  | Error/rescue registry| 6 rows, 0 CRITICAL GAPS                     |
  | Failure modes        | 3 total, 0 CRITICAL GAPS                    |
  | TODOS.md updates     | 0 items proposed                            |
  | Scope proposals      | 2 cuts proposed, 0 accepted                 |
  | CEO plan             | skipped by mode                             |
  | Outside voice        | codex disabled                              |
  | Lake Score           | N/A                                         |
  | Diagrams produced    | 3 (architecture, error map, failure modes)  |
  | Stale diagrams found | 0                                           |
  | Unresolved decisions | 0                                           |
  | Reality rows         | 7/7 rows, 0 unverified                      |
  +====================================================================+
```

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | CLEAR | mode: SCOPE_REDUCTION, 0 critical gaps |
| Outside Review | codex (plan review) | Independent 2nd opinion | 0 | disabled | codex_reviews disabled, no completed external review |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 0 | — | — |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled, no findings.
- **VERDICT:** CEO CLEARED, eng review required.

NO UNRESOLVED DECISIONS
