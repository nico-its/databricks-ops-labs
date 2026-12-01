# Labs Databricks AWS — plan d'implémentation

> **Pour les agents d'exécution :** sous-skill requise : superpowers:subagent-driven-development (routage core team). Chaque sous-agent suit /test-driven-development (rouge, vert, refactor), ponytail, et le guide de style Python de /google-styleguides-skills. Les étapes utilisent des cases (`- [ ]`).

**Objectif :** livrer un dépôt public de 10 labs Databricks AWS (L01 à L09 et L11 ; L10, L12 et la démonstration L13 reportés en v2, revue CEO du 2026-12-01), chacun prouvé par une lane sous identité workspace user, avec la préparation et le nettoyage d'une session.

**Architecture :** sources de lab versionnées (`lab.toml`, `etapes/`, `controles/`, `corriges/`, `negatifs/`) sur le modèle de `peounimate/coreteam-ia/klastro-labs`. Un outillage en Python stdlib pilote la CLI `databricks` par `subprocess` : préparation, nettoyage, lane. Un scan par motifs et un filtre de sortie empêchent toute valeur propre à ITS d'atteindre le dépôt public.

**Stack :** Python ≥ 3.11 (stdlib seule, `tomllib`), CLI `databricks` (version minimale relevée à la tâche 0), pytest, GitHub Actions.

**Spec :** `its/databricks/docs/arch/2026-12-01-labs-aws-spec.md` (dépôt privé `ia`), copiée dans `docs/arch/` du nouveau dépôt à la tâche 1.

## Contraintes globales

- Dépôt : GitHub `nico-its/databricks-ops-labs`, créé **privé**. Il ne passe public qu'en phase ship, après `/cso` et un scan de tout l'historique (risque R1).
- Clone local : `~/Documents/databricks-ops-labs`.
- Serverless uniquement : notebooks, jobs et SQL warehouse serverless. Aucun cluster, aucune cluster policy, aucun choix de runtime.
- Les apprenants sont **workspace users**. La lane tourne sous un profil WU de test, distinct du profil formateur, et refuse de tourner si ce profil est admin.
- Aucune valeur ITS dans le dépôt : hôte, `account_id`, id du warehouse, e-mails et noms vivent dans `config.local.toml`, ignoré par Git. Le dépôt ne contient que `config.exemple.toml`.
- `rapports/` est ignoré par Git. La lane imprime un résumé filtré, à coller dans la PR (ADR-003 : rapport joint à la main).
- Python stdlib seul dans `outils/`. pytest est la seule dépendance de développement.
- Catalogue de formation : `formation`. Schéma d'un utilisateur : `formation.<slug>`, avec `slug(email) = re.sub(r"[^a-z0-9]", "_", email.split("@")[0].lower())`. L'expression SQL équivalente est `regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')`.
- Schéma partagé en lecture : `formation.commun`.
- Aucun apprenant ni WU de test n'a `SELECT` sur `system.*` (revue CEO, SEC-1). Les contrôles lisent les vues `formation.commun.mon_audit` (`system.access.audit` filtrée sur `user_identity.email = current_user()`) et `formation.commun.mes_requetes` (`system.query.history` filtrée sur `executed_by = current_user()`), créées et possédées par le formateur.
- Un slug en double dans la liste des apprenants est refusé avant toute écriture (revue CEO, DATA-1).
- Contrôles : la première ligne du résultat vaut exactement `OK` ou commence par `KO : `. Un contrôle ne plante jamais sur un état incomplet : il teste l'existence par `information_schema` (SQL) ou par le SDK avant de lire (revue ingénierie, ENG-1). Dans la lane, un contrôle qui rend un code CLI 1 ou 5 (erreur SQL, run notebook `FAILED`, `INTERNAL_ERROR` ou `TIMEDOUT`) est « contrôle en erreur », lane en code 1. Les codes 3 et 4 sont propagés.
- Codes de sortie : 0 succès, 1 contrôle faux, 3 délai, 4 droits, 5 dépendance, 6 secret, 7 format.
- Délai d'un appel CLI : 180 s, une seule relance en cas de délai dépassé.
- Journal à un seul niveau, sur stderr : `[<outil>] HH:MM:SSZ message`, avec `<outil>` ∈ {`lane`, `prep`, `net`, `scan`}. Chaque message passe par `sans_secret()`.
- Warehouse fourni par le formateur, auto-stop ≤ 10 min. Les apprenants n'ont que `CAN USE`.
- Consignes en français. Les termes de l'interface Databricks restent en anglais.
- Commits : messages conventionnels, avec la ligne `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Points de revue

1. **Workspace froid** : la première requête de la lane démarre le warehouse (jusqu'à environ 1 min). Elle doit passer grâce à la relance unique, jamais conclure à un KO de contrôle. Test : `test_executer_sql_relance_une_fois_sur_delai` (tâche 2).
2. **Adresse avec point ou tiret** : `jean-luc.dupont@…` doit donner le même slug en Python et en SQL. Test : `test_slug_python_egal_sql` (tâche 2), avec la liste de cas partagée.
3. **Lane interrompue** : un `Ctrl-C` au milieu d'un lab doit quand même supprimer le schéma bac et le job créé. Test : `test_lane_nettoie_sur_interruption` (tâche 5).
4. **Préparation rejouée sur une session existante** : rien n'est recréé ni écrasé, en particulier un job L07 que l'apprenant a déjà réparé. Test : `test_preparer_rejoue_sans_ecraser_job` (tâche 4).
5. **Secret dans une erreur de la CLI** : une erreur qui contient l'hôte ou un jeton ne doit apparaître ni dans le journal ni dans le résumé. Test : `test_erreur_cli_filtree` (tâche 2).

---

## Structure des fichiers

```text
databricks-ops-labs/
  README.md                         présentation, liens Diataxis, commandes de base
  config.exemple.toml               valeurs fictives
  .gitignore                        config.local.toml, rapports/, __pycache__/, .databricks/
  .githooks/pre-push                lance outils/scan_depot.py
  .github/workflows/ci.yml          pytest + scan, sans secret
  docs/arch/  docs/plans/  docs/adrs/  docs/{tutorial,howto,reference,explanation}/
  outils/
    journal.py                      journal(outil, message)
    sans_secret.py                  sans_secret(x) — portage de klastro-labs
    scan_depot.py                   scanner(chemins) -> list[Trouvaille] ; main()
    config.py                       Config, charger_config(chemin)
    identite.py                     slug(email)
    cli.py                          Resultat, executer_cmd, executer_sql, executer_notebook
    lab.py                          Lab, Controle, Negatif, charger_lab(chemin), rendre(texte, variables)
    lane.py                         main() ; prouver_lab(lab, cfg) -> Verdict
    preparer.py                     main() ; preparer(cfg, session)
    nettoyer.py                     main() ; nettoyer(cfg, session, orphelins)
  preparation/
    01-catalogue.sql  02-schemas.sql  03-grants.sql  04-donnees-l11.sql  05-vues.sql
    jobs/l07.json
  labs/L01-visite/ … labs/L09-bundle/, labs/L11-performance/   (lab.toml, etapes/, controles/, corriges/, negatifs/)
  tests/
    faux_databricks.py              exécutable factice, réponses scriptées par fichier JSON
    test_*.py
