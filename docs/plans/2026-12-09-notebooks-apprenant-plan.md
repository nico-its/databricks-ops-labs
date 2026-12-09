# Plan d'implémentation : un notebook par lab, déjà dans le workspace

> **Pour les agents :** sous-skill requise : superpowers:subagent-driven-development (recommandée) ou superpowers:executing-plans. Les étapes utilisent des cases (`- [ ]`).

**Objectif :** `preparer` dépose dans `/Users/<email>/formation/` un notebook SQL par lab (étapes + contrôle en dernière cellule, slug substitué) ; les étapes sont harmonisées ; une page apprenant existe.

**Architecture :** générateur pur `outils/cahier.py` (ADR-001), appelé par `_apprenant` dans `preparer.py` ; import sans `--overwrite` (ADR-002) ; contrôle recopié à l'octet, `lane.py` inchangée (ADR-003) ; pédagogie mixte écrite dans l'étape (ADR-004).

**Pile :** Python ≥ 3.11 stdlib, CLI `databricks` ≥ 1.28.0, pytest.

**Spec :** `docs/arch/2026-12-09-notebooks-apprenant-spec.md`

## Contraintes globales

- `outils/lane.py`, `labs/*/controles/`, `labs/*/corriges/`, `labs/*/negatifs/`, `labs/*/lab.toml` : **inchangés**.
- Aucune valeur ITS dans le dépôt ; `python3 outils/scan_depot.py` → 0.
- Journal mono-niveau `journal(OUTIL, …)` ; aucun code de retour ignoré sans ligne de journal.
- Seul jeton **substitué** : `<slug>`, écrit ``formation.`<slug>` `` dans le SQL. `<votre_schéma>` interdit. Les autres `<…>` (`<vous>`, `<nom>`, `<URL de votre workspace>`, `<à compléter>`) sont des consignes laissées telles quelles.
- Erreur de format = `ErreurFormat`, code **7** (`outils/config.py:6`), comme toute erreur de format du dépôt.
- Format notebook : en-tête `-- Databricks notebook source` ; séparateur entre cellules `\n\n-- COMMAND ----------\n\n` ; cellule Markdown = ligne `-- MAGIC %md` puis chaque ligne `-- MAGIC <ligne>` (ligne vide → `-- MAGIC`) ; cellule Python = `-- MAGIC %python` puis `-- MAGIC <ligne>`.
- Import : `workspace import /Users/<email>/formation/<nom du dossier du lab> --file <tmp> --language SQL --format SOURCE`, **jamais** `--overwrite`. Appel par `executer_cmd` direct (pas `_cmd`, dont `_ok` lèverait avant la lecture du message), sur le modèle de `_dossiers_git` (`outils/preparer.py:312-316`) : code ≠ 0 dont `r.message` contient `already exists` → gardé ; sinon `_ok(r)` → `Echec(code)`. Même modèle pour `workspace delete` avec `RESOURCE_DOES_NOT_EXIST`.
- Lignes de journal exactes : `notebook <Lxx-nom> de <slug> créé`, `notebook <Lxx-nom> de <slug> déjà présent (gardé)`, `dossier formation de <slug> : CAN_MANAGE posé`, `dossier formation de <slug> supprimé`, `dossier formation de <slug> absent`.
- Docs en français.

## Points de revue

