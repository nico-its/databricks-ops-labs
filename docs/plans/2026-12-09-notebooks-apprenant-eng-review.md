# Revue ingénierie : un notebook par lab, déjà dans le workspace

> Revue par `/plan-eng-review` le 2026-12-09, branche `feat/notebooks-apprenant` (base `main`, ceda261).
> Cible fixe : `docs/plans/2026-12-09-notebooks-apprenant-plan.md`, nommée par la demande (plan déjà amendé par la revue CEO).
> Spec : `docs/arch/2026-12-09-notebooks-apprenant-spec.md`. Revue CEO : `docs/plans/2026-12-09-notebooks-apprenant-ceo-review.md` (R1, R2, O1, S1, D1 appliqués ; P1 ouvert).
> Décisions : corrections techniques retenues d'office (option recommandée, consigne de l'opérateur) ; rien de ce qui touche périmètre, pédagogie ou irréversible n'est tranché.
> Preuves : lecture statique, suite actuelle verte (`pytest -q tests` : 352 passés, 1 sauté, à HEAD). Aucune commande `databricks` lancée.

## Étape 0 : périmètre

**A. Évaluation.**
- **Code existant par sous-problème :**
  - lecture du lab : `charger_lab` (`outils/lab.py:57`) ; `t["etapes"]` est déjà validé (`:74-75`) mais pas conservé : le champ `etapes` est le seul ajout ;
  - appel CLI toléré : modèle `_dossiers_git` (`outils/preparer.py:307-317`) ;
  - droits : `_acl` / `_principal` (`:197-203`) ;
  - suppression : `supprimer_objets` + `OBJETS_APPRENANT` (`:25`, `:341-356`), réutilisés par `nettoyer.py:9` et, via `reinitialiser`, par la lane (`outils/lane.py:16`) ;
  - tests : `FauxWorkspace` (`tests/faux_workspace.py`), `_remplacer` (`tests/test_preparer.py:285`), `_ordre` (`:28`).
- **Changement minimal :** `cahier.py` (~60 lignes, pur), `_cahiers` (~25 lignes), une branche de suppression, un champ de `Lab`, faux workspace (~10 lignes), tests, docs.
- **Complexité :** ~20 fichiers dont 10 étapes éditoriales du même gabarit ; 1 module neuf, 0 classe. Pas de réduction proposée : elle toucherait la pédagogie décidée.
- **TODOS.md :** ajoute les 2 dettes du §11.2 ; ne ferme ni ne bloque d'autre ligne.

**C. Constats de périmètre.** Aucun. `scope accepted as-is`.

**Lignes de réalité.**
- REALITY: premise-table pass 7 prémisses avec preuve (`ErreurFormat.code == 7` `outils/config.py:6-11` ; `_ok` lève sur tout code ≠ 0 `outils/preparer.py:59-62` ; branche `else` = schéma `:352-354` ; faux `get-status` = 4242 pour tout chemin `tests/faux_workspace.py:63-64` ; 4242 attendu `tests/test_preparer.py:43`, `:76` ; la lane ne lit pas les étapes : grep `etapes` dans `outils/lane.py` = variable locale de rapport seulement ; aucun test ne construit `Lab(...)` : grep), unverified=2 (forme exacte du message « already exists » et `permissions update directories` : non sondés, consigne)
- REALITY: already-done pass rien de ce plan dans `main` `outils/preparer.py:25`
- REALITY: surface-check finding `permissions update directories` et `workspace import` sans `--overwrite` non vérifiés par `--help` (consigne) ; à confirmer à la Tâche 4 `outils/preparer.py:150`
- REALITY: binding-decisions pass décisions opérateur respectées ; revue CEO du jour suivie `docs/plans/2026-12-09-notebooks-apprenant-ceo-review.md:1`
- REALITY: numbers pass 352 tests [measured: `pytest -q tests`] ; 10 labs [measured] ; ids 4242/5151 [measured: faux] ; ≈ 12 appels CLI par `_cahiers` [estimated : mkdirs, get-status, permissions, 10 imports]
- REALITY: deferred-asks pass aucune issue liée `TODOS.md:1`
- REALITY: pr-count pass une PR `docs/plans/2026-12-09-notebooks-apprenant-plan.md:1`

