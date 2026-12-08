# Revue ingénierie : garde sur le job l07 existant

> Revue par `/plan-eng-review` le 2026-12-08, branche `feat/outillage` (99e7494).
> Cible fixe : `docs/plans/2026-12-08-garde-job-l07-plan.md`, nommée par la demande.
> Spec : `docs/arch/2026-12-08-garde-job-l07-spec.md`. Revue CEO : `docs/plans/2026-12-08-garde-job-l07-ceo-review.md` (C1 et C2 gardées, C3 appliquée).
> Décisions : l'option recommandée est retenue d'office (consigne de l'opérateur).

## Étape 0 : périmètre

**A. Évaluation.**
- **Code existant qui résout déjà chaque sous-problème :**
  - `_json` / `_lire` / `_champ` (`outils/preparer.py:78-96`) : lecture des réponses et code 7.
  - `Echec` (`:31`).
  - `journal`.
  - `_remplacer` (`tests/test_preparer.py`) : simuler une réponse de la CLI.
  - `FauxWorkspace.jobs` (`tests/faux_workspace.py:15`).
- **Changement minimal :** une garde dans `_job_id`, plus `_formateur`. Rien de plus.
- **Complexité :** 4 fichiers modifiés, 0 nouvelle classe. Sous le seuil de 8 fichiers et 2 classes : le point B est sauté.
- **Recherche :** aucun nouveau modèle d'architecture ni d'infrastructure. Recherche non nécessaire.
- **TODOS.md :** le point « ACL effective de `/Workspace/formation` » est indépendant ; ce plan ne le bloque ni ne le débloque.
- **Distribution :** aucun nouvel artefact.
- **Historique :**
  - `outils/preparer.py` a déjà reçu deux correctifs sur le job l07 : `75434ef` (run_as) et `c4b6cd6` (pas de double création).
  - Aucun revert.
  - Ce plan prolonge la même ligne. C'est un point à surveiller (le chemin l07 accumule des gardes), pas un signal d'architecture cassée.

**C. Constats de périmètre.** Aucun problème trouvé. Résultat : `scope accepted as-is`.

**Lignes de réalité.**
- REALITY: premise-table pass 4 prémisses avec preuve (adoption sur le nom `outils/preparer.py:186`, update partiel `outils/preparer.py:202`, champs de `jobs list --expand-tasks` relevés le 2026-12-08 `docs/plans/2026-12-08-garde-job-l07-ceo-review.md:1`, code 4 = garde `docs/howto/lancer-la-lane.md:40`), unverified=0
- REALITY: already-done pass dernier commit sur preparer c4b6cd6, sans garde de créateur `outils/preparer.py:183`
- REALITY: surface-check pass `--name` et `--expand-tasks` présents dans `databricks jobs list --help` ; `current-user me` déjà utilisé `outils/lane.py:89`
- REALITY: binding-decisions pass décision CEO du 2026-12-08 (C1-C3) respectée `docs/plans/2026-12-08-garde-job-l07-ceo-review.md:24`
- REALITY: numbers pass seul nombre : ids de test 900/100+, sans mesure `tests/faux_workspace.py:21`
- REALITY: deferred-asks pass aucune issue liée `docs/arch/2026-12-08-garde-job-l07-spec.md:44`
- REALITY: pr-count pass une seule PR, `feat/outillage` `docs/plans/2026-12-08-garde-job-l07-plan.md:1`

## 1. Architecture

```
  _job_l07(cfg, email)
     |
     v
  _job_id(cfg, nom) ----> jobs list --name nom --expand-tasks -o json
     | 0 job  -> None ----------------------------> jobs create (relance=False)
     | >1 job -> Echec(7)                                 | délai (3) -> _job_id (gardée, ADR-001)
     | 1 job  -> _champ job_id, creator_user_name         v
     |           creator != _formateur(cfg) -> Echec(4)   permissions update
     |           tâche non conforme         -> Echec(4)
     |           sinon -> id -> jobs update run_as -> permissions update
```

Deux formes comparées : (1) une garde dans `_job_id` ; (2) une fonction `_verifier_job(cfg, job)` appelée par `_job_l07` aux deux endroits. La forme (1) cache plus de politique derrière la même interface `_job_id`, et un futur appelant ne peut pas l'oublier. Elle est retenue (ADR-001). Drapeaux rouges : « liste synchronisée à la main », écarté, car le chemin est lu dans `l07.json`, pas recopié. Aucun autre drapeau.

Panne réaliste en production : `current-user me` répond en délai → `Echec(3)`, puis l'appel est relancé tel quel par `executer_cmd`. Ce cas est couvert par le comportement existant.

[INFORMATIONAL] (confidence: 6/10) `outils/preparer.py:186` — `jobs = _json(cfg, "jobs", "list", "--name", nom, "-o", "json")`. Le plan lit `settings.get("tasks") or []`. Un job sans clé `settings` serait refusé en code 4 (« tâches ») plutôt qu'en code 7. Le refus reste du côté sûr, et l'API réelle renvoie toujours `settings` (relevé du 2026-12-08). Aucun changement.

Dispositions : constat 1 accepté tel quel (aucun changement nécessaire).

## 2. Qualité du code

`_job_id` passe de 4 à environ 12 lignes, avec 4 branches au plus. Pas de duplication : `nettoyer` / `supprimer_objets` (`outils/preparer.py:302-303`) appellent `jobs list` pour supprimer, ce qui est un autre contrat. Il n'y a rien à mettre en commun. Le diagramme ASCII du §5.2 de la spec correspond au plan.
Aucun problème trouvé.

## 3. Tests

Framework : pytest (`tests/`, `python3 -m pytest -q`).

```
CHEMINS DE CODE                                         FLUX
[+] outils/preparer.py                                  [+] Préparation par le formateur
  ├── _job_id()                                           ├── [★★★ PRÉVU] 2 passages réels, code 0 (tâche 2) [→E2E]
  │   ├── [★★★ EXISTANT] 0 job -> création            └── [★★★ PRÉVU] refus lisible, code 4 + remède (howto)
  │   ├── [★★★ EXISTANT] >1 job -> 7 (test_job_l07_en_double_echoue)
  │   ├── [★★★ EXISTANT] sortie invalide -> 7 (paramétré)
  │   ├── [★★★ PRÉVU] créateur étranger -> 4
  │   ├── [★★★ PRÉVU] notebook étranger / sans tâche / tâche en plus / sans notebook -> 4
  │   ├── [★★★ PRÉVU] clés par défaut -> 0
  │   └── [★★★ PRÉVU] --expand-tasks oublié -> le test légitime échoue (faux fidèle, C3)
  ├── _formateur()
  │   └── [★★★ PRÉVU] userName absent -> 7
  └── _job_l07() relecture après délai
      ├── [★★★ EXISTANT] job retrouvé (le sien) -> 0
      └── [★★★ PRÉVU] job étranger retrouvé -> 4

COUVERTURE : 12/12 chemins avec un test prévu ou existant | QUALITÉ : ★★★ partout | LACUNES : 0
```

Règle de régression : relancer sur un job légitime (`test_preparer_rejoue_run_as_sur_job_existant`, `test_preparer_rejoue_sans_ecraser_job`) reste couvert, et le plan exige ces tests verts (étape 5). Aucun test à retirer. Artefact de plan de test : `~/.gstack/projects/nico-its-databricks-ops-labs/nico-feat-outillage-eng-review-test-plan-20261208-095954.md`.
Aucun problème trouvé.

## 4. Performance

Un appel CLI (`current-user me`) de plus par apprenant dont le job existe déjà, soit quelques secondes par session (de l'ordre de 10 apprenants). Pas de boucle sans borne.
Aucun problème trouvé.

## Avis extérieur

Désactivé (`codex_reviews: disabled`). Aucune revue externe.

## Hors périmètre

- Déni de service par un job en double (code 7) : décision CEO, pas d'élévation.
- Course dans `reinitialiser` : hors objectif dans la spec (1.3).
- ACL de `/Workspace/formation` : point déjà dans `TODOS.md`, indépendant.

## Ce qui existe déjà

`_json`, `_lire`, `_champ`, `Echec`, `journal`, `l07.json`, `_remplacer`, `FauxWorkspace` : tous réutilisés.

## Modes d'échec

| Chemin | Échec | Test | Traité | Vu par le formateur |
|---|---|---|---|---|
| `_job_id` | job étranger | oui | arrêt en code 4 | message + remède |
| `_formateur` | réponse sans `userName` | oui | arrêt en code 7 | message |
| `_job_id` | `--expand-tasks` oublié | oui (C3) | — | test rouge |

Aucune lacune critique.

## Parallélisation

Tâche 1 puis tâche 2 (la vérification réelle a besoin du code) : 1 voie séquentielle.

## Implementation Tasks

_Aucune nouvelle tâche pour l'architecture, la qualité, les tests et la performance._ Le plan porte déjà C3 (revue CEO).

## Préparation de l'approbation

Approval readiness: PASS. Aucune nouvelle ligne ; C1 à C3 de la revue CEO reprises telles quelles.

## Résumé

- Step 0: Scope Challenge — scope accepted as-is
- Reality rows: 7/7 applicable rows emitted (PLAN_REALITY complete), 0 unverified premises
- Architecture Review: 1 issue found (informational, no change)
- Code Quality Review: 0 issues found
- Test Review: diagram produced, 0 gaps identified
- Performance Review: 0 issues found
- NOT in scope: written
- What already exists: written
- TODOS.md updates: 0 items proposed to user
- Failure modes: 0 critical gaps flagged
- Unresolved decisions: 0 in this review
- Outside voice: codex, disabled
- Parallelization: 1 lane, 0 parallel / 1 sequential
- Lake Score: N/A

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | CLEAR | mode: SCOPE_REDUCTION, 0 critical gaps |
| Outside Review | codex (plan review) | Independent 2nd opinion | 0 | disabled | codex_reviews disabled, no completed external review |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | CLEAR | 1 issues, 0 critical gaps |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled, no findings.
- **VERDICT:** CEO + ENG CLEARED — ready to implement.

NO UNRESOLVED DECISIONS