1. Le contrôle L06 contient `<slug>` dans un commentaire : la substitution ne doit pas toucher la cellule de contrôle. Test `test_controle_identique` (paramétré 10 labs).
2. Un bloc ```` ```sql editeur ```` (L02) reste dans le Markdown. Test `test_bloc_sql_editeur_reste_markdown`.
3. Étape mal formée (bloc non fermé, `<votre_schéma>`) : `ErreurFormat` (code 7), aucun import de notebook (les 10 textes sont générés avant le premier import ; schéma, grants et job l07 du 1er apprenant sont déjà posés, idempotents). Conséquence acceptée : la lane, qui appelle `reinitialiser`, s'arrête alors en code 7 sur tous les labs. Tests `test_bloc_non_ferme`, `test_ancien_jeton_refuse`, `test_etape_illisible_aucun_import`.
4. 2e `preparer` : aucun `--overwrite`, journal « gardé », code 0. Test `test_cahier_deja_present_garde`.
5. Échec d'import autre que `already exists` : code propagé. Test `test_import_cahier_echec`.
6. `--reinitialiser` : `workspace delete /Users/<email>/formation --recursive` avant le réimport. Test `test_reinitialiser_recree_cahiers`.

---

### Task 1 : étapes harmonisées et page apprenant (docs seulement)

**Fichiers :**
- Modifier : les 10 `labs/*/etapes/*.md`.
- Créer : `docs/tutorial/demarrer-apprenant.md`.
- Modifier : `README.md` (section « Apprenant : commencez ici » en tête, lien vers la page).
- Créer : `tests/test_etapes.py` (lint ; `tests/test_labs.py` n'existe pas, `tests/test_lab.py` travaille sur `tests/fixtures/`). Le lint ne lit que `labs/*/etapes/*.md` : ni la lane ni les négatifs ne lisent les étapes (vérifié : aucune lecture d'`etapes` dans `outils/lane.py`).

- [ ] **Étape 1 : test qui échoue.** Dans `tests/test_etapes.py` : `test_etapes_sans_ancien_jeton` (aucune étape ne contient `<votre_schéma>` ni `regexp_replace`) et `test_etapes_slug_quote` (toute occurrence de `formation.<slug>` est écrite ``formation.`<slug>` ``).
- [ ] **Étape 2 : RED** `python3 -m pytest -q tests -k etapes`.
- [ ] **Étape 3 : réécrire les étapes.**
  - Paragraphe regex/`<votre_schéma>` (L01, L03, L04, L05, L11) et paragraphe « Notez-le : `<slug>` » (L06, L07, L08) remplacés par une phrase qui reste juste **après** substitution, avec un seul `<slug>` : « Votre identifiant est `<slug>` : dans votre notebook, il est déjà en place dans les requêtes. Sur GitHub, la page apprenant dit comment le trouver. » (une phrase « `<slug>` est déjà remplacé » deviendrait « `a_b` est déjà remplacé » dans le notebook).
  - « Dans **SQL Editor** » → « Dans le notebook » pour les blocs qui deviennent cellules ; L02 garde le SQL Editor et son bloc s'ouvre par ```` ```sql editeur ````.
  - Phrase « Contrôle : » → « Contrôle : exécutez la dernière cellule du notebook (sur GitHub : `controles/01.<ext>`). Résultat attendu : `OK`. » ; L06 et L07 ne citent plus `/Workspace/formation/controles`. L08 et L09 gardent leur contrôle terminal.
  - Pédagogie mixte (ADR-004) : L04 étape 3, la ligne `REVOKE` devient `-- À compléter : retirez le droit accordé à l'étape 2 (indice : l'inverse de GRANT … TO est REVOKE … FROM)` puis `<à compléter>;` ; L05 étape 2, le corps de `f_region` devient `RETURN <à compléter>;` avec l'indice en commentaire (« lignes `nord`, ou membre du groupe `admins` ») ; L07 étape 4 : `SELECT <à compléter> AS cause;` (hors guillemets, pour que Run all s'arrête là) avec l'indice en commentaire « la cause en une phrase, entre apostrophes ; doublez une apostrophe (`''`) dans votre phrase » (décision opérateur du 2026-12-09 : cause à compléter).
  - Délais : L02 « jusqu'à 15 min », L04 inchangé (déjà 15 min), L09 « jusqu'à 5 min » (valeurs de `attente_ok_s`).
  - Prérequis en tête : L07 (job créé par le formateur ; absent → prévenir le formateur), L08 (job `l06-<slug>` de L06), L09 (clone de L08).
  - Pièges : L05 « un compte admin voit tout : faites ce lab avec votre compte apprenant » ; L08 « sous Windows, utilisez WSL ou Git Bash avec `python3` ».
  - L11 étape 3 : « ouvrez le profil de la requête depuis la sortie de la cellule ou dans **Query History** ».
- [ ] **Étape 4 : page apprenant** `docs/tutorial/demarrer-apprenant.md` : URL et compte donnés par le formateur (aucune valeur), « votre notebook est dans Workspace > Home > formation », comment trouver son identifiant hors notebook (en tête de chaque notebook ; sinon `SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')` : la requête quitte les étapes, pas le parcours, L08/L09 se jouent au terminal), « une cellule « à compléter » s'arrête en erreur : complétez-la puis relancez-la (L05 : la cellule crée aussi `m_email`) », « votre dossier `formation` est supprimé en fin de session : copiez ce que vous voulez garder », ordre J1/J2/J3 (reprendre `README.md`), Run all et cellule « à compléter », ce que veut dire `OK`/`KO`, `corriges/` et `negatifs/` réservés au formateur, glossaire 12 entrées (metastore, catalog, schéma, slug, SQL warehouse, serverless, system tables, lineage, grant, row filter / column mask, liquid clustering, Asset Bundle, Git folder) avec lien `docs.databricks.com`. README : section en tête avec le lien.
- [ ] **Étape 5 : GREEN** suite complète, `scan_depot.py` → 0.
- [ ] **Étape 6 : commit** `docs(labs): étapes harmonisées et page apprenant` + `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

### Task 2 : générateur `outils/cahier.py`

**Fichiers :**
- Modifier : `outils/lab.py` (champ `etapes: tuple[Path, ...] = ()` en dernier dans `Lab`, rempli par `charger_lab` dans l'ordre de `lab.toml`).
- Créer : `outils/cahier.py`, `tests/test_cahier.py`.

**Interfaces :**
- Produit : `generer(lab: Lab, dossier: Path, slug: str) -> str` ; lève `ErreurFormat`.

- [ ] **Étape 1 : tests qui échouent** (`tests/test_cahier.py`, labs réels de `labs/`) :

```python
LABS = sorted(p.parent for p in (RACINE / "labs").glob("*/lab.toml"))

