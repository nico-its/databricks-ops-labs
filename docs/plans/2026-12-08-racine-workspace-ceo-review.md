# Revue CEO : dossier de formation en lecture seule (racine du workspace)

> Revue par `/plan-ceo-review` le 2026-12-08, branche `feat/outillage` (d9549fe).
> Plan : `docs/plans/2026-12-08-racine-workspace-plan.md`. Spec : `docs/arch/2026-12-08-racine-workspace-spec.md`.
> Mode : SCOPE REDUCTION, choisi dans la demande. Décisions : l'option recommandée est retenue d'office (consigne de l'opérateur : ne demander que le périmètre qui s'élargit ou l'irréversible ; aucun cas de ce genre rencontré).
> Faits mesurés sur le workspace réel le 2026-12-08, fournis par l'opérateur et non re-sondés : ACL de la racine (id 0) avant et après, ACL effective de `/Workspace/formation`, refus « does not have Manage permissions » pour le WU, écriture du WU toujours possible dans `/Users/<id>` et `/Workspace/Shared`, forme de `permissions get directories <id> -o json`.

## Audit du système

- Branche `feat/outillage`, HEAD d9549fe, 108 fichiers changés contre `main`, aucun stash. Suite `tests/test_preparer.py` verte au départ (72 tests).
- `TODOS.md:19`, `:23`, `:24` : le point « ACL effective » et les deux P1 de la revue finale du ship sont la raison d'être de ce plan.
- Revue précédente sur la branche : CEO SCOPE REDUCTION sur la garde du job l07 (2 coupes proposées, gardées). Même zone (`outils/preparer.py`), même convention (code 4, `_champ`, faux workspace). Aucun retour en arrière constaté.
- Pas de design doc `/office-hours` : la spec tient lieu de source (exécution déléguée, offre de prérequis sautée).
- Aucune portée UI : section 11 sautée.
- Recherche web : sans objet (garde interne sur une API dont la forme est mesurée) ; connaissance interne seulement.

## Étape 0

**0A. Prémisse.** Le vrai problème : un apprenant pouvait réécrire le code partagé que les jobs d'autres apprenants exécutent sous leur identité (`run_as`), et les contrôles joués sous le WU. La faille est fermée sur le workspace réel par un réglage global de l'admin (racine en `CAN_READ` pour `users`). Le plan ne corrige donc pas la faille : il empêche son retour silencieux. C'est le bon problème : le réglage est global, un admin peut le défaire, et rien dans l'outillage ne le verrait. Ne rien faire : la faille P1 revient sans bruit au premier réglage défait, et le passage du dépôt en public la documente.

**0B. Code existant réutilisé.** `_json` / `_champ` / `_inattendu` (lecture et code 7, `outils/preparer.py:73-96`), `Echec` (codes, `:34`), `journal`, l'id du dossier déjà lu dans `_notebooks` (`:162`), le faux workspace et `_remplacer` (`tests/test_preparer.py:284`). Rien n'est reconstruit.

**0C. Rêve à 12 mois.**
```
  ACTUEL                          CE PLAN                          IDÉAL 12 MOIS
  racine restreinte à la main --> preparer refuse (code 4)    -->  code partagé servi d'une source
  le 2026-12-08, rien ne          tout dossier de formation        que les apprenants ne peuvent pas
  vérifie qu'elle le reste        rouvert, remède cité             modifier, vérifiée à chaque usage
```
Le plan avance vers l'idéal sans le bloquer.

**0D.** Aucune nouvelle décision d'approche : l'ADR-001 de la spec (restreindre la racine plutôt que déplacer le code) est acceptée par l'opérateur.

**0E. Mode.** Mode : SCOPE REDUCTION ; approved decisions: none. Ce mode cherche le cœur minimal et propose des coupes une à une ; le plan touche 6 fichiers (`outils/preparer.py`, `tests/faux_workspace.py`, `tests/test_preparer.py`, `docs/howto/preparer-une-session.md`, `docs/reference/constats-workspace.md`, `TODOS.md`), sous tous les seuils. Provenance : choix explicite de la demande, aucune question posée.

**0G. Réductions proposées.**

| ID et propriétaire | Contrat et preuve | Actuel | Proposé | Statut | Approbation exacte et périmètre |
|---|---|---|---|---|---|
| C1 (Section 1) | ADR-002 de la spec (`docs/arch/…-spec.md:188-197`) : `admins` et le `userName` du formateur autorisés au-delà de `CAN_READ`. Or `permissions set` remplace tous les droits directs (`databricks permissions set --help`, CLI 1.28.0 ; appel `outils/preparer.py:164`) : après le `set`, les seules entrées directes sont `users` et `admins`. Une entrée « formateur » ne peut venir que d'un droit direct posé sur la racine. Le profil formateur est admin (spec `:202`) et importe après le `set` (preuve : passages réels de `preparer`). | exemption du formateur, 1 appel `current-user me`, point de revue 4 (état impossible) | couper l'exemption : `admins` seul | approuvée (couper) | Option recommandée « couper » retenue d'office. Appliquée au plan : contraintes globales, points de revue 4 et 5, interfaces, test `ferme_accepte`, étape 6 (aligner la spec). |
| C2 (Section 9) | Tâche 2 étape 3 : lanes L08 et L09 sur le workspace réel | dans le plan | couper (elles prouvent le réglage de l'admin, pas le code du plan) | refusée (garder) | Option recommandée « garder » retenue d'office : seule preuve de bout en bout que le réglage global n'a pas cassé les labs qui écrivent hors de `/Workspace/formation` (`repos create`, `bundle deploy`) ; la mesure du 2026-12-08 ne couvre que `mkdirs` et `import`. Coût : deux lanes. |
| R1 (Section 4) | Spec §11.1 ligne 3 (`…-spec.md:226`) : « la lane suivante passe par `preparer` ». Faux : la lane appelle `reinitialiser` seul (`outils/lane.py:110`, `:173`). | affirmation fausse dans la spec | corriger le texte ; l'atténuation réelle est le réimport de chaque contrôle juste avant son jeu (`outils/lane.py:50-52`) et le `preparer` de la session suivante | approuvée (correction de fait) | Correction d'une affirmation fausse, sans changement de comportement. Étape 6 du plan. Garder aussi `reinitialiser` ou la lane serait un élargissement : non proposé en SCOPE REDUCTION. |
| S3 (Section 3) | La commande de remède est un `set` sur la racine : il efface tout autre droit direct de la racine | commande citée sans mise en garde | mise en garde dans le guide : lire `permissions get directories 0` et reporter les autres entrées | approuvée | Option recommandée retenue d'office ; texte de doc seul, dans le périmètre « documenter le prérequis » (spec 1.2). Étape 6. |
| E2 (Section 2) | Spec §3.2 (`…-spec.md:96`) : « clé absente → 7 ». Le plan ne testait que `access_control_list`. | `all_permissions` absente → `KeyError` non rattrapée (trace Python, pas de code) | `_champ` sur `all_permissions` ; aucune clé de principal → `_inattendu` ; test paramétré | approuvée | Mise en conformité avec la spec, sans nouvelle décision. Contraintes globales, point de revue 5, étapes 2 et 4. |
| O8 (Section 8) | CLAUDE.md : pas de chemin muet. L'acceptation ne laissait aucune trace. | silence si accepté | une ligne `dossier /Workspace/formation en lecture seule pour les apprenants` | approuvée | Option recommandée retenue d'office ; journal à un niveau (spec §2). Étape 4. |

Approval readiness: PASS (C1, C2, R1, S3, E2, O8 : réponse = consigne d'auto-décision de l'opérateur, option recommandée, périmètre exact ci-dessus).

## Lignes de réalité

- REALITY: premise-table pass 4 prémisses vérifiées (racine restreinte et ACL effective : mesure de l'opérateur, `docs/arch/2026-12-08-racine-workspace-spec.md:36` ; `set` ne remplace que les droits directs : `--help` CLI 1.28.0 ; la lane n'appelle pas `preparer` : `outils/lane.py:110` ; le job l07 exécute `/Workspace/formation/notebooks/l07_ingestion` : `outils/preparer.py:199-201`), unverified=0 `outils/preparer.py:164`
- REALITY: already-done pass aucun commit ne contient `_verifier_dossier_ferme` (`git log --all -S`) `outils/preparer.py:155`
- REALITY: surface-check pass `databricks permissions get|set directories` vérifiés par `--help` (CLI 1.28.0) ; id 0 de la racine mesuré par l'opérateur `outils/preparer.py:164`
- REALITY: binding-decisions pass une décision de branche (revue CEO de la garde l07, coupes gardées), sans conflit ; l'ADR-001 de la spec est une décision de l'opérateur `TODOS.md:23`
- REALITY: numbers pass codes 4 et 7 [measured: `outils/preparer.py:75`, `:210`] ; id 0 [measured: `docs/arch/2026-12-08-racine-workspace-spec.md:36`] ; CLI 1.28.0 [measured: `databricks --version`] `outils/preparer.py:75`
- REALITY: deferred-asks pass aucune issue liée ; les deux P1 et le point ACL de `TODOS.md` sont traités, la garde de la lane reste hors périmètre (R1) `TODOS.md:24`
- REALITY: pr-count pass pas de `.gstack/ship-policy.json` ; une seule PR `feat/outillage` → `main`, ce correctif inclus `docs/plans/2026-12-08-racine-workspace-plan.md:1`

PLAN_REALITY: phase=ceo rows=7/7 missing=none unverified=0 verdict=complete

## Section 1 : architecture

Portée actuelle : mode SCOPE REDUCTION ; C1 coupé, C2 gardé, R1, S3, E2, O8 approuvés ; rien de différé.

```
  preparer()
    └─ _notebooks(cfg)
         ├─ workspace mkdirs /Workspace/formation
         ├─ workspace get-status ──> id_
         ├─ permissions set directories id_ (ACL_DOSSIER : droits directs)
         ├─ _verifier_dossier_ferme(cfg, id_)  [NOUVEAU]
         │     └─ permissions get directories id_ -o json
         │          ├─ ok ─────────> journal « en lecture seule » ─> suite
         │          ├─ ouvert ─────> journal principal/niveau/origine/remède ─> Echec(4)
         │          └─ illisible ──> _inattendu ─> Echec(7)
         └─ _importer(...)  (notebooks, contrôles) ──> _apprenant ──> jobs create
```
Chemins des données : nominal (`users` et `admins` seuls, `users` en lecture → accepté) ; nul (`access_control_list` absente → 7) ; vide (liste vide → accepté : aucune entrée n'ouvre le dossier ; impossible après le `set`) ; erreur (CLI en échec → `Echec(code)` par `_ok` ; non JSON → 7). Aucun nouvel état. Couplage ajouté : aucun (après C1, plus d'appel à `_formateur`). Retour arrière : `git revert` d'un commit, aucune donnée.

Constat : C1 (exemption du formateur inatteignable, voir 0G). Approuvé et appliqué.

## Section 2 : erreurs et reprises

```
  CHEMIN                       | CE QUI PEUT ÉCHOUER                      | CLASSE
  -----------------------------|------------------------------------------|--------------
  _verifier_dossier_ferme      | CLI en échec (droit, réseau, délai)      | Echec(code CLI)
                               | sortie non JSON / pas un objet           | Echec(7) via _lire
                               | access_control_list absente              | Echec(7) via _champ
                               | all_permissions absente                  | Echec(7) via _champ (E2)
                               | aucune clé de principal                  | Echec(7) via _inattendu (E2)
                               | droit non-lecture hors admins            | Echec(4)

  CLASSE         | RATTRAPÉE | ACTION                              | LE FORMATEUR VOIT
  ---------------|-----------|-------------------------------------|-------------------------------
  Echec(code)    | O         | preparer() journalise, rend le code | « échec (code N) »
  Echec(7)       | O         | journal « réponse inattendue … »    | la clé absente, code 7
  Echec(4)       | O         | journal principal, niveau, remède   | quoi faire, code 4
  KeyError       | N ← GAP   | (plan d'origine)                    | trace Python ← fermé par E2
```
Constat : E2 (trou de rattrapage). Approuvé et appliqué.

## Section 3 : sécurité et menaces

| Menace | Probabilité | Impact | Atténuée ? |
|---|---|---|---|
| Racine rouverte par un admin, apprenant réécrit `l07_ingestion` ou `l06_tache` (élévation entre apprenants) | Faible | Élevé | Oui, à chaque `preparer` (objectif P0) |
| Groupe ou apprenant nommé avec `CAN_EDIT` sur le dossier | Faible | Élevé | Oui : tout principal hors `admins` doit être en `CAN_READ` (test paramétré) |
| Racine rouverte pendant une session | Faible | Élevé | Partiellement : hors objectif de la spec ; détecté au `preparer` suivant (R1 corrige le texte de la spec) |
| Remède collé tel quel efface d'autres droits directs de la racine | Moyenne | Moyen | Oui après S3 (mise en garde dans le guide) |
| Injection par le nom d'un principal dans le journal | Faible | Faible | Oui : `journal` passe par `sans_secret` ; pas de shell |

Pas de nouveau secret, pas de nouvelle dépendance. Constat : S3. Approuvé et appliqué.

## Section 4 : flux de données et cas limites

```
  permissions get ─> _lire(dict) ─> _champ(acl) ─> pour chaque entrée :
     principal (group_name|user_name|service_principal_name, sinon 7)
     admins ? ─oui─> suivante
     all_permissions (_champ, sinon 7) ─> niveau != CAN_READ ? ─oui─> journal + Echec(4)
  fin ─> journal « en lecture seule »
  ombres : non JSON → 7 ; liste vide → accepté ; plusieurs niveaux pour un principal → le premier non-lecture ;
           délai CLI → Echec(3) remonté tel quel
```
Pas d'ordre asynchrone : un seul appel, synchrone. Pas d'interaction utilisateur nouvelle (script). Constat : R1 (affirmation fausse de la spec sur la lane). Approuvé, correction de texte.

## Section 5 : qualité du code

La fonction suit le modèle de `_job_id` (lecture, raison, journal, `Echec(4)`). Moins de 5 branches. Nom clair. Après C1, aucune abstraction de trop. Aucun problème trouvé.

## Section 6 : tests

```
  NOUVEAU                                  | TYPE     | TEST
  -----------------------------------------|----------|-------------------------------------------
  refus sur CAN_MANAGE hérité (users)      | unitaire | test_dossier_ouvert_par_heritage_refuse
  refus autre groupe / SP / user nommé     | unitaire | test_dossier_ouvert_autres_principaux_refuse (×3)
  acceptation ACL réelle                   | unitaire | test_dossier_ferme_accepte
  réponse illisible (3 formes)             | unitaire | test_dossier_acl_illisible (×3, E2)
  aucun import ni job après refus          | unitaire | assertions dans les tests de refus
  passage réel sans faux refus             | réel     | Tâche 2 étape 1 (code 0)
  labs hors /Workspace/formation intacts   | réel     | Tâche 2 étapes 2-3 (lanes L07, L08, L09)
```
Contrôle des assertions : refus → code 4 exact et aucun `workspace import` ni `jobs create` (rejette une garde placée après les imports) ; `no_claim` = la forme réelle de l'ACL (faux workspace ; couvert par la tâche 2). Test du vendredi soir : la tâche 2 étape 1. Test du QA hostile : `users` en lecture directe mais `CAN_MANAGE` hérité, le cas réel d'avant. Pas de test dépendant du temps ni du hasard. Aucun trou de plus.

## Section 7 : performance

Un appel CLI de plus par `preparer` (moins d'une seconde, délai 180 s hérité de `_cmd`). Un appel de moins après C1 (`current-user me`). Aucun problème trouvé.

## Section 8 : observabilité

Refus : journal complet (principal, niveau, origine, remède). Acceptation : muette dans le plan d'origine. Constat : O8. Approuvé et appliqué. Runbook : le guide de préparation (ligne « Code 4 », prérequis, mise en garde S3).

## Section 9 : déploiement

Pas de migration ni de drapeau. Ordre : le réglage de la racine est déjà appliqué (2026-12-08) ; le code arrive après, donc pas de fenêtre de faux refus. Vérification après fusion : tâche 2. Retour arrière : revert. Constat : C2 (coupe proposée, gardée).

## Section 10 : trajectoire

Dette : aucune. Réversibilité : 5/5. La garde reste juste si le code partagé part un jour dans un volume UC (elle deviendrait seulement inutile). Lisible dans 12 mois grâce au message qui cite le remède. Aucun problème trouvé.

## Section 11 : design et UX

SKIPPED (no UI scope).

## Voix extérieure

`codex_reviews` = disabled : aucune revue extérieure, aucun remplaçant. Couverture extérieure : désactivée.

## Choix TODO restants

Aucun : rien n'est différé. R1 n'ajoute pas de TODO (élargissement non proposé en SCOPE REDUCTION).

## Hors périmètre

- Exemption du formateur (C1) : coupée, état impossible après `permissions set`. Pas de TODO.
- Garde dans `reinitialiser` ou la lane : non proposée (élargissement) ; l'exposition des contrôles est bornée par leur réimport juste avant chaque jeu.
- Hors objectifs de la spec 1.3 inchangés (restreindre la racine depuis l'outillage, volume UC, `/Workspace/Shared`, dossiers personnels).

## Ce qui existe déjà

`_json`, `_champ`, `_inattendu`, `Echec`, `journal`, `ACL_DOSSIER`, l'id du dossier lu dans `_notebooks`, `_remplacer` et le faux workspace : tous réutilisés.

## Écart au rêve

Après ce plan, le retour de la faille est détecté à chaque préparation. Reste, pour l'idéal : une source de code partagé que les apprenants ne peuvent pas modifier par construction (option écartée par l'opérateur, ADR-001).

## Registre erreurs et reprises

Voir la section 2 : 6 lignes, 0 trou critique après E2.

## Registre des modes de panne

```
  CHEMIN                   | PANNE                         | RATTRAPÉE | TEST ? | VU         | JOURNAL
  -------------------------|-------------------------------|-----------|--------|------------|--------
  _verifier_dossier_ferme  | racine rouverte (hérité)      | O (4)     | O      | remède     | O
  _verifier_dossier_ferme  | principal nommé en écriture   | O (4)     | O      | principal  | O
  _verifier_dossier_ferme  | réponse sans clé attendue     | O (7)     | O      | clé        | O
  _verifier_dossier_ferme  | CLI en échec / délai          | O (code)  | O (existant, `_ok`) | code | O
  lane                     | racine rouverte en session    | N         | N      | rien       | N  (hors objectif, borné par le réimport)
```
0 trou critique : la dernière ligne est un hors objectif explicite de la spec, borné par le réimport.

## Diagrammes obsolètes

`outils/preparer.py:158-159` : la docstring de `_notebooks` (« ne se retire pas d'ici ») devient fausse ; déjà prévu par la tâche 1. La spec §5.1 montre `G --> F[_formateur]` : à aligner (C1, étape 6).

## Tâches d'implémentation

Synthétisées des constats ; toutes déjà intégrées au plan (tâche 1). Liste JSONL pour `/autoplan` non écrite (écritures limitées au plan et aux revues par la demande) : non persistée.

- [ ] **T1 (P1, humain ~15 min / CC ~3 min)** — garde — retirer l'exemption du formateur
  - Source : section 1, C1
  - Fichiers : `outils/preparer.py`, `tests/test_preparer.py`, spec
  - Vérif : `python3 -m pytest -q tests/test_preparer.py -k dossier`
- [ ] **T2 (P1, humain ~20 min / CC ~3 min)** — garde — code 7 sur `all_permissions` ou principal absents
  - Source : section 2, E2
  - Fichiers : `outils/preparer.py`, `tests/test_preparer.py`
  - Vérif : `test_dossier_acl_illisible` (×3)
- [ ] **T3 (P2, humain ~10 min / CC ~2 min)** — journal — ligne d'acceptation
  - Source : section 8, O8
  - Fichiers : `outils/preparer.py`
  - Vérif : `test_dossier_ferme_accepte` lit la ligne dans `capsys`
- [ ] **T4 (P2, humain ~15 min / CC ~3 min)** — docs — mise en garde du remède, correction de la spec §11.1
  - Source : sections 3 et 4, S3 et R1
  - Fichiers : `docs/howto/preparer-une-session.md`, spec
  - Vérif : relecture

## Résumé

```
  +====================================================================+
  |            MEGA PLAN REVIEW — COMPLETION SUMMARY                   |
  +====================================================================+
  | Mode selected        | SCOPE REDUCTION                             |
  | System Audit         | P1 TODOS à fermer ; lane hors preparer      |
  | Step 0               | réduction ; C1 coupé, C2 gardé              |
  | Section 1  (Arch)    | 1 issue found (C1)                          |
  | Section 2  (Errors)  | 6 error paths mapped, 1 GAP (fermé, E2)     |
  | Section 3  (Security)| 1 issue found (S3), 0 High severity         |
  | Section 4  (Data/UX) | 4 edge cases mapped, 0 unhandled ; R1       |
  | Section 5  (Quality) | 0 issues found                              |
  | Section 6  (Tests)   | Diagram produced, 0 gaps                    |
  | Section 7  (Perf)    | 0 issues found                              |
  | Section 8  (Observ)  | 1 gap found (O8, fermé)                     |
  | Section 9  (Deploy)  | 1 risk flagged (C2, gardé)                  |
  | Section 10 (Future)  | Reversibility: 5/5, debt items: 0           |
  | Section 11 (Design)  | SKIPPED (no UI scope)                       |
  +--------------------------------------------------------------------+
  | NOT in scope         | written (2 items)                           |
  | What already exists  | written                                     |
  | Dream state delta    | written                                     |
  | Error/rescue registry| 6 rows, 0 CRITICAL GAPS                     |
  | Failure modes        | 5 total, 0 CRITICAL GAPS                    |
  | TODOS.md updates     | 0 items proposed                            |
  | Scope proposals      | 2 cuts proposed, 1 accepted                 |
  | CEO plan             | skipped by mode                             |
  | Outside voice        | codex disabled                              |
  | Lake Score           | N/A                                         |
  | Diagrams produced    | 4 (architecture, flux, erreurs, pannes)     |
  | Stale diagrams found | 2 (docstring _notebooks, spec §5.1)         |
  | Unresolved decisions | 0                                           |
  | Reality rows         | 7/7 rows, 0 unverified                      |
  +====================================================================+
```

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 2 | CLEAR | mode: SCOPE_REDUCTION, 0 critical gaps |
| Outside Review | codex (plan review) | Independent 2nd opinion | 0 | disabled | codex_reviews disabled, no completed external review |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | CLEAR (autre plan : garde-job-l07) | 1 issues, 0 critical gaps |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled, no completed external review.
- **VERDICT:** CEO CLEARED, eng review required (la revue Eng existante porte sur un autre plan).

NO UNRESOLVED DECISIONS