```

---

### Task 0: constats sur le workspace (spike, sans code livré)

**Fichiers :**
- Créer : `docs/reference/constats-workspace.md`, sans aucune valeur ITS : noms de commandes, versions, oui ou non, latences.

Cette tâche conditionne les tâches 2, 4 et 6 à 10. Elle est faite par l'opérateur, ou par l'agent avec le profil formateur.

- [ ] **Étape 1 :** `brew tap databricks/tap && brew trust --formula databricks/tap/databricks && brew install databricks` (absent de Homebrew core ; tap tiers à autoriser ; v1.28.0 installée le 2026-12-01, sous-commandes `bundle` (« Declarative Automation Bundles »), `api post`, `jobs submit`, `repos create` présentes), puis `databricks --version`. Noter la version : c'est la version minimale épinglée dans `cli.py`.
- [ ] **Étape 2 :** `databricks auth login --host <hôte> --profile formation-admin`, puis `databricks current-user me -p formation-admin`. Attendu : JSON avec `userName`.
- [ ] **Étape 3 :** obtenir de l'admin du compte un SP ou un utilisateur de test **WU**, avec un profil OAuth M2M `formation-wu`. Vérifier que `databricks current-user me -p formation-wu` ne montre pas le groupe `admins`.
- [ ] **Étape 4 :** `databricks api post /api/2.0/sql/statements -p formation-admin --json '{"warehouse_id":"…","statement":"SELECT 1","wait_timeout":"30s"}'`. Noter la forme exacte de `status.state`, de `result.data_array` et de `status.error.error_code`.
- [ ] **Étape 5 :** sous le profil formateur, `SHOW SCHEMAS IN system` puis `SELECT max(event_time) FROM system.access.audit`. Noter les schémas présents (`access`, `query`) et la latence de l'audit. Schéma absent : prévenir l'opérateur, risque R3 ; les labs L02 et L04 attendent. Vérifier aussi qu'une vue créée par le formateur sur `system.access.audit` est lisible par le WU sans grant direct sur `system` (droits du propriétaire de la vue).
- [ ] **Étape 6 :** `databricks bundle --help`. Noter le nom de la commande, qui peut avoir été renommée (R6).
- [ ] **Étape 7 :** vérifier qu'un notebook serverless importe `databricks.sdk`, et que `dbutils.notebook.exit("OK")` revient dans `jobs get-run-output`.
- [ ] **Étape 8 :** relever si l'Assistant et les notifications e-mail des jobs sont actifs (R7).
- [ ] **Étape 9 :** écrire les constats dans `docs/reference/constats-workspace.md`. Le commit se fait à la tâche 1.

**Critère de passage :** étapes 2 à 5 OK. Sinon, arrêt et retour à l'opérateur.

---

### Task 1: dépôt privé et garde-fous de confidentialité

**Fichiers :**
- Créer : `TODOS.md` (v2 : L10, L12, démo L13, avec le contexte de la revue CEO du 2026-12-01), `.gitignore`, `config.exemple.toml`, `.githooks/pre-push`, `.github/workflows/ci.yml`, `README.md` (squelette), `outils/journal.py`, `outils/sans_secret.py`, `outils/scan_depot.py`
- Copier : la spec vers `docs/arch/2026-12-01-labs-aws-spec.md`, ce plan vers `docs/plans/`
- Tester : `tests/test_sans_secret.py`, `tests/test_scan_depot.py`, `tests/test_journal.py`

**Interfaces :**
- Produit : `journal(outil: str, message: str) -> None` ; `sans_secret(x: object) -> object`, qui garde la structure et masque en `***` ; `Trouvaille(chemin: str, ligne: int, motif: str)` ; `scanner(chemins: list[Path]) -> list[Trouvaille]` ; `scan_depot.main(argv) -> int` (0 propre, 6 trouvaille ; `--stdin` scanne le flux d'entrée, utilisé au ship sur `git log -p`). Test : `main(["--stdin"])` avec une adresse du domaine e-mail ITS en entrée donne 6.

- [ ] **Étape 1 :** `gh repo create nico-its/databricks-ops-labs --private --clone` dans `~/Documents`. Activer le hook : `git config core.hooksPath .githooks`.
- [ ] **Étape 2 : tests en échec.** `test_sans_secret.py` porte les cas de `klastro-labs/tests/test_klastro_mcp.py` qui visent `sans_mot_de_passe`, plus :
  - `sans_secret("https://dbc-1a2b3c4d-5e6f.cloud.databricks.com/x")` ne contient plus `dbc-1a2b3c4d-5e6f` ;
  - un jeton `dapi` suivi de 32 caractères hexadécimaux (assemblé par concaténation) est masqué.
  - `sans_secret("formation.0f1e2d3c_4b5a_6978_8796_a5b4c3d2e1f0")` et la forme avec tirets ne contiennent plus l'UUID (schéma du SP de test, constat de la tâche 0).

  `test_scan_depot.py` :
  - `scanner([f])` sur un fichier contenant `account_id=` suivi d'un UUID fictif (assemblé par concaténation dans le test) donne une trouvaille, à la ligne 1 ;
  - même résultat pour une adresse `<local>@` du domaine e-mail ITS (assemblée par concaténation) et pour `dbc-1a2b3c4d-5e6f.cloud.databricks.com` ;
  - `config.exemple.toml` donne zéro trouvaille ;
  - `main([...])` vaut 6 s'il y a une trouvaille.

  `test_journal.py` : le format correspond à `^\[lane\] \d\d:\d\d:\d\dZ ` et un jeton est masqué.
- [ ] **Étape 3 :** `python3 -m pytest tests -q`. Attendu : échecs par import manquant.
- [ ] **Étape 4 :** porter `sans_mot_de_passe` de `klastro-labs/outils/klastro_mcp.py:107` vers `outils/sans_secret.py`, sous le nom `sans_secret`, et ajouter les motifs `dapi[0-9a-f]{32}`, `dose[0-9a-f]+` et `[a-z0-9-]+\.cloud\.databricks\.com`. Écrire `scan_depot.py` : motifs de `sans_secret`, plus `@itsgroup\.com` et un UUID précédé de `account`. Il parcourt `git ls-files` et ignore `config.exemple.toml` pour les valeurs fictives déclarées. Écrire `journal.py`.
- [ ] **Étape 5 :** `python3 -m pytest tests -q`. Attendu : tout passe.
- [ ] **Étape 6 :** `.githooks/pre-push` lance `python3 outils/scan_depot.py` et bloque si le code n'est pas 0. `ci.yml` exécute, sur `push` et `pull_request` : `actions/checkout`, puis `setup-python` 3.11, puis `pip install pytest`, `python3 -m pytest -q` et `python3 outils/scan_depot.py`. Aucun secret de dépôt.
- [ ] **Étape 7 :** commit, push, puis vérifier le statut de la CI : `gh run watch`, attendu vert. Vérifier `gh repo view --json visibility` : attendu `PRIVATE`.

---

### Task 2: configuration, identité et appel de la CLI

**Fichiers :**
- Créer : `outils/config.py`, `outils/identite.py`, `outils/cli.py`, `tests/faux_databricks.py`
- Tester : `tests/test_config.py`, `tests/test_identite.py`, `tests/test_cli.py`

**Interfaces :**
- Consomme : `journal`, `sans_secret` (tâche 1).
- Produit :
  - `Config(profil_formateur: str, profil_wu: str, email_wu: str, warehouse_id: str, apprenants: list[str], depot_public: str)` et `charger_config(chemin: Path) -> Config`, qui lève `ErreurFormat` (code 7) si une clé manque.
  - `slug(email: str) -> str`, et la constante `SLUG_SQL: str` (l'expression SQL des contraintes globales).
  - `Resultat(code: int, lignes: list[list[str]], message: str)`.
  - `executer_cmd(profil: str, args: list[str], delai: int = 180) -> Resultat`.
  - `executer_sql(profil: str, warehouse_id: str, sql: str, delai: int = 180) -> Resultat`.
  - `executer_notebook(profil: str, chemin_workspace: str, parametres: dict[str, str], delai: int = 600) -> Resultat`, avec `lignes == [[sortie_du_notebook]]`. Un run `FAILED`, `INTERNAL_ERROR` ou `TIMEDOUT` donne le code 1, avec l'état du run dans `message`.
  - Constante `CLI_MIN = (1, 28, 0)` (tâche 0).

- [ ] **Étape 1 : tests en échec.**
  - `test_slug_python_egal_sql` : pour `["jean-luc.dupont@x.fr", "A.B@x.fr", "abc@x.fr", "0f1e…uuid"]`, `slug` donne `["jean_luc_dupont", "a_b", "abc", …]`. La même liste sert à la tâche 4 (étape en réel) pour comparer avec `SLUG_SQL` exécuté sur le workspace.
  - `test_config_cle_manquante` : `ErreurFormat`.
  - `faux_databricks.py` est placé dans le `PATH` sous le nom `databricks`. Il lit `FAUX_DATABRICKS_SCENARIO`, un JSON avec la liste des réponses `{args_contient, stdout, code, dort}`.
  - `test_executer_sql_ok` : `status.state == "SUCCEEDED"` donne `Resultat(0, [["OK"]], "")`.
  - `test_executer_sql_droits` : `status.error.error_code == "BAD_REQUEST"` avec `message` commençant par `[INSUFFICIENT_PERMISSIONS]` donne le code 4 ; `error_code == "PERMISSION_DENIED"` (REST) aussi (constat de la tâche 0).
  - `test_executer_sql_dependance` : `BAD_REQUEST` avec `message` commençant par `[TABLE_OR_VIEW_NOT_FOUND]` ou `[SCHEMA_NOT_FOUND]` donne le code 5 (la classe se lit entre crochets au début de `message`, jamais dans `error_code`).
  - `test_executer_sql_relance_une_fois_sur_delai` : premier appel au-delà du délai, second OK, donne le code 0. Deux délais donnent le code 3.
  - `test_erreur_cli_filtree` : un message d'erreur contenant `dbc-…cloud.databricks.com` n'apparaît ni dans `Resultat.message` ni sur stderr.
  - `test_version_cli_trop_vieille` : le code 5 et un message qui cite `CLI_MIN`.
  - `test_notebook_failed` : un run `FAILED` donne le code 1, et l'état `FAILED` est dans `message`.
- [ ] **Étape 2 :** `python3 -m pytest tests/test_identite.py tests/test_config.py tests/test_cli.py -q`. Attendu : FAIL.
- [ ] **Étape 3 :** implémenter.
  - `executer_sql` passe par `databricks api post /api/2.0/sql/statements -p <profil> --json …` avec `wait_timeout` à `"50s"`, puis interroge `GET /api/2.0/sql/statements/<id>` jusqu'au délai.
  - `executer_notebook` passe par `databricks jobs submit --no-wait --json` (tâche notebook sans cluster : serverless par défaut, constaté), interroge `jobs get-run` toutes les 10 s jusqu'à un état terminal (`get-run --timeout` n'attend pas), puis lit `jobs get-run-output <tasks[0].run_id>` (run_id de la **tâche**) et `notebook_output.result`.
  - La version est vérifiée une fois par processus.
- [ ] **Étape 4 :** relancer les tests. Attendu : PASS.
- [ ] **Étape 5 :** commit `feat(outils): config, slug et appels CLI databricks`.

---

### Task 3: format d'un lab

**Fichiers :**
- Créer : `outils/lab.py`, `docs/reference/format-lab.md`, `tests/fixtures/lab-mini/` (avec `lab.toml`, `etapes/01-a.md`, `controles/01.sql`, `corriges/01.sql`, `negatifs/01-faux.sql`)
- Tester : `tests/test_lab.py`

**Interfaces :**
- Produit :
  - `Controle(numero: int, chemin: Path, sorte: Literal["sql", "notebook", "sh"])` ;
  - `Negatif(script: Path, echecs: list[int])` ;
  - `Lab(id: str, titre: str, jour: Literal["J1", "J2", "J3", "plus-loin"], duree_min: int, droits: list[str], controles: list[Controle], corriges: dict[int, Path], negatifs: list[Negatif])` ;
  - `charger_lab(dossier: Path) -> Lab`, qui lève `ErreurFormat` ;
  - `rendre(texte: str, variables: dict[str, str]) -> str`, qui remplace `${nom}` et lève `ErreurFormat` sur une variable inconnue.
- Variables disponibles : `schema` (`formation.<slug>`), `slug`, `depot_public`.

Format de `lab.toml` :

```toml
id = "L04"
titre = "Grants et trace d'audit"
jour = "J1"
duree_min = 45
droits = ["USE CATALOG formation", "ALL PRIVILEGES ON SCHEMA ${schema}", "SELECT ON VIEW formation.commun.mon_audit"]

