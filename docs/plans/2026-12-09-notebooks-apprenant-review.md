# Revue pré-fusion : notebooks apprenant

- Date : 2026-12-09
- Branche : `feat/notebooks-apprenant` (HEAD `d6c2137`), base `main` (merge-base `ceda261`, rafraîchie)
- Outil : skill `/review` (gstack), en relecture seule. Aucun correctif appliqué, aucun commit.
- Références : `docs/arch/2026-12-09-notebooks-apprenant-spec.md`, `docs/plans/2026-12-09-notebooks-apprenant-plan.md`

## Bilan

**Pre-Landing Review : 18 constats (0 Critical, 3 Important, 15 Minor), revue INCOMPLÈTE.** La Task 4 du plan (vérification sur le workspace réel) n'est pas couverte par cette revue. Aucune commande `databricks` n'a été lancée, car une lane tournait.

| Gravité | Nombre |
|---|---|
| Critical | 0 |
| Important | 3 |
| Minor | 15 |

Preuves exécutées :

- `python3.15 -m pytest -q` : **402 passed, 1 skipped**. Tout tourne sur le faux workspace (`tests/faux_workspace.py`) : rien n'a été prouvé sur le workspace réel.
- Générateur pur (`outils/cahier.py`) exécuté en local sur les 10 labs (slug `a_b`) : les 10 notebooks sont générés et il ne reste aucun `<slug>` hors des cellules de contrôle.
- Le profil formateur et `config.local.toml` n'ont pas été lus.

Relecteurs :

- Passe principale (checklist gstack).
- 5 spécialistes : tests, maintenabilité, sécurité (aucun constat), performance, simplification.
- Passe adversariale Claude et red team.
- Codex désactivé chez l'opérateur, donc aucune voix extérieure.

Portée : le code et les étapes livrés correspondent au plan. Seul écart : la cellule `%md` « Contrôle : exécutez la cellule suivante » prévue par le plan (Task 2) a été retirée. C'est voulu (commit `d1423f3`, test `test_controle_sans_redite`) et non signalé ici.

Gate edits : 6 hunks listés, 2 lus, 1 constat ouvert (M13 ci-dessous). Le `# noqa: E402` de `tests/test_cahier.py` (RH-13) suit la convention du dépôt (`test_lab.py`, `test_lane.py`) : ce n'est pas un constat.

## Important

### I1. Une identité `..` mène à une suppression récursive hors du Home de l'apprenant

- Fichiers : `outils/preparer.py:31` (`_PRINCIPAL = re.compile(r"[\w.@+-]+")`) et `outils/preparer.py:386`.
- Ligne en cause, à la ligne 386 :

  ```python
  workspace delete /Users/{email}/{prefixe} --recursive
  ```

- Scénario d'échec : une coquille dans la liste des apprenants donne `..` (ou `.`). L'identité passe `_PRINCIPAL`, et son slug `__` passe `verifier_slugs`. `nettoyer` ou `--reinitialiser` lance alors `workspace delete /Users/../formation --recursive`.
  - Si l'API résout `..`, la cible devient `/formation`. Or `_sans_workspace` traite `/formation` comme le même objet que `/Workspace/formation`, le dossier partagé du formateur (notebooks et contrôles publiés).
  - `_cahiers` ferait aussi `mkdirs` et poserait `CAN_MANAGE` sur ce chemin.
  - Avant cette branche, aucune suppression récursive ne partait de `/Users/<email>` hors `.bundle/l09-bundle`.
- Confiance : 5/10. Personne n'a vérifié que l'API résout `..`, et la configuration est une entrée du formateur, donc de confiance. Si l'API résout `..`, c'est une perte de données : il faut alors classer ce constat Critical.
- Correctif proposé (recommandé) : dans `verifier_slugs`, refuser toute identité qui commence par `.` ou qui contient `..`, par exemple `_PRINCIPAL = re.compile(r"[\w+-][\w.@+-]*")` plus un test `".." not in i`. Ajouter un test paramétré (`..`, `.`, `a..b@x.fr`) qui attend `ErreurFormat`.

### I2. Le notebook L07 donne la réponse de l'incident