PLAN_REALITY: phase=eng rows=7/7 missing=none unverified=2 verdict=complete

## Section 1 : architecture

```
  _apprenant(cfg, email)                                   outils/preparer.py:265
    schéma ─> grants ─> warehouse ─> _job_l07 ─> _cahiers(cfg, email)   [NOUVEAU, en dernier]
                                                    │
      textes = [generer(charger_lab(d), d, slug) for d in sorted(labs/*/lab.toml)]  ─ ErreurFormat ─> 7
      _cmd mkdirs /Users/e/formation
      id = _champ(_json get-status, "object_id")                                    ─ illisible ─> 7
      _cmd permissions update directories id {e: CAN_MANAGE} ; journal « CAN_MANAGE posé »
      pour chaque (d, texte) : tmp/<d>.sql ─> r = executer_cmd(import … --language SQL --format SOURCE)
          r.code == 0                       ─> journal « notebook <d> de <slug> créé »
          r.code ≠ 0 et "already exists"   ─> journal « … déjà présent (gardé) »
          sinon                             ─> _ok(r) ─> Echec(code)
  supprimer_objets : … ("dossier","formation") ─> executer_cmd(workspace delete /Users/e/formation --recursive)
          0 ─> « supprimé » │ RESOURCE_DOES_NOT_EXIST ─> « absent » │ autre ─> Echec
```
- **E2 (appliqué)** : l'import ne peut pas passer par `_cmd` : `_ok` lève avant qu'on lise `already exists`. Appel direct `executer_cmd`, comme `_dossiers_git`.
- **E10 (appliqué)** : droit posé avant les imports (le plan le posait après) : un passage interrompu laisse quand même l'apprenant maître de son dossier ; idempotent.
- **E11 (appliqué)** : « une `ErreurFormat` sort avant tout appel CLI pour cet apprenant » est faux : `_cahiers` est appelé en fin de `_apprenant`, après schéma, grants et job. Texte corrigé : « avant tout import de notebook ».
- Couplage : une étape illisible fait échouer `reinitialiser`, donc chaque lab de la lane en code 7 (`outils/lane.py:114`). Bruyant, voulu ; noté au plan (point de revue 3).
- `nettoyer.py` réutilise `OBJETS_APPRENANT` : il supprimera aussi le dossier. Aucun changement de code requis ; `nettoyer` n'attrape que `Echec` (`outils/nettoyer.py:27`), ce que la branche `dossier` lève.

## Section 2 : qualité du code

