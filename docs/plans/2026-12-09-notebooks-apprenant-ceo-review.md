# Revue CEO : un notebook par lab, déjà dans le workspace

> Revue par `/plan-ceo-review` le 2026-12-09, branche `feat/notebooks-apprenant` (base `main`, ceda261).
> Plan : `docs/plans/2026-12-09-notebooks-apprenant-plan.md`. Spec : `docs/arch/2026-12-09-notebooks-apprenant-spec.md`.
> Mode : HOLD SCOPE, imposé par la demande (décisions de l'opérateur figées : option « quick wins puis notebook par lab », pédagogie mixte, pas de contrôles publiés sous `/Workspace/formation`, `lane.py` inchangée). Exécution déléguée : l'option recommandée est retenue d'office pour les seules corrections techniques ; toute question de périmètre, de pédagogie ou d'irréversible est listée sans être tranchée.
> Preuves : lecture statique du code et des labs à HEAD. Aucune commande `databricks` lancée (consigne) ; les constats réels du 2026-12-09 cités par la spec (code 1 « already exists », contrôle L01 en notebook serverless) ne sont pas re-sondés.

## Audit du système

- Branche `feat/notebooks-apprenant` = `main` (ceda261) + spec et plan non suivis ; aucun stash, aucun code changé.
- `TODOS.md` : aucune dette existante bloquée par ce plan ; la ligne « L11, consignes : dire où trouver Query History » est couverte en partie par la Tâche 1 (L11 étape 3).
- Revues précédentes (2026-12-08, racine du workspace) : la restriction `CAN_READ` de `/Workspace/formation` est la cause de la régression L06/L07 que ce plan corrige. Pas de retour en arrière : la garde `_verifier_dossier_ferme` reste.
- Pas de design doc `/office-hours` : la spec tient lieu de source. Pas de portée UI de l'outillage (les notebooks sont du contenu) : section 11 sautée.
- Recherche web : sans objet (format notebook SOURCE et ACL déjà constatés) ; connaissance interne seulement.

## Étape 0

**0A. Prémisse.** Le vrai problème : un débutant ne sait ni où commencer, ni où trouver le contrôle (`controles/01.sql` n'est nulle part dans le workspace), ni calculer son schéma ; et depuis le 2026-12-08 il ne peut plus lancer les contrôles L06/L07 (`CAN_READ`). Le plan attaque la douleur directement : notebook déposé, slug déjà substitué, contrôle dans la dernière cellule. Ne rien faire : L06/L07 restent injouables seuls, et chaque lab SQL commence par une regex.

**0B. Réutilisation.** `charger_lab` (`outils/lab.py:57`), `_cmd`/`_ok`/`_json`/`_champ`/`_acl`/`_principal` (`outils/preparer.py:59-203`), modèle « absent toléré » de `_dossiers_git` (`:307-317`), `supprimer_objets` + `OBJETS_APPRENANT` réutilisés par `nettoyer.py:9` et la lane (`outils/lane.py:16`), substitution façon `l07.json` (`:249`). Seul `outils/cahier.py` est neuf, et il est pur.

**0C. Rêve à 12 mois.**
```
  ACTUEL                          CE PLAN                              IDÉAL 12 MOIS
  étapes .md sur GitHub,     -->  1 notebook par lab dans le Home, -->  notebook rejoué par la lane comme
  regex + remplacement à la       slug substitué, contrôle en           corrigé (phase 2), rafraîchi sans
  main, L06/L07 injouables        dernière cellule, page apprenant      perte du travail de l'apprenant
```
Le plan avance vers l'idéal sans le fermer (ADR-003 et dette §11.2 le gardent ouvert).

**0D.** Aucune nouvelle décision d'approche : l'option « quick wins puis notebook par lab » et la pédagogie mixte sont des décisions de l'opérateur (ADR-004 « Accepted »).

**0E. Mode.** Mode : HOLD SCOPE ; approved decisions: décisions opérateur du 2026-12-09 (ci-dessus). Le plan ajoute une capacité (d'ordinaire SELECTIVE EXPANSION), mais la demande fige périmètre et pédagogie : HOLD garde le périmètre et cherche les trous d'erreurs, de cas limites et de tests, sans proposer d'ajout. Provenance : consigne explicite, aucune question posée. Fichiers prévus : ~20 (10 étapes, `cahier.py`, `lab.py`, `preparer.py`, 3-4 tests, 5 docs, README) [estimé] ; au-dessus du seuil de 15, mais 10 sont des réécritures éditoriales du même gabarit : pas de réduction proposée (la réduction toucherait la pédagogie décidée).

**0G. Contrôles HOLD.**
1. Complexité : un seul module neuf, aucune classe neuve. Rien à couper.
2. Minimum : la Tâche 1 (docs) est livrable seule ; la Tâche 3 dépend de la 2. Rien de différable sans casser l'objectif « contrôle lançable par l'apprenant ».
3. Invariants : `lane.py` et `controles/`, `corriges/`, `negatifs/` inchangés ; test d'égalité du contrôle ; `scan_depot.py` → 0.

### Registre des décisions

| ID et propriétaire | Contrat et preuve | Actuel | Proposé | Statut | Approbation exacte et périmètre |
|---|---|---|---|---|---|
| P1 (Section 1, pédagogie) | ADR-004 : « L07 : la cause » est un geste « à compléter ». Le plan garde `'<la cause, en une phrase>'`, littéral SQL valide ; le contrôle n'exige que `trim(cause) <> ''` (`labs/L07-incident/controles/01.py:46`). En notebook, Run all écrit ce texte et le contrôle peut rendre `OK` sans cause réelle. | littéral pré-rempli | à trancher par l'opérateur (voir questions) | non tranché | Pédagogie : hors délégation. Rien appliqué. |
| R1 (Section 4) | La phrase prévue « `<slug>` est déjà remplacé par votre identifiant » devient « `a_b` est déjà remplacé… » après substitution (`test_slug_substitue` exige 0 `<slug>` hors contrôle). | phrase fausse dans le notebook | « Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place… » | approuvée (correction rédactionnelle) | Option recommandée d'office ; même message, un seul `<slug>`. Plan Tâche 1 étape 3, spec §8.4. |
| R2 (Section 4) | Les étapes perdent la regex (`test_etapes_sans_ancien_jeton`) ; L08/L09 se jouent au terminal et L02 au SQL Editor. Sans notebook ouvert, l'apprenant n'a plus de moyen écrit de trouver son slug. | non couvert | la page apprenant donne l'identifiant (en tête de notebook, sinon la requête) | approuvée | Contenu de la page déjà prévue ; aucune pédagogie changée. Plan Tâche 1 étape 4. |
| O1 (Section 7) | Chaque `reinitialiser` appelle `_apprenant` → `_cahiers` ; la lane l'appelle au début, avant chaque négatif, avant le corrigé et en fin (`outils/lane.py:114`, `:154-177`). | coût non chiffré | risque P2 « durée de la lane » + mesure à la Tâche 4 | approuvée | Documentation et mesure seulement ; `lane.py` inchangée. Spec §11.1, plan Tâche 4. |
| S1 (Section 3) | `CAN_MANAGE` sur son dossier : l'apprenant peut éditer la cellule de contrôle et afficher `OK`. | non dit | risque P2 accepté : le `OK` du notebook aide, la lane prouve | approuvée | Texte de risque seulement. Spec §11.1. |
| D1 (Section 9) | `nettoyer` supprime `/Users/<email>/formation`, donc le travail des apprenants (ADR-002 ne cite que le dossier homonyme). | non dit au formateur ni à l'apprenant | une ligne dans le guide formateur et dans la page apprenant | approuvée | Docs déjà dans le plan. Plan Tâche 1 étape 4, Tâche 3 docs. |

Approval readiness: PASS pour R1, R2, O1, S1, D1 (consigne de l'opérateur : corrections techniques retenues d'office, option recommandée, périmètre exact ci-dessus). P1 reste ouvert, listé pour l'opérateur.

## Lignes de réalité

- REALITY: premise-table pass 6 prémisses vérifiées (contrôles SQL non publiés : `outils/preparer.py:190-194` ; `users` en `CAN_READ` : `:21` ; slug déjà substitué pour l07 : `:249` ; contrôle sans `${…}` : `outils/lab.py:85` ; la lane appelle `reinitialiser`, pas `preparer` : `outils/lane.py:114` ; L06 contient `<slug>` en commentaire : `labs/L06-job-multitaches/controles/01.py:2`), unverified=2 (code 1 « already exists » et SQL scripting en notebook serverless : constats de la spec, non re-sondés par consigne) `outils/preparer.py:190`
- REALITY: already-done pass aucun `cahier`, `_cahiers` ni `OBJETS_APPRENANT` « dossier » dans `main` (`git log -S`, grep) `outils/preparer.py:25`
- REALITY: surface-check finding `workspace import … --language --format SOURCE`, `workspace mkdirs`, `get-status`, `permissions get|set directories` déjà employés (`outils/preparer.py:149-186`) ; `permissions update directories` et `workspace import` sans `--overwrite` non vérifiés par `--help` (aucune commande `databricks` permise) : à vérifier à la Tâche 4 `outils/preparer.py:150`
- REALITY: binding-decisions pass décisions opérateur du 2026-12-09 (ADR-004 Accepted, option, ADR-005, lane inchangée) respectées ; aucune remise en cause proposée `docs/arch/2026-12-09-notebooks-apprenant-spec.md:182`
- REALITY: numbers pass 10 labs [measured: `labs/*/lab.toml`] ; ≈ 110 imports par `preparer` [estimated : 10 × ~11 identités] ; ≈ 40 remises à neuf par lane `--tous` [estimated : 3 + négatifs par lab, `outils/lane.py:154-177`] ; code 7 [measured: `outils/config.py:6`] `outils/config.py:6`
- REALITY: deferred-asks pass aucune issue liée ; « phase 2 » et rafraîchissement listés en dette §11.2 `docs/arch/2026-12-09-notebooks-apprenant-spec.md:525`
- REALITY: pr-count pass pas de `.gstack/ship-policy.json` ; une PR `feat/notebooks-apprenant` → `main` `docs/plans/2026-12-09-notebooks-apprenant-plan.md:1`

PLAN_REALITY: phase=ceo rows=7/7 missing=none unverified=2 verdict=complete

## Section 1 : architecture

```
  preparer() ──> _notebooks (inchangé, /Workspace/formation)
             └─> pour chaque identité : _apprenant(email)
                    ├─ schéma, grants, warehouse, job l07   (inchangé)
                    └─ _cahiers(cfg, email)                 [NOUVEAU]
                         ├─ generer(lab, d, slug) × 10      (pur ; ErreurFormat → code 7)
                         ├─ mkdirs /Users/e/formation ─> get-status ─> permissions update {e: CAN_MANAGE}
                         └─ import × 10 (sans --overwrite) ─ 0: créé │ 1 « already exists »: gardé │ autre: Echec
  reinitialiser(email) ─> supprimer_objets (+ dossier formation) ─> _apprenant  (lane, --reinitialiser)
  nettoyer ─> supprimer_objets                                             (fin de session)
```
Couplage nouveau : `preparer` → `cahier` → `lab`. Retour arrière : `git revert` ; les notebooks déposés restent jusqu'à `nettoyer`. Constat P1 (pédagogie L07) : non tranché.

## Section 2 : erreurs et reprises

```
  CHEMIN               | ÉCHEC                                | CLASSE / CODE          | LE FORMATEUR VOIT
  ---------------------|--------------------------------------|------------------------|---------------------------
  generer              | bloc non fermé, <votre_schéma>       | ErreurFormat, 7        | « étape illisible (Lxx) : … »
  charger_lab          | lab.toml illisible                   | ErreurFormat, 7        | « lab illisible (…) »
  import               | already exists                       | gardé, 0               | « déjà présent (gardé) »
  import               | droits, délai, autre                 | Echec(code)            | « échec (code N) »
  get-status           | non JSON / object_id absent          | Echec(7) via _champ    | « réponse inattendue … »
  delete dossier       | RESOURCE_DOES_NOT_EXIST              | absent, 0              | « dossier formation de x absent »
  delete dossier       | autre                                | Echec(code)            | « échec (code N) »
```
Le plan disait « code 2 » : `ErreurFormat` vaut 7 (`outils/config.py:6`). Corrigé (voir la revue ingénierie, E1).

## Section 3 : sécurité et menaces

| Menace | Probabilité | Impact | Atténuée ? |
|---|---|---|---|
| Slug réel ou e-mail versionné | Faible | Élevé | Oui : substitution à l'import, fichier temporaire hors dépôt, `scan_depot.py` |
| Droits élargis sur `/Workspace/formation` | Faible | Élevé | Oui : garde inchangée, aucun droit nouveau sur ce dossier |
| Apprenant qui édite son contrôle (`OK` affiché sans travail) | Moyenne | Faible | Accepté (S1) : la lane reste la preuve |
| `nettoyer` qui supprime un dossier `formation` de l'apprenant | Faible | Moyen | Documenté (ADR-002, D1) |

## Section 4 : flux de données et cas limites

Ombres : slug commençant par un chiffre (UUID du WU) → toujours ``formation.`<slug>` `` (lint) ; `<slug>` dans le commentaire du contrôle L06 → cellule de contrôle exclue de la substitution ; `<votre schéma>` (espace) dans les KO de L01/L11 → recherche de l'ancien jeton limitée aux étapes ; phrase d'en-tête qui deviendrait fausse après substitution (R1) ; slug introuvable hors notebook (R2). Constats R1, R2 appliqués.

## Section 5 : qualité du code

Générateur pur et testable ; `_cahiers` suit `_job_l07` (lecture, action, journal). Point d'attention : la branche `else` de `supprimer_objets` traite tout genre inconnu comme un schéma (`outils/preparer.py:352`) ; la branche `dossier` doit la précéder (revue ingénierie, E5).

## Section 6 : tests

Le plan couvre générateur (10 labs réels), dépôt, garde, échec, suppression. Trous comblés en revue ingénierie : séparateur de cellule dans le test SQL, faux workspace (ids, suppression), double `DROP SCHEMA`, échec de suppression. Voir `docs/plans/2026-12-09-notebooks-apprenant-test-plan.md`.

## Section 7 : performance

`preparer` : ≈ 110 imports séquentiels, accepté par la spec. Lane : coût caché, chaque remise à neuf recrée 10 notebooks du WU (O1) : mesuré à la Tâche 4, risque P2 ajouté.

## Section 8 : observabilité

Une ligne par notebook (créé ou gardé), une pour le droit, une pour la suppression ou l'absence. Bruit attendu : au 2e `preparer`, la CLI journalise aussi chaque « already exists » (`outils/cli.py:38-41`) ; documenté dans le guide formateur.

## Section 9 : déploiement et retour arrière

Aucune migration. Effet persistant : dossiers `/Users/<email>/formation` créés par l'admin. Retrait : `nettoyer` (D1 : détruit aussi le travail des apprenants, à dire).

## Section 10 : vision à long terme

Le notebook généré devient l'objet que la phase 2 rejouera. ADR-001 (une seule source) évite la dérive étape/notebook. Dette tracée en §11.2.

## Section 11 : design

Sautée : aucune interface de l'outillage modifiée.

## Non retenu (NOT in scope)

- Rafraîchissement automatique des notebooks (ADR-002, dette §11.2).
- Lane qui joue le notebook (ADR-003, dette §11.2).
- Publication des contrôles SQL sous `/Workspace/formation` (ADR-005).

## Ce qui existe déjà

`_dossiers_git` (absent toléré), `_acl`/`_principal`, `charger_lab`, faux workspace et `_remplacer`, `_ordre` des tests.

## Questions ouvertes pour l'opérateur

1. **L07, cause pré-remplie (pédagogie)** : `'<la cause, en une phrase>'` passe le contrôle (`trim(cause) <> ''`) et Run all l'écrit seul. Garder tel quel, ou écrire `<à compléter>` hors guillemets (la cellule s'arrête comme L04/L05) ? Le contrôle ne change pas dans les deux cas.

## GSTACK REVIEW REPORT

| Revue | Exécutions | Statut | Constats |
|---|---|---|---|
| CEO (`/plan-ceo-review`) | 1 | DONE_WITH_CONCERNS | 6 (5 appliqués, 1 ouvert) |

- Mode : HOLD SCOPE. Ajouts : 0. Coupes : 0.
- Appliqués au plan et à la spec : R1, R2, O1, S1, D1.
- VERDICT : plan prêt pour la revue ingénierie ; une question de pédagogie reste à l'opérateur.

**UNRESOLVED DECISIONS:**
- P1 : cause L07 pré-remplie ou « à compléter » (pédagogie, opérateur).