@pytest.mark.parametrize("d", LABS, ids=lambda d: d.name)
def test_controle_identique(d):
    lab = charger_lab(d); out = generer(lab, d, "a_b"); c = lab.controles[0]
    texte = c.chemin.read_text(encoding="utf-8")
    if c.sorte == "sql":
        assert out.endswith("-- COMMAND ----------\n\n" + texte)  # cellule à part entière, octet pour octet
    elif c.sorte == "notebook":
        cellule = out.rsplit("-- COMMAND ----------\n\n", 1)[1]
        lignes = cellule.splitlines()
        assert lignes[0] == "-- MAGIC %python"
        assert "\n".join(l.removeprefix("-- MAGIC ").removeprefix("-- MAGIC") for l in lignes[1:]) \
            == "\n".join(texte.splitlines()[1:])  # sans « # Databricks notebook source »
    else:
        assert f"bash labs/{d.name}/controles/01.sh" in out

@pytest.mark.parametrize("d", LABS, ids=lambda d: d.name)
def test_slug_substitue(d):
    lab = charger_lab(d); out = generer(lab, d, "a_b")
    corps = out.rsplit("-- COMMAND ----------", 1)[0]
    assert out.startswith("-- Databricks notebook source\n") and "<slug>" not in corps

def test_bloc_sql_devient_cellule(tmp_path): ...   # étape avec un bloc ```sql indenté de 3 espaces -> cellule non indentée, sans -- MAGIC
def test_bloc_sql_editeur_reste_markdown(tmp_path): ...  # ```sql editeur -> lignes en -- MAGIC
def test_bloc_non_ferme(tmp_path): ...             # ErreurFormat
def test_ancien_jeton_refuse(tmp_path): ...        # <votre_schéma> -> ErreurFormat
def test_a_completer_conserve(): ...               # L04 : "<à compléter>" présent dans une cellule SQL
```

Les tests `tmp_path` construisent un lab minimal (`lab.toml`, une étape, `controles/01.sql`, `corriges/01.sql`).

- [ ] **Étape 2 : RED.**
- [ ] **Étape 3 : implémenter** selon la spec §5.2 et les contraintes globales : découpe ligne à ligne ; ouverture de bloc = ligne dont `strip()` vaut exactement ```` ```sql ```` ; fermeture = ligne dont `strip()` vaut ```` ``` ```` ; contenu dédenté (`textwrap.dedent`) ; segments Markdown vides ignorés ; substitution `<slug>` sur toutes les cellules sauf le contrôle (le commentaire `l06-<slug>` de `labs/L06-job-multitaches/controles/01.py:2` reste) ; `<votre_schéma>` cherché dans les étapes seulement (`<votre schéma>`, avec espace, figure dans les messages KO des contrôles L01 et L11) ; un `ErreurFormat` cite le lab (`étape illisible (L01) : …`) ; boucle sur `lab.controles` dans l'ordre (un seul par lab aujourd'hui) ; cellule `%md` « Contrôle : exécutez la cellule suivante. Résultat attendu : `OK`. » avant un contrôle `sql`/`notebook`.
- [ ] **Étape 4 : GREEN**, suite complète.
- [ ] **Étape 5 : commit** `feat(outils): génère un notebook SQL par lab depuis ses étapes`.

### Task 3 : dépôt par `preparer`, suppression, docs formateur

**Fichiers :**
- Modifier : `outils/preparer.py` (`from cahier import generer` ; `_cahiers`, appel en fin de `_apprenant` ; `OBJETS_APPRENANT` + `("dossier", "formation")` avant `("schema", "")` ; branche `elif genre == "dossier"` placée **avant** le `else` de `supprimer_objets`, qui traite aujourd'hui tout genre inconnu comme un schéma, `outils/preparer.py:352`).
- Modifier : `tests/faux_workspace.py` (ensemble des chemins importés ; import sans `--overwrite` sur un chemin déjà importé → `Resultat(1, [], "Error: <chemin> already exists. Please pass overwrite=true to overwrite it.")` ; `workspace delete <d> --recursive` oublie les chemins sous `<d>` ; `workspace get-status` → `{"object_id": 5151}` **pour un chemin sous `/Users/` seulement**, 4242 sinon : `tests/test_preparer.py:43` et `:76` attendent 4242 pour `/Workspace/formation`).
- Modifier : `tests/test_preparer.py`, `tests/test_nettoyer.py` si l'ordre des suppressions y est vérifié.
- Modifier : `docs/howto/preparer-une-session.md` (notebooks déposés ; `--reinitialiser` pour rafraîchir ; `nettoyer` supprime `/Users/<email>/formation`, donc le travail des apprenants ; 2e `preparer` : une ligne `cli` « already exists » par notebook gardé, normale), `docs/reference/format-lab.md` (règles §8.4 de la spec), `docs/reference/constats-workspace.md` (CAN_READ : ni Run ni Clone ; réimport « already exists » ; SQL scripting OK en notebook serverless, constats du 2026-12-09), `TODOS.md` (les 2 dettes du §11.2).

**Interfaces :**
- Consomme : `generer` (Task 2), `charger_lab`, `_cmd`, `_ok`, `_json`, `_champ`, `_acl`, `executer_cmd`, `journal`.
- Produit : `_cahiers(cfg: Config, email: str) -> None`.

- [ ] **Étape 1 : tests qui échouent** (`tests/test_preparer.py`) :
  - `test_preparer_depose_cahiers` : pour `a.b@x.fr`, 10 appels `workspace import /Users/a.b@x.fr/formation/L` avec `--language SQL`, aucun avec `--overwrite` ; `permissions update directories 5151` contient `"user_name": "a.b@x.fr"` et `"CAN_MANAGE"` ; journal `notebook L01-visite de a_b créé`.
  - `test_cahier_deja_present_garde` : 2e `preparer` → 0, journal `déjà présent (gardé)`.
  - `test_import_cahier_echec` : `_remplacer` `workspace import /Users/x@x.fr/formation/L01` → `Resultat(4, [], "PERMISSION_DENIED")` → code 4.
  - `test_etape_illisible_aucun_import` : `monkeypatch.setattr(preparer, "generer", …)` qui lève `ErreurFormat` → code 7 et aucun `workspace import /Users/`.
  - `test_reinitialiser_recree_cahiers` : ordre `workspace delete /Users/x@x.fr/formation --recursive` puis `workspace import /Users/x@x.fr/formation/`.
  - `test_suppression_cahiers_absents` : delete → `Resultat(1, [], "RESOURCE_DOES_NOT_EXIST")` → journal `dossier formation de x absent`, code 0.
  - `test_suppression_cahiers_echec` : delete `/Users/x@x.fr/formation` → `Resultat(4, [], "PERMISSION_DENIED")` → `reinitialiser` rend 4 (aucun code ignoré).
  - `test_supprimer_un_seul_drop_schema` : `supprimer_objets` → exactement un `DROP SCHEMA` (garde contre la branche `else` qui avalerait `dossier`).
  - Dans `test_preparer_depose_cahiers` : `permissions update directories 5151` avant le premier `workspace import /Users/` (`_ordre`) ; et dans `test_reinitialiser_recree_cahiers` : après un `preparer`, `--reinitialiser` journalise `notebook L01-visite de x créé` (le faux oublie les chemins supprimés).
- [ ] **Étape 2 : RED.**
- [ ] **Étape 3 : implémenter.** `_cahiers` génère d'abord les 10 textes (labs lus comme `_notebooks` : `sorted(glob("*/lab.toml"))` ; une `ErreurFormat` sort avant tout import de notebook de cet apprenant), puis `workspace mkdirs`, `workspace get-status <dossier> -o json` → `object_id` → `permissions update directories <id> --json _acl(email, "CAN_MANAGE")` (droit posé **avant** les imports : un passage interrompu laisse quand même l'apprenant maître de son dossier), puis écrit chaque texte dans un `tempfile.TemporaryDirectory` et l'importe. Relance sur délai d'`executer_cmd` : un import fait au 1er essai rend `already exists` au 2e et sera journalisé « gardé » : sans effet sur l'état. `preparer` et `reinitialiser` attrapent déjà `ErreurFormat`.
- [ ] **Étape 4 : GREEN**, suite complète sans bruit ; `scan_depot.py` → 0.
- [ ] **Étape 5 : docs** listées ci-dessus.
- [ ] **Étape 6 : commit** `feat(preparer): dépose un notebook par lab dans le dossier de chaque apprenant`.

### Task 4 : vérification sur le workspace réel (contrôleur)

- [ ] `python3 outils/preparer.py --session verif --config config.local.toml` → 0 ; relancé → 0 avec « gardé ».
- [ ] WU : `--reinitialiser`, puis notebooks L01, L03, L11 du WU joués par `executer_notebook` sous le profil WU, puis contrôle par `executer_sql` → `OK` pour les 3.
- [ ] Après `lane.py labs/L06-job-multitaches` (VERT), notebook `L06-job-multitaches` du WU joué → sortie `OK`.
- [ ] `caffeinate -i python3 outils/lane.py --tous` → 10 VERT ; noter la durée totale contre la dernière lane `--tous` (chaque `reinitialiser` de la lane recrée désormais 10 notebooks du WU : ~12 appels CLI de plus par remise à neuf, ≈ 40 remises à neuf sur `--tous` [estimé]).
- [ ] Relecture du notebook L01 généré par un agent débutant (même consigne que le 2026-12-08) : ≤ 4 actions avant la 1re cellule.