- Fichiers : `outils/cahier.py:49-56` (contrôle recopié tel quel) et `labs/L07-incident/controles/01.py:40`.
- Ligne en cause, recopiée dans le notebook :

  ```python
  if table_du_run(w, runs[0]) != "formation.commun.evenements":
  ```

- Scénario d'échec : en J3, l'apprenant ouvre `L07-incident` et lit la dernière cellule. Elle nomme la table correcte que l'étape lui demande de trouver en lisant l'erreur du run. Le diagnostic, qui est l'objectif du lab, est court-circuité.
- La spec écrit pourtant (ADR-004, §9) que la solution des gestes-objectifs « n'est plus lisible dans l'étape, seulement dans `corriges/` ». Avant cette branche, le contrôle n'était visible que dans le dépôt, et en lecture seule dans `/Workspace/formation/controles/L07`.
- Le même risque existe en plus faible pour les autres contrôles SQL (L04, L05), qui décrivent l'état attendu.
- Confiance : 8/10.
- Correctif proposé (recommandé) : pour L07, ne pas recopier le corps du contrôle. Terminer le notebook par une cellule qui lance le contrôle publié, `%run /Workspace/formation/controles/L07/01`. Le dossier est en `CAN_READ` pour `users` : vérifier que `%run` y est permis. Sinon, ajouter au `lab.toml` un drapeau du type `controle_visible = false`.
- Ce choix touche la pédagogie. La décision revient à l'opérateur, et l'ADR-003 (contrôle recopié à l'octet) est à amender.

### I3. Génération lancée après les effets de bord : un apprenant peut se retrouver sans notebook

- Fichiers : `outils/preparer.py:307` (`_cahiers(cfg, email)` en fin de `_apprenant`) et `outils/preparer.py:406` (`supprimer_objets` avant `_apprenant`).
- Premier scénario d'échec (`--reinitialiser`) : une étape est mal formée, par exemple un bloc ```` ```sql ```` non fermé ou l'ancien jeton `<votre_schéma>`.
  - `supprimer_objets` supprime d'abord `/Users/<email>/formation`.
  - `_apprenant` recrée ensuite schéma, droits et job l07.
  - `generer` lève alors `ErreurFormat` (code 7). L'apprenant n'a plus aucun notebook jusqu'à la correction.
  - La lane, qui appelle `reinitialiser` pour le WU, s'arrête en code 7 sur tous les labs.
- Second scénario (`preparer`) : l'erreur sort après le premier apprenant, et tous les suivants sont sautés.
- Le plan accepte ce comportement (point de revue 3). Mais la docstring de `_cahiers`, « une étape illisible lève ErreurFormat avant tout import », laisse croire à une garantie plus large qu'elle n'est.
- Les 10 labs sont aussi relus et régénérés pour chaque identité.
- Confiance : 7/10.
- Correctif proposé (recommandé) : générer une fois les gabarits, avant tout appel CLI, dans `preparer()` et dans `reinitialiser()` (avant `supprimer_objets`). Substituer ensuite `<slug>` par apprenant. Ajouter un test : `reinitialiser` avec `generer` qui lève, puis 0 appel `workspace delete /Users/`.

## Minor

- **M1 `outils/cahier.py:65`** : le paramètre `dossier` de `generer(lab, dossier, slug)` n'est jamais lu. Les chemins viennent de `lab.etapes` et `lab.controles`. Relevé par la maintenabilité et la simplification.
  - Échec : aucun, c'est du code mort.
  - Correctif : retirer le paramètre, puis l'import `Path`, et adapter `preparer.py:275`, `test_cahier.py` et le faux `generer` de `test_etape_illisible_aucun_import`.
- **M2 `outils/preparer.py:388`** : un dossier est reconnu absent sur le texte libre `doesn't exist`.
  - Échec : une autre erreur qui contient ce texte (principal inconnu, parent absent) serait journalisée « absent » et ignorée. À l'inverse, si une version de la CLI change ce libellé, `nettoyer` échoue (`Echec`) avant `DROP SCHEMA`, car `dossier` précède `schema` dans `OBJETS_APPRENANT`.
  - Correctif : exiger la forme `Path (/Users/<email>/formation) doesn't exist`, avec le chemin exact.
- **M3 `outils/preparer.py:290`** : tout « already exists » est journalisé « notebook gardé ».
  - Échec : un objet du même nom créé par l'apprenant (dossier `L04-grants-audit`, fichier) passe pour le notebook servi.
  - Correctif : accepter seulement le message qui cite le chemin exact importé. Optionnel : `workspace get-status` pour vérifier `object_type == NOTEBOOK`.
- **M4 `outils/preparer.py:289`** : une correction d'étape ou de contrôle en cours de session n'atteint pas un apprenant déjà servi. `preparer` rend 0 avec « gardé », et rien n'indique la version d'un notebook. Cette dette est connue (TODOS.md, `--rafraichir`).
  - Correctif : écrire une empreinte des sources dans la cellule d'en-tête et journaliser un avertissement quand elle diffère.
- **M5 `outils/cahier.py:37-39` et `:56`** : le SQL des étapes et des contrôles est recopié sans vérification.
  - Échec : une ligne `-- COMMAND ----------` ou `-- MAGIC …` dans un bloc SQL ou un `controles/*.sql` couperait la cellule en silence. La garantie « contrôle identique à l'octet » serait alors rompue sans erreur. Aucun lab n'a une telle ligne aujourd'hui.
  - Correctif : lever `ErreurFormat` sur ces préfixes, avec un test.
- **M6 `outils/cahier.py:32`** : seul ```` ```sql ```` exact ouvre une cellule.
  - Échec : ```` ```SQL ````, ```` ~~~sql ```` ou ```` ```sql autre ```` tombent dans le Markdown sans avertissement, et l'auteur obtient une étape sans cellule exécutable.
  - Correctif : n'accepter que ```` ```sql ```` et ```` ```sql editeur ````, et lever `ErreurFormat` sur toute autre clôture qui commence par `sql` (insensible à la casse).
- **M7 `outils/cahier.py:76`** : une erreur de lecture d'un fichier de contrôle est présentée comme « étape illisible ». Le message trompe le formateur.
  - Correctif : distinguer « contrôle illisible ».
- **M8 `docs/tutorial/demarrer-apprenant.md:15`** : « il figure aussi en tête de chaque notebook » est faux pour L02, dont l'étape ne contient aucun `<slug>`. Pour L09, le slug n'apparaît que dans le paragraphe Prérequis.
  - Correctif : ajouter la phrase « Votre identifiant est `<slug>` » à L02, ou corriger la page.
- **M9 `docs/tutorial/demarrer-apprenant.md:36`** : « La dernière cellule est le contrôle » est faux pour L08 et L09. Leur contrôle `.sh` est sauté, et le notebook n'a que du Markdown.
  - Correctif : préciser que le contrôle de L08 et L09 se lance au terminal.
- **M10 `docs/tutorial/demarrer-apprenant.md:34-37` et `labs/L04-grants-audit/etapes/01-grants-audit.md`** : le tutoriel met en avant **Run all**.
  - Échec : un Run all après le REVOKE recrée `clients` (`CREATE OR REPLACE`). Le `created` de la table change, et la fenêtre d'audit du contrôle L04 repart de zéro. Un apprenant qui relance Run all sur « KO latence » boucle.
  - L04 et L05 partagent aussi la table `formation.<slug>.clients` : un Run all de L05 casse la preuve de L04, et l'inverse retire le filtre et le masque de L05. Ce partage existait déjà, mais Run all rend le cas probable.
  - Correctif : dans le tutoriel, « après la 1re passe, relancez la cellule voulue, pas Run all ». À terme, des tables distinctes (`l04_clients`, `l05_clients`), ce qui demande de toucher les contrôles et les corrigés.
- **M11 `docs/tutorial/demarrer-apprenant.md:36`** : en L06 et L07, le contrôle Python finit par `dbutils.notebook.exit(...)`. En exécution interactive, la sortie de la cellule n'est probablement pas `OK` seul (confiance 5/10, à voir sur le workspace).
  - Correctif : vérifier l'affichage réel, puis ajuster la phrase.
- **M12 `outils/preparer.py:307`** : chaque remise à neuf de la lane recrée 10 notebooks du WU, soit environ 14 appels CLI séquentiels, et `lane.py` remet à neuf avant chaque lab et dans son `finally`. Le surcoût est estimé à plusieurs minutes sur `--tous`. Le plan l'accepte et demande de le mesurer (Task 4), mais la mesure n'est pas faite.
  - Correctif : mesurer d'abord. Si c'est gênant, ne pas déposer les notebooks pour le WU sur le chemin de la lane (paramètre de `_apprenant`).
- **M13 (gate, ouvert) `tests/test_cahier.py:32`** : la branche `sh` de `test_controle_identique` vérifie seulement que la dernière cellule n'est pas vide. Le plan prévoyait que la commande du contrôle figure dans le notebook. Le texte réel des étapes (`bash controles/01.sh`, `bash ../controles/01.sh`) ne correspond pas à l'assertion du plan, d'où l'affaiblissement.
  - Option recommandée : rétablir une assertion utile, `"controles/01.sh" in out`. Décision laissée à l'opérateur.
- **M14 `tests/test_preparer.py:571` et `tests/test_etapes.py:9`** : le nombre de labs est codé en dur (`== 10`). Un 11e lab casse ces tests sans aucun défaut produit.
  - Correctif : dériver le nombre de `glob("*/lab.toml")`.
- **M15 `tests/test_cahier.py`** :
  - Ligne 88 : affectation morte. `lab = _lab(...)` est écrasée par `_lab_py`.
  - Tests manquants : bloc ```` ```sql ```` vide (pas de cellule, `cahier.py:38`) et contrôle `.py` sans en-tête `# Databricks notebook source` (la 1re ligne doit être gardée, `cahier.py:53-55`).
  - Correctif : retirer l'affectation et ajouter ces 2 tests, dont le squelette est donné par le spécialiste tests.

## Hors constats, à vérifier sur le workspace réel

- **Home absent** (confiance 4/10, red team) : `workspace mkdirs /Users/<email>/formation` par le formateur, pour un apprenant jamais connecté, crée le Home sous l'admin. Le `CAN_MANAGE` n'est posé que sur `formation`. Vérifier que L08 étape 3 (Git folder dans `/Users/<vous>`) marche encore. Vérifier aussi qu'une adresse en casse mixte dans la configuration n'ouvre pas un Home que l'apprenant ne voit pas.
- **Task 4 du plan non faite dans cette revue** :
  - `preparer` passé deux fois ;
  - notebooks L01, L03, L11 et L06 joués par le WU ;
  - lane `--tous` à 10 VERT, avec sa durée ;
  - relecture du notebook L01 par un débutant.

## Exploratory QA and Verification Results

| Vérification | Méthode | Résultat |
|---|---|---|
| Suite de tests | `python3.15 -m pytest -q` | 402 passed, 1 skipped |
| Génération des 10 notebooks | `generer()` en local, slug `a_b` | OK, aucun `<slug>` résiduel hors contrôle |
| Notebook L05 relu | sortie du générateur | cellules correctes. La cellule `<à compléter>` contient aussi `m_email` : Run all s'arrête avant sa création, comme le tutoriel le dit |
| Import, droits, suppression réels | non lancé (consigne : aucune commande `databricks`) | **non couvert** |

## Dispositions (2026-12-09)

- I1, I3, M8, M9, M10, M13, M14, M15 : corrigés (36a63d1, 9a01deb). M1 : corrigé (d6c2137).
- I2 : décision opérateur « garder + avertir » : contrôle recopié (ADR-003 inchangé), avertissement dans l'étape L07.
- M11 : la sortie d'un contrôle Python s'affiche `Notebook exited: OK` ; page apprenant précisée. Valeur `OK` vérifiée par job sur le workspace réel (notebook L06 du WU).
- M12 : mesuré : `lane.py --tous` VERT sur 10 labs, environ 45 min au total ; surcoût accepté.
- M2, M3, M4, M5, M6, M7 : acceptés tels quels (messages CLI réels relevés dans `docs/reference/constats-workspace.md` ; dette de rafraîchissement dans `TODOS.md`).
