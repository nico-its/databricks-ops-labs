# Revue ingénierie : dossier de formation en lecture seule (racine du workspace)

> Revue par `/plan-eng-review` le 2026-12-08, branche `feat/outillage` (d9549fe).
> Cible fixe : `docs/plans/2026-12-08-racine-workspace-plan.md`, nommée par la demande (plan déjà amendé par la revue CEO).
> Spec : `docs/arch/2026-12-08-racine-workspace-spec.md`. Revue CEO : `docs/plans/2026-12-08-racine-workspace-ceo-review.md` (C1 coupé, C2 gardé, R1, S3, E2, O8 appliqués).
> Décisions : l'option recommandée est retenue d'office (consigne de l'opérateur ; aucun choix irréversible ni élargissement rencontré).
> Faits mesurés le 2026-12-08 fournis par l'opérateur, non re-sondés (ACL de la racine et de `/Workspace/formation`, refus du WU, forme de `permissions get directories`).

## Étape 0 : périmètre

**A. Évaluation.**
- **Code existant qui résout déjà chaque sous-problème :**
  - lecture et code 7 : `_json` / `_lire` / `_champ` / `_inattendu` (`outils/preparer.py:73-96`) ;
  - codes : `Echec` (`:34`) ; journal : `journal` (passe par `sans_secret`) ;
  - id du dossier : déjà lu dans `_notebooks` (`:162-163`) ;
  - tests : `FauxWorkspace.cmd` (`tests/faux_workspace.py:53`), `_remplacer` (`tests/test_preparer.py:284`), `_ordre` (`:28`).
- **Changement minimal :** une fonction privée de ~15 lignes, un appel, une réponse du faux, 4 tests (dont 2 paramétrés), docs. Rien de plus.
- **Complexité :** 7 fichiers modifiés (6 du plan d'origine + la spec, ajoutée par la revue CEO), 0 nouvelle classe. Sous le seuil de 8 fichiers et 2 classes : le point B est sauté.
- **Recherche :** aucun nouveau modèle d'architecture ni d'infrastructure. Recherche non nécessaire.
- **TODOS.md :** ce plan ferme `TODOS.md:19`, `:23`, `:24`. Il ne bloque rien d'autre ; les P2/P3 restants sont indépendants.
- **Distribution :** aucun nouvel artefact.
- **Historique :** `outils/preparer.py` a reçu la garde l07 (`c9b8b26`, `cc9e7b8`) sur le même modèle (lecture, raison, journal, `Echec(4)`). Pas de revert.

**C. Constats de périmètre.** Aucun problème trouvé. Résultat : `scope accepted as-is`.

**Lignes de réalité.**
- REALITY: premise-table pass 4 prémisses avec preuve (`set` ne remplace que les droits directs : `--help` CLI 1.28.0, appel `outils/preparer.py:164` ; ACL effective mesurée `docs/arch/2026-12-08-racine-workspace-spec.md:36` ; le faux répond `{}` aux commandes inconnues, donc sans l'étape 1 toute la suite rendrait 7 `tests/faux_workspace.py:93` ; `_remplacer` filtre par préfixe `tests/test_preparer.py:284-291`), unverified=0
- REALITY: already-done pass aucun commit ne contient `_verifier_dossier_ferme` (`git log --all -S`) `outils/preparer.py:155`
- REALITY: surface-check pass `databricks permissions get directories <id> -o json` vérifié par `--help` (CLI 1.28.0) ; `-o json` déjà utilisé pour `workspace get-status` `outils/preparer.py:162`
- REALITY: binding-decisions pass décisions de branche : revue CEO de ce plan (C1 couper l'exemption du formateur) et revue CEO de la garde l07 ; le plan les suit `docs/plans/2026-12-08-racine-workspace-ceo-review.md:1`
- REALITY: numbers pass 72 tests au départ [measured: `pytest -q tests/test_preparer.py`] ; id 4242 du faux `tests/faux_workspace.py:59` ; codes 4 et 7 `outils/preparer.py:75`
- REALITY: deferred-asks pass aucune issue liée ; les demandes de `TODOS.md` sont toutes couvertes `TODOS.md:24`
- REALITY: pr-count pass pas de `.gstack/ship-policy.json` ; une seule PR `feat/outillage` → `main` `docs/plans/2026-12-08-racine-workspace-plan.md:1`

PLAN_REALITY: phase=eng rows=7/7 missing=none unverified=0 verdict=complete

## Section 1 : architecture

```
  _notebooks(cfg)                                  outils/preparer.py:155
    mkdirs ─> get-status ─> id_ ─> permissions set (ACL_DOSSIER)
                                    │
                                    ▼
                    _verifier_dossier_ferme(cfg, id_)   [nouveau, privé]
                      _json("permissions","get","directories",id_,"-o","json", attendu=dict)
                      acl = _champ(r, "access_control_list")             ─ absente ─> 7
                      pour e dans acl :
                        principal = 1re clé de (group_name, user_name, service_principal_name) ─ aucune ─> 7
                        si principal == groupe admins : suivante
                        pour p dans _champ(e, "all_permissions") :          ─ absente ─> 7
                          _champ(p, "permission_level") != "CAN_READ"     ─> journal(refus+remède) ─> Echec(4)
                      journal(« en lecture seule pour les apprenants »)
                                    │
                                    ▼
                    _importer(...) ×N ─> preparer: _apprenant ─> jobs create
```
- Frontières : la garde est privée à `preparer.py`, sans nouvel appelant. `lane.py` et `nettoyer.py` importent d'autres symboles (`outils/lane.py:16`, `outils/nettoyer.py:9`) : inchangés.
- Panne réaliste : une entrée système inconnue (autre groupe intégré) avec un droit non-lecture → faux refus en code 4, message qui la nomme ; couverte par la tâche 2 étape 1.
- Sécurité : la garde ne fait que lire ; le remède est affiché, jamais exécuté (spec ADR-003).
- Distribution : sans objet.
- Deux formes : sans objet (fonction privée, pas de nouvelle frontière ni de surface publique).

Aucun problème trouvé.

Dispositions : —

## Section 2 : qualité du code

`[INFORMATIONAL] (confidence: 7/10) docs/plans/2026-12-08-racine-workspace-plan.md:80 — E4 : l'étape 4 ne disait pas comment lire `permission_level` et `inherited`. Code qui motive : `outils/preparer.py:89-92` (`def _champ(obj, cle, quoi): if cle not in obj: raise _inattendu(...)`) est la convention ; un `p["permission_level"]` donnerait une `KeyError` non rattrapée par `preparer()` (`:276-281` ne rattrape que `ErreurFormat` et `Echec`).`

- Organisation : même modèle que `_job_id` (`outils/preparer.py:188-211`). Pas de code partagé à extraire : un seul appelant.
- Docstring obsolète de `_notebooks` (`:158-159`) : déjà prévue par la tâche 1.
- Complexité : 4 branches, sous le seuil de 5.

Dispositions : E4 approuvé (option recommandée, auto-décision) : `permission_level` par `_champ`, `inherited` absent = « direct » (message seulement). Appliqué à l'étape 4.

## Section 3 : tests

Cadre : pytest (`tests/`, `/usr/bin/env python3 -m pytest`). Lecture faite de `outils/preparer.py` et `tests/faux_workspace.py` en entier, `tests/test_preparer.py:1-80` et `:284-291`.

```
CODE PATHS                                                   PARCOURS
[+] outils/preparer.py                                       [+] Formateur lance preparer
  ├── _notebooks()                                             ├── [★★★ PRÉVU] racine restreinte -> 0 + ligne (ferme_accepte)
  │   ├── [★★★ PRÉVU] ordre set -> get -> import (cree_tout, E1)├── [★★★ PRÉVU] racine rouverte -> 4 + remède (heritage_refuse)
  │   └── [★★  EXISTANT] set ACL_DOSSIER (:73 test lecture seule)└── [RÉEL] Task 2 : preparer, lanes L07-L09
  └── _verifier_dossier_ferme()
      ├── [★★★ PRÉVU] users CAN_MANAGE hérité -> 4, aucun import, message
      ├── [★★★ PRÉVU] groupe / SP / user nommé non-lecture -> 4, principal nommé (×3, E3)
      ├── [★★★ PRÉVU] admins CAN_MANAGE ignoré, users CAN_READ ×2 -> 0 + ligne (E2)
      ├── [★★★ PRÉVU] access_control_list absente -> 7
      ├── [★★★ PRÉVU] all_permissions absente -> 7
      ├── [★★★ PRÉVU] aucune clé de principal -> 7
      └── [★★  CLI en échec -> Echec(code)] couvert par _ok, tests existants

COVERAGE: 11/11 chemins avec un test prévu ou existant | Code: 9/9 | Parcours: 2/2 (dont réel)
QUALITY: ★★★:9 ★★:2 | GAPS: 0 après amendements
```

Constats (avant amendement) :
- `[INFORMATIONAL] (confidence: 9/10) tests/test_preparer.py:42-43 — E1 : `_ordre(ws.appels, ..., "permissions set directories 4242", "workspace import /Workspace/formation/notebooks/", ...)` ne connaît pas l'appel `permissions get`. Une garde déplacée avant le `set` passerait tous les tests prévus (elle refuserait à tort un droit direct que le `set` aurait retiré).`
- `[INFORMATIONAL] (confidence: 8/10) docs/plans/2026-12-08-racine-workspace-plan.md:67 — E2 : la ligne d'acceptation (O8 de la revue CEO) n'avait aucun test ; `test_dossier_ferme_accepte(ws)` ne lisait pas `capsys`.`
- `[INFORMATIONAL] (confidence: 8/10) docs/plans/2026-12-08-racine-workspace-plan.md:64 — E3 : le test paramétré ne vérifiait que le code 4 ; la lecture du principal par `service_principal_name` ou `user_name` (objectif P1 de la spec 1.4 : refus diagnosticable) n'était pas prouvée.`

Règle de régression : la suite existante (72 tests) doit rester verte après l'étape 1 (le faux rend `{}` par défaut, `tests/faux_workspace.py:93` ; sans ACL saine par défaut, tout `preparer` rendrait 7). Contrat déjà écrit dans le plan (« Suite verte inchangée ») ; repris tel quel.

Tests rendus obsolètes : aucun.

Dispositions : E1, E2, E3 approuvés (options recommandées, auto-décision) et appliqués aux étapes 2 et 3 du plan (sélecteur RED élargi à `cree_tout`). Test plan écrit : `docs/plans/2026-12-08-racine-workspace-test-plan.md` (copie de `~/.gstack/projects/nico-its-databricks-ops-labs/nico-feat-outillage-eng-review-test-plan-20261208-121409.md`).

## Section 4 : performance

Un appel CLI par `preparer`, hors boucle, délai de 180 s hérité de `_cmd`. ACL de quelques entrées. Aucun problème trouvé.

Dispositions : —

## Voix extérieure

`codex_reviews` = disabled : aucune revue extérieure, aucun remplaçant. Couverture : désactivée, enregistrée.

## Décisions

| ID | Constat | Option retenue | Réponse | Périmètre accepté |
|---|---|---|---|---|
| E1 | ordre set → get → import non testé | ajouter l'appel à `_ordre` de `cree_tout` | auto-décision (recommandée) | étape 2, étape 3 (`-k "dossier or cree_tout"`) |
| E2 | ligne d'acceptation non testée | `capsys` dans `ferme_accepte` | auto-décision (recommandée) | étape 2 ; Task 2 étape 1 attend la ligne |
| E3 | principal non vérifié dans le message | assertion du message dans le test paramétré | auto-décision (recommandée) | étape 2 |
| E4 | lecture de `permission_level` / `inherited` non précisée | `_champ` / « direct » par défaut | auto-décision (recommandée) | étape 4 |

Approval readiness: PASS (E1, E2, E3, E4 : consigne d'auto-décision de l'opérateur, option recommandée, périmètre ci-dessus).

## Hors périmètre

- Garde dans `reinitialiser` ou la lane : non proposée (revue CEO, R1 ; l'exposition des contrôles est bornée par leur réimport juste avant chaque jeu, `outils/lane.py:50-52`).
- Exemption du formateur : coupée par la revue CEO (C1).

## Ce qui existe déjà

Tout est réutilisé : `_json`, `_champ`, `_inattendu`, `Echec`, `journal`, l'id du dossier, le faux workspace, `_remplacer`, `_ordre`. Rien n'est reconstruit.

## Modes de panne

| Chemin | Panne réaliste | Test | Gestion | Visible |
|---|---|---|---|---|
| garde, ACL ouverte | admin rouvre la racine | oui | `Echec(4)` + remède | oui |
| garde, entrée inconnue | groupe système avec droit non-lecture | réel (Task 2) | `Echec(4)` nommé | oui |
| garde, réponse inattendue | API change de forme | oui (×3) | `Echec(7)` + clé | oui |
| garde, CLI en échec | réseau, droits, délai | existant (`_ok`) | `Echec(code)` | oui |

0 trou critique.

## Parallélisation

Sequential implementation, no parallelization opportunity.

## Tâches d'implémentation

Toutes déjà intégrées au plan (tâche 1). Liste JSONL pour `/autoplan` non écrite (écritures limitées par la demande) : non persistée. `gstack-tasks prior --phase eng-review` : aucune liste antérieure.

- [ ] **T1 (P1, humain ~10 min / CC ~2 min)** — tests — garde lue entre `set` et import
  - Source : section 3, E1
  - Fichiers : `tests/test_preparer.py`
  - Vérif : `python3 -m pytest -q tests/test_preparer.py -k cree_tout`
- [ ] **T2 (P2, humain ~10 min / CC ~2 min)** — tests — ligne d'acceptation et principal dans le message
  - Source : section 3, E2 et E3
  - Fichiers : `tests/test_preparer.py`
  - Vérif : `python3 -m pytest -q tests/test_preparer.py -k dossier`
- [ ] **T3 (P2, humain ~5 min / CC ~1 min)** — garde — `permission_level` par `_champ`
  - Source : section 2, E4
  - Fichiers : `outils/preparer.py`
  - Vérif : `test_dossier_acl_illisible`

## Résumé

- Step 0: Scope Challenge — scope accepted as-is
- Reality rows: 7/7 applicable rows emitted (`PLAN_REALITY` complete), 0 unverified premises
- Architecture Review: 0 issues found
- Code Quality Review: 1 issue found (E4)
- Test Review: diagram produced, 3 gaps identified (E1, E2, E3), all closed in the plan
- Performance Review: 0 issues found
- NOT in scope: written
- What already exists: written
- TODOS.md updates: 0 items proposed to user
- Failure modes: 0 critical gaps flagged
- Unresolved decisions: 0 in this review
- Outside voice: codex, disabled (codex_reviews disabled)
- Parallelization: 1 lane, 0 parallel / 1 sequential
- Lake Score: N/A

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 2 | CLEAR | mode: SCOPE_REDUCTION, 0 critical gaps |
| Outside Review | codex (plan review) | Independent 2nd opinion | 0 | disabled | codex_reviews disabled, no completed external review |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 2 | ISSUES OPEN | 4 issues, 0 critical gaps (tous appliqués au plan, aucune décision ouverte) |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled, no completed external review.
- **VERDICT:** CEO CLEARED. Eng : 4 constats, tous résolus dans le plan ; le statut reste `issues_open` par la règle du journal (un constat, même corrigé, n'est pas « clean ») — eng review required.

NO UNRESOLVED DECISIONS