- **E1 (appliqué)** : le plan et la spec disaient « code 2 » ; `ErreurFormat` vaut 7 (`outils/config.py:6`, et `tests/test_preparer.py` attend 7 pour une collision de slug). `test_etape_illisible_aucun_import` aurait échoué. Plan (contraintes, point 3, test) et spec (§5.2, §6.2) corrigés.
- **E5 (appliqué)** : `supprimer_objets` traite tout genre autre que `job` et `depot_git` comme un schéma (`outils/preparer.py:352`). Ajouter `("dossier", "formation")` sans branche dédiée placée avant le `else` lancerait un 2e `DROP SCHEMA` et ne supprimerait pas le dossier. Plan précisé + test `test_supprimer_un_seul_drop_schema`.
- **E9 (appliqué)** : cible du `monkeypatch` nommée : `preparer.generer` (import `from cahier import generer`).
- **E12 (appliqué)** : « seul jeton » ambigu : `<vous>`, `<nom>`, `<URL de votre workspace>`, `<à compléter>`, `<la cause, en une phrase>` existent dans les étapes. Formulé « seul jeton substitué ».
- **E13 (appliqué, doc)** : chaque « already exists » passe par `cli._fin`, qui le journalise (`outils/cli.py:38-41`) : au 2e `preparer`, ≈ 110 lignes `cli` en plus. Accepté, documenté dans le guide.
- **E14 (noté)** : `executer_cmd` relance une fois sur délai (`outils/cli.py:83`) : un import réussi au 1er essai rend `already exists` au 2e, journalisé « gardé ». État juste, libellé approximatif ; accepté (pas de `relance=False` : un import n'a pas l'effet doublon d'un `jobs create`).
- **E17 (appliqué)** : `generer` boucle sur `lab.controles` (un seul par lab aujourd'hui) au lieu de supposer `[0]`.

## Section 3 : tests

```
  NOUVEAU CHEMIN                                    | TYPE      | TEST
  --------------------------------------------------|-----------|---------------------------------------------
  contrôle SQL en dernière cellule, à l'octet       | unitaire  | test_controle_identique (×10, séparateur inclus, E6)
  contrôle notebook en %python, ligne à ligne       | unitaire  | test_controle_identique (L06, L07)
  contrôle sh → consigne terminal                   | unitaire  | test_controle_identique (L08, L09)
  0 <slug> hors contrôle, en-tête                   | unitaire  | test_slug_substitue (×10)
  bloc ```sql indenté → cellule dédentée            | unitaire  | test_bloc_sql_devient_cellule
  ```sql editeur reste en %md                       | unitaire  | test_bloc_sql_editeur_reste_markdown
  bloc non fermé / <votre_schéma> → 7               | unitaire  | test_bloc_non_ferme, test_ancien_jeton_refuse
  <à compléter> gardé dans une cellule              | unitaire  | test_a_completer_conserve
  lint des étapes                                   | unitaire  | test_etapes_sans_ancien_jeton, test_etapes_slug_quote
  dépôt, droit avant imports, sans --overwrite      | faux ws   | test_preparer_depose_cahiers
  2e preparer gardé                                 | faux ws   | test_cahier_deja_present_garde
  échec d'import → code                             | faux ws   | test_import_cahier_echec
  étape illisible → 7, 0 import                     | faux ws   | test_etape_illisible_aucun_import
  reinitialiser : delete puis « créé »              | faux ws   | test_reinitialiser_recree_cahiers (E4)
  delete absent toléré / autre code propagé         | faux ws   | test_suppression_cahiers_absents, _echec
  un seul DROP SCHEMA                               | faux ws   | test_supprimer_un_seul_drop_schema (E5)
  notebooks L01/L03/L11/L06 joués, lane --tous      | réel      | Tâche 4
```
- **E3 (appliqué)** : le plan faisait rendre 5151 à tout `workspace get-status` ; `tests/test_preparer.py:43` et `:76` attendent `permissions set directories 4242` pour `/Workspace/formation` : 2 tests existants auraient cassé. 5151 seulement sous `/Users/`.
- **E4 (appliqué)** : le faux doit oublier les chemins supprimés par `workspace delete --recursive`, sinon `--reinitialiser` après `preparer` journalise « gardé » et le test d'ordre passe sur un faux comportement.
- **E6 (appliqué)** : `out.endswith(texte)` ne prouve pas que le contrôle est une cellule à part ; assertion sur `"-- COMMAND ----------\n\n" + texte`.
- **E7 (noté)** : pour les contrôles `.py`, le test compare ligne à ligne (`splitlines`), pas à l'octet (fin de ligne finale, `\r\n`). Suffisant : la spec dit « hors préfixe `-- MAGIC` ».
- **E8 (appliqué)** : `tests/test_labs.py` n'existe pas ; le lint va dans `tests/test_etapes.py`.
- Tests existants qui pourraient casser, vérifiés :
  - `test_preparer_cree_tout` : `_ordre` cherche une sous-suite ; les appels `/Users/` ajoutés en fin de `_apprenant` ne la rompent pas. OK.
  - tests de la garde (`_sans_import`) : refus avant `_apprenant`, donc 0 import `/Users/`. OK.
  - `test_preparer_publie_les_controles_notebook` : filtre `/Workspace/formation/controles/`. OK.
  - `test_preparer_rejoue_sans_ecraser_job` : 2e passage → imports `/Users/` en « already exists », aucun `CREATE`. OK si le faux répond code 1 (E3/E4).
  - `test_nettoyer*` : `workspace delete` du faux rend 0. OK.
  - `test_lane*` : `reinitialiser` est remplacé (`tests/test_lane.py:47`, `:320`). OK.
  - `test_lab*` : champ `etapes` avec défaut, en dernier ; aucun `Lab(...)` positionnel dans les tests. OK.
- Lint et négatifs/lane : la lane ne lit pas les étapes, les négatifs sont des scripts ; les corrigés gardent `REVOKE` et le prédicat de `f_region`. Le lint ne vise que `labs/*/etapes/*.md`, pas `tests/fixtures/`. Rien ne casse.

## Section 4 : performance

- `preparer` : ≈ 12 appels CLI par identité de plus (≈ 130 pour 11 identités), accepté par la spec.
- Lane : ≈ 12 appels par `reinitialiser` × ≈ 40 sur `--tous` [estimé] ; mesure ajoutée à la Tâche 4 (O1 de la revue CEO).
- Génération : 10 lectures de fichiers par identité, négligeable ; pas de cache (YAGNI).

## Modes d'échec

| Chemin | Panne réaliste | Test | Traitée | Visible |
|---|---|---|---|---|
| import | message réel différent de « already exists » | non (faux) | non : 2e `preparer` en `Echec(1)` | oui, code 1 et message CLI ; Tâche 4 le verrait |
| import | délai puis relance | non | oui (« gardé ») | oui |
| `permissions update directories` | sous-commande absente en 1.28.0 | non | `Echec(code)` | oui ; Tâche 4 |
| cellule `%python` en notebook SQL serverless | refus | non | non | oui ; Tâche 4 (L06) |
| Home `/Users/<email>` absent | `mkdirs` crée l'arborescence | non | oui | droit explicite posé |

Aucun trou critique (panne muette sans test ni traitement).

## Non retenu (NOT in scope)

- `relance=False` sur l'import (E14) : état juste sans lui.
- Filtrer le journal `cli` des « already exists » (E13) : modifierait `cli.py` pour du confort.
- Substituer `<vous>` par l'e-mail : non demandé, et l'e-mail en clair dans le notebook n'apporte rien.

## Ce qui existe déjà

`_dossiers_git` (tolérance), `_acl`, `charger_lab`, faux workspace, `_remplacer`, `_ordre`.

## Parallélisation

Tâche 1 (docs) et Tâche 2 (`cahier.py`) sont indépendantes sauf le gabarit ```` ```sql editeur ```` ; Tâche 3 dépend de 2. 2 voies : {1} ∥ {2 → 3}, puis 4.

## Résumé

- Step 0: Scope Challenge — scope accepted as-is
- Reality rows: 7/7, 2 prémisses non vérifiées (consigne : pas de commande `databricks`)
- Architecture Review: 3 issues (E2, E10, E11), appliqués
- Code Quality Review: 6 issues (E1, E5, E9, E12, E13, E17) appliqués, E14 noté
- Test Review: diagramme produit, 5 trous (E3, E4, E6, E8 + double `DROP`) comblés au plan
- Performance Review: 1 constat (coût lane), mesure ajoutée
- NOT in scope: écrit ; What already exists: écrit
- TODOS.md updates: 0 nouveau (les 2 dettes du §11.2 sont déjà au plan)
- Failure modes: 0 trou critique
- Unresolved decisions: 0 technique ; 1 pédagogique héritée de la revue CEO (P1)
- Outside voice: codex désactivé (aucun compte Codex)
- Parallelization: 2 voies

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | DONE_WITH_CONCERNS | mode: HOLD_SCOPE, 5 appliqués, 1 question pédagogique |
| Outside Review | codex (plan review) | Independent 2nd opinion | 0 | disabled | codex_reviews disabled |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | ISSUES OPEN | 15 constats, 0 critique, tous appliqués ou notés |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled, no completed external review.
- **VERDICT:** plan exécutable après corrections ; vérifier à la Tâche 4 le message « already exists », `permissions update directories` et la cellule `%python` en serverless. Une décision pédagogique reste à l'opérateur.

**UNRESOLVED DECISIONS:**
- P1 (revue CEO) : cause L07 pré-remplie ou « à compléter » (pédagogie, opérateur).