[[controles]]
numero = 1
fichier = "controles/01.sql"

[[negatifs]]
script = "negatifs/01-grant-non-revoque.sql"
echecs = [1]
```

- [ ] **Étape 1 : tests en échec.** `charger_lab(lab-mini)` donne `Lab.id == "MINI"`. Les cas suivants lèvent `ErreurFormat` : un corrigé absent pour un contrôle, un négatif dont `echecs` vise un numéro inexistant, `jour` hors liste, un fichier d'étape manquant. `rendre("${schema}.t", {"schema": "formation.abc"}) == "formation.abc.t"`, et `rendre("${x}", {})` lève `ErreurFormat`.
- [ ] **Étape 2 :** lancer les tests. Attendu : FAIL.
- [ ] **Étape 3 :** implémenter avec `tomllib`. La sorte de contrôle se déduit de l'extension : `.sql`, `.py` (notebook), `.sh`.
- [ ] **Étape 4 :** lancer les tests. Attendu : PASS. Écrire `docs/reference/format-lab.md`, une table par section du toml, sur le modèle de celui de `klastro-labs`.
- [ ] **Étape 5 :** commit `feat(outils): chargement et validation des labs`.

---

### Task 4: préparation, réinitialisation et nettoyage d'une session

**Fichiers :**
- Créer : `outils/preparer.py`, `outils/nettoyer.py`, `preparation/01-catalogue.sql`, `02-schemas.sql`, `03-grants.sql`, `04-donnees-l11.sql`, `05-vues.sql`, `preparation/jobs/l07.json`
- Tester : `tests/test_preparer.py`, `tests/test_nettoyer.py`

**Interfaces :**
- Produit : `preparer(cfg: Config, session: str) -> int` ; `reinitialiser(cfg: Config, email: str) -> int` (dans `preparer.py`) ; `nettoyer(cfg: Config, session: str, orphelins: bool) -> int` (dans `nettoyer.py`, qui importe `reinitialiser` et la liste `OBJETS_APPRENANT` de `preparer.py` : une seule liste des objets d'un apprenant).
- `reinitialiser` remet un apprenant à neuf : `DROP SCHEMA formation.<slug> CASCADE` puis recréation avec ses grants, suppression des jobs `l06-`, `l07-` et `l09-<slug>` et du Git folder `/Users/<email>/` pointant vers `depot_public`, puis recréation du job `l07-<slug>` cassé (revue ingénierie, ENG-2).
- Objets créés sous le profil formateur, pour chaque apprenant et pour le WU de test :
  - catalogue `formation` et schéma `formation.commun` (`SELECT` pour tous) ;
  - schéma `formation.<slug>` avec `ALL PRIVILEGES` pour son propriétaire ;
  - `USE CATALOG formation` ;
  - vues `formation.commun.mon_audit` et `formation.commun.mes_requetes` (`05-vues.sql`), possédées par le formateur, avec `SELECT` pour les apprenants. **Aucun** grant sur `system.*` ;
  - `CAN USE` sur le warehouse de la configuration ;
  - job `l07-<slug>` (cassé : paramètre `table_source = formation.commun.evenement`, sans `s`), avec `CAN MANAGE RUN` ;
  - dossier `/Workspace/Shared/formation/` (notebooks fournis et contrôles `.py`) en lecture pour tous ;
  - table `formation.commun.evenements` (environ 1 Go, générée par `04-donnees-l11.sql` à partir de `range()`, avec un `client_id` volontairement déséquilibré).
- Rejouable : chaque objet est d'abord lu. S'il existe, il n'est ni recréé ni modifié, et le journal l'indique (`[prep] … déjà présent`).
- Avant toute écriture : si deux apprenants donnent le même `slug`, sortie en code 7 avec les deux e-mails.
- `nettoyer` : supprime les jobs `l06-`, `l07-` et `l09-<slug>` de la session et les schémas des apprenants. Avec `--orphelins`, supprime aussi les schémas `lane_*` et les jobs `lane-*` de plus de 24 h. Le warehouse est conservé.

- [ ] **Étape 1 : tests en échec.**
  - `test_preparer_cree_tout` : la liste ordonnée des appels du faux workspace contient chaque `CREATE` et chaque `GRANT` attendus, pour 2 apprenants.
  - `test_preparer_rejoue_sans_ecraser_job` : un job `l07-x` déjà présent n'entraîne aucun appel `jobs create` ni `jobs reset`.
  - `test_preparer_refuse_collision_slug` : `["jean.dupont@x.fr", "jean_dupont@x.fr"]` donne le code 7, les deux e-mails sont dans le message, et le faux workspace n'a reçu aucun appel.
  - `test_preparer_sans_grant_system` : aucun appel ne contient `ON SCHEMA system` ni `ON TABLE system.` à destination d'un apprenant.
  - `test_nettoyer_garde_warehouse` : aucun appel `warehouses delete`.
  - `test_reinitialiser_recree_l07_casse` : après un `l07-x` réparé (paramètre corrigé), `reinitialiser` le supprime puis le recrée avec `table_source = formation.commun.evenement`.
  - `test_reinitialiser_supprime_objets_lab` : les jobs `l06-x` et `l09-x` et le Git folder sont supprimés, le schéma est recréé vide.
  - `test_nettoyer_orphelins_24h` : un `lane_*` de 25 h est supprimé, un de 1 h est conservé.
- [ ] **Étape 2 :** lancer. Attendu : FAIL.
- [ ] **Étape 3 :** implémenter.
- [ ] **Étape 4 :** lancer. Attendu : PASS.
- [ ] **Étape 5 :** en réel, `python3 outils/preparer.py --session essai` avec 1 apprenant fictif (le WU de test), deux fois de suite. Attendu au second passage : uniquement des lignes « déjà présent ». Exécuter aussi `SELECT <SLUG_SQL>` sous le profil WU et comparer avec `slug()` : c'est la partie SQL de `test_slug_python_egal_sql`.
- [ ] **Étape 6 :** commit `feat(outils): préparation et nettoyage de session`.

---

### Task 5: lane de preuve

**Fichiers :**
- Créer : `outils/lane.py`
- Tester : `tests/test_lane.py`

**Interfaces :**
- Consomme : `charger_config`, `slug`, `executer_*`, `charger_lab`, `rendre`, `journal`, `sans_secret`, `reinitialiser` (tâche 4).
- Produit : `Verdict(lab: str, vert: bool, etapes: list[dict], duree_s: float)` ; `prouver_lab(lab: Lab, cfg: Config) -> Verdict` ; `main(argv) -> int`.
- Commande : `python3 outils/lane.py [--config config.local.toml] (labs/LNN-x | --tous)`.

Algorithme, que les tests fixent :
1. Refuser de tourner si `current-user me -p <profil_wu>` liste le groupe `admins` (code 4, message « profil WU admin : faux vert possible »), ou si `SELECT 1 FROM system.access.audit LIMIT 1` réussit sous le profil WU (code 4, message « WU lit system.* : droits trop larges »).
2. Remise à neuf : `reinitialiser(cfg, cfg.email_wu)` (tâche 4), sous le **profil formateur**. `${schema}` est le schéma du WU de test.
3. Tous les contrôles sous le profil WU : chacun doit être `KO : …`. Un contrôle en erreur (code CLI 1 ou 5) rend la lane rouge en code 1, avec « contrôle en erreur » (ENG-1).
4. Pour chaque négatif : remise à neuf, appliquer les corrigés des contrôles précédant le premier contrôle visé, appliquer le négatif, puis chaque contrôle de `echecs` doit être `KO : …`.
5. Remise à neuf, puis pour chaque n : appliquer le corrigé n, le contrôle n doit être `OK`, et le contrôle n+1 (s'il existe) doit être `KO : …`.
6. `finally` : `reinitialiser(cfg, cfg.email_wu)`.
7. Rapport JSON filtré dans `rapports/<date>-<lab>.json`, résumé sur stdout.

Codes : 0 vert, 1 invariant violé, 3, 4 et 5 propagés depuis `Resultat`.

- [ ] **Étape 1 : tests en échec**, avec le faux workspace scripté :
  - `test_lane_verte` sur `lab-mini` donne 0 ;
  - `test_controle_vert_sur_vierge` donne 1, et le contrôle est nommé dans le verdict ;
  - `test_negatif_qui_passe` donne 1 ;
  - `test_corrige_qui_rend_suivant_vert` donne 1 ;
  - `test_profil_wu_admin_refuse` donne 4, sans aucun appel SQL ;
  - `test_lane_refuse_wu_avec_acces_system` : la requête directe sur `system.access.audit` réussit, donc code 4, et aucun contrôle n'est joué ;
  - `test_lane_nettoie_sur_interruption` : `KeyboardInterrupt` simulé après l'étape 3, et `reinitialiser` est quand même appelé ;
  - `test_controle_qui_plante_sur_vierge` : sur état vierge, le contrôle rend `TABLE_OR_VIEW_NOT_FOUND`, donc lane en code 1 avec « contrôle en erreur », et non un KO accepté ;
  - `test_lane_rejouee_deux_fois_verte` : deux passages successifs sur `lab-mini` avec un faux workspace qui garde l'état donnent 0 les deux fois ;
  - `test_rapport_sans_secret` : le rapport ne contient pas l'hôte du scénario.
- [ ] **Étape 2 :** lancer. Attendu : FAIL.
- [ ] **Étape 3 :** implémenter `prouver_lab` et `main`.
- [ ] **Étape 4 :** lancer. Attendu : PASS.
- [ ] **Étape 5 :** commit `feat(outils): lane de preuve sous identité WU`.

---

### Tâches 6 à 10 : les labs

Chaque lab livre `lab.toml`, `etapes/NN-*.md`, `controles/`, `corriges/` et au moins un `negatifs/`. **Test d'acceptation de chaque lab : `python3 outils/lane.py labs/<lab>` rend 0 sur le workspace réel.** Écrire d'abord le contrôle et le négatif, puis vérifier que la lane est rouge (corrigé absent : code 7, ou contrôle KO). Écrire ensuite le corrigé et la consigne, puis vérifier que la lane est verte. Coller le résumé de la lane dans la PR.

Les contrôles `.sql` s'exécutent dans le SQL editor. Les contrôles `.py` sont des notebooks fournis dans `/Workspace/Shared/formation/controles/`, qui renvoient `dbutils.notebook.exit(...)`. Les contrôles `.sh` s'exécutent sur le poste avec la CLI. Le corrigé d'un geste fait dans l'interface est son équivalent en SQL ou en CLI.

### Task 6: L01 à L03 (J1)

| Lab | Contrôle (OK si…) | Négatif (KO attendu) |
|---|---|---|
| L01 Visite | `${schema}.l01_visite` existe, contient 1 ligne `(u, m)` avec `u = current_user()` et `m = current_metastore()` | Table créée dans `formation.commun`, ou `m` NULL |
| L02 SQL warehouse | `formation.commun.mes_requetes` contient, sur les dernières 24 h, une requête dont le texte contient `-- L02` et dont `compute.warehouse_id` n'est pas NULL | Même requête lancée depuis un notebook serverless (`warehouse_id` NULL) |
| L03 Metastore | `${schema}.ventes` (TABLE, commentaire non vide, tag `domaine`) et `${schema}.v_ventes` (VIEW) présents dans `information_schema` | Vue absente |

- [ ] Écrire les 3 labs selon la boucle ci-dessus, lane verte pour chacun. Commit `feat(labs): L01 à L03`.
- [ ] L01 cite l'Assistant comme étape facultative si les constats de la tâche 0 le donnent inactif.

### Task 7: L04 et L05 (J1)

| Lab | Contrôle | Négatif |
|---|---|---|
| L04 Grants et audit | (a) `SHOW GRANTS ON TABLE ${schema}.clients` ne contient plus `SELECT` pour le groupe `formation-binome`, et (b) `formation.commun.mon_audit` contient, sur les 48 dernières heures, un événement `updatePermissions` sur `${schema}.clients`. Si (b) est absent alors que (a) est vrai : `KO : audit non visible (latence), relancer plus tard` | GRANT laissé sans REVOKE |
| L05 Filtres | `information_schema.row_filters` contient `${schema}.clients`, et `information_schema.column_masks` contient `${schema}.clients.email` | Masque seul, sans filtre de lignes |

- [ ] Ajouter le groupe de compte `formation-binome` aux prérequis admin, dans `docs/howto/preparer-une-session.md` (tâche 11).
- [ ] Lane verte pour L04 et L05. Pour L04 (revue ingénierie, ENG-3) : si la latence de l'audit mesurée à la tâche 0 est ≤ 15 min, la lane interroge `mon_audit` toutes les 60 s, avec un plafond de 15 min (`delai_audit_s = 900` dans `lab.toml`). Sinon, la lane prouve la partie (a) et écrit `rapports/attente-audit.json` (horodatage, lab, slug du WU), et `python3 outils/lane.py --audit-veille` prouve la partie (b) au moins 24 h plus tard. L04 n'est vert qu'avec les deux preuves. Tests dans `tests/test_lane.py` : `test_l04_audit_lent_ecrit_attente` (latence au-delà du plafond : code 0 partiel, marqueur écrit, verdict « en attente », jamais « vert ») et `test_audit_veille_prouve_b` (marqueur de plus de 24 h et événement présent : vert, marqueur supprimé). Commit `feat(labs): L04 et L05`.

### Task 8: L06 (J1) et L07 (J3)

| Lab | Contrôle (notebook `.py`, SDK) | Négatif |
|---|---|---|
| L06 Job multi-tâches | Le job `l06-<slug>` a 2 tâches, la seconde dépend de la première, `max_retries == 2` sur la première, `email_notifications.on_failure` non vide, une planification `PAUSED`, et un run `SUCCESS` | Planification laissée `UNPAUSED` |
| L07 Incident | Le dernier run de `l07-<slug>` est `SUCCESS` et suit un run `FAILED`, et `${schema}.l07_ticket` a une ligne avec `cause` non vide | Relance sans corriger le paramètre (le run reste `FAILED`) |

- [ ] Lane verte pour les deux. Les jobs de la lane sont préfixés `lane-<slug>`. Commit `feat(labs): L06 et L07`.

### Task 9: L08 et L09 (J2)

| Lab | Contrôle (`.sh`, CLI sur le poste) | Négatif |
|---|---|---|
| L08 Git folder et CLI | `databricks repos list -o json` contient un repo dont l'URL est `${depot_public}` et le chemin commence par `/Users/<moi>/`, et `databricks jobs list --name l06-<slug>` renvoie 1 job | Git folder créé dans `/Workspace/Shared` |
| L09 Bundle | Un job dont le nom contient `l09-<slug>` existe avec un run `SUCCESS`. Ce contrôle se joue **avant** `bundle destroy`, qui est l'étape finale de la consigne | `bundle validate` seul, sans déploiement |

- [ ] Fournir `labs/L09-bundle/bundle/databricks.yml` : job serverless, variables `slug` et `host`, **sans hôte en dur**. L'hôte est lu depuis le profil.
- [ ] Le corrigé de L08 crée le Git folder par `databricks repos create`. L08 ne fait aucun push : le dépôt est public, en lecture seule (décision opérateur).
- [ ] Lane verte pour les deux. Commit `feat(labs): L08 et L09`.

### Task 10: L11 (J1)

| Lab | Contrôle | Négatif |
|---|---|---|
| L11 Performance | `DESCRIBE DETAIL ${schema}.l11_evenements` a `clusteringColumns` contenant `client_id`, et `DESCRIBE HISTORY` contient `OPTIMIZE` | `CLUSTER BY` sans `OPTIMIZE` |
- [ ] Lane verte pour L11. Commit `feat(labs): L11`.

---

### Task 11: documentation Diataxis et insertion dans le parcours

**Fichiers :**
- Créer : `docs/tutorial/creer-un-lab.md`, `docs/howto/preparer-une-session.md` (avec la liste des demandes à l'admin du compte : WU de test, groupe `formation-binome`, system tables, warehouse), `docs/howto/lancer-la-lane.md`, `docs/explanation/pourquoi-une-lane.md`, `README.md` complet
- Modifier : `its/databricks/parcours-databricks-ops.html` (dépôt privé `ia`), puis republier l'artefact au même lien

- [ ] Produire la doc avec `/document-generate`.
- [ ] Dans la page, ajouter une étape `exercice` par lab dans `aws-j1`, `aws-j2` et `aws-j3` (selon `jour`), avec un lien vers `etapes/` du dépôt public. Mettre à jour les durées : J1 ~6 h 15, J2 ~8 h 15, J3 ~7 h 15. Retirer « combler les pré-requis AWS » de J1. Les nouveaux `data-id` sont préfixés `aws-lNN`.
- [ ] Vérifier que la page n'est pas copiée dans le dépôt public : `scan_depot.py` vert.
- [ ] Commits séparés dans les deux dépôts.

---

## Hors plan (étapes suivantes du pipeline)

- e2e : `/qa` par un pair non-auteur sur L01 à L05 (scénario Q5).
- `/review`, puis `/cso`, qui doit être vert avant le passage public.
- ADR dans `docs/adrs/` : reprendre ADR-001 à ADR-005 de la spec.
- Reportés en v2 (revue CEO du 2026-12-01, TODOS.md du dépôt des labs) : L10 version d'environnement serverless, L12 coût, démonstration L13 run-as.
- Ship : scan de tout l'historique (`git log -p | python3 outils/scan_depot.py --stdin`), puis `gh repo edit --visibility public --accept-visibility-change-consequences`.

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | ISSUES OPEN | mode: SCOPE_REDUCTION, 0 critical gaps ; ENG-P1 transmis puis résolu par la revue ingénierie (ENG-1) |
| Outside Review | codex (désactivé) | Independent 2nd opinion | 0 | disabled | règle du poste ; no completed external review |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | ISSUES OPEN | 4 issues, 0 critical gaps ; ENG-1, ENG-2, ENG-3 acceptés et intégrés ; revue : `2026-12-01-labs-aws-eng-review.md` |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | non requise (aucun nouveau motif d'interface) |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review, disabled (codex_reviews disabled), aucune revue externe.
- **VERDICT:** CEO et ENG terminées, remèdes intégrés au plan ; prêt pour l'exécution, sous réserve de la tâche 0 (accès CLI, identité WU de test, system tables).

NO UNRESOLVED DECISIONS
