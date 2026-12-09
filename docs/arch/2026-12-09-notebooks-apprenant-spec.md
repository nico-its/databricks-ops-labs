# Parcours apprenant : un notebook par lab, déjà dans le workspace

> État du document : brouillon
> Auteur : auto (Claude), pour le formateur
> Date : 2026-12-09
> Périmètre : `outils/preparer.py`, nouveau `outils/cahier.py`, `tests/`, `labs/*/etapes/*.md`, `README.md`, `docs/`
> Niveau : M
> Documents liés : rapport « ressenti débutant » et « propositions du correcteur » (2026-12-08, hors dépôt, repris au §1.1), `docs/arch/2026-12-08-racine-workspace-spec.md`, ADR-0001

## Historique des révisions

| Date | Résumé du changement | Besoin à l'origine |
| --- | --- | --- |
| 2026-12-09 | Première version | Parcours trop complexe pour un débutant ; souhait « format MS Learn » de l'opérateur |
| 2026-12-09 | Corrections des revues CEO et ingénierie : code 7, ordre droit puis imports, jeton substitué unique, risques durée de lane et contrôle modifiable | Revues du plan |

## Grille de relecture

- [ ] Chap. 1 : objectifs vérifiables, parties prenantes
- [ ] Chap. 2 : contraintes avec impact
- [ ] Chap. 3 : frontière et interfaces
- [ ] Chap. 4 : stratégie reliée aux objectifs et contraintes
- [ ] Chap. 5 : schéma, emplacements
- [ ] Chap. 6 : chemin principal et chemin d'échec
- [ ] Chap. 7 : unités de déploiement
- [ ] Chap. 8 : au moins 3 concepts transverses
- [ ] Chap. 9 : au moins 3 ADR avec conséquence négative
- [ ] Chap. 10 : un scénario par objectif de qualité
- [ ] Chap. 11 : risques P0/P1 avec responsable et vérification
- [ ] Chap. 12 : sigles définis

---

## 1. Introduction et objectifs

### 1.1 Contexte et problème

Un agent jouant un apprenant débutant (admin ops, jamais sur Databricks, habitué à Microsoft Learn) a parcouru L01, L02, L06, L07 et L08 le 2026-12-08. Verdict : jouable avec un formateur, difficile seul. Trois blocages reviennent :
- aucune porte d'entrée apprenant : `README.md:1-26` parle à l'opérateur ;
- « exécutez `controles/01.sql` » dans L01-L05 et L11 (`labs/L01-visite/etapes/01-visite.md:27`) : le fichier n'est publié nulle part dans le workspace (`outils/preparer.py:190-194` ne publie que les contrôles notebook) et le dépôt n'est cloné qu'en L08 ;
- chaque étape demande de calculer son identifiant par une regex puis de remplacer `<votre_schéma>` à la main (`labs/L01-visite/etapes/01-visite.md:5-7`), alors que `preparer` connaît déjà ce slug et sait le substituer (`outils/preparer.py:249`).

La vérification du 2026-12-09 a révélé une régression : depuis la restriction de la racine (2026-12-08), `users` n'a que `CAN_READ` sur `/Workspace/formation` (`outils/preparer.py:21`). La table « Notebook ACLs » de la documentation Databricks n'autorise « Run commands » qu'à partir de `CAN_RUN`, et « Clone » qu'à partir de `CAN_EDIT`. Les contrôles de L06 et L07 (« ouvrez `/Workspace/formation/controles/L06/01` et lancez-le », `labs/L06-job-multitaches/etapes/01-job.md:27`) ne sont donc plus lançables par l'apprenant dans l'interface. Par job, ils passent (run du WU, code 0).

L'opérateur veut le geste Microsoft Learn : ouvrir un notebook et le dérouler. Il a choisi le 2026-12-09 l'option « quick wins puis notebook par lab », avec une pédagogie mixte.

### 1.2 Objectifs

- `preparer` dépose dans `/Users/<email>/formation/` un notebook par lab, avec le slug de l'apprenant déjà substitué et le contrôle en dernière cellule.
- L'apprenant lance son premier geste utile en 4 actions au plus après connexion (Workspace, Home, `formation/L01-visite`, Run).
- Chaque contrôle est lançable par l'apprenant depuis son notebook, y compris L06 et L07 (corrige la régression).
- Une page « Apprenant : commencez ici » donne l'ordre des labs, les prérequis, le glossaire et les règles, sans valeur ITS.
- Les étapes n'emploient plus qu'un seul jeton, `<slug>`, et disent les délais réels (L02, L04, L09), les dépendances (L07, L08, L09) et les pièges connus (apostrophe L07, compte admin L05, `python` sous Windows L08).
- La preuve par lane reste entière : `outils/lane.py` n'est pas modifié et les 10 labs restent VERTS.

### 1.3 Non-objectifs

- Faire jouer à la lane les cellules du notebook comme corrigé (« phase 2 » du correcteur).
- Publier les contrôles SQL dans `/Workspace/formation` (ADR-005).
- Donner `CAN_RUN` à `users` sur `/Workspace/formation`.
- Traduire l'interface Databricks ou ajouter des captures d'écran.
- Convertir L08 et L09 en labs notebook : ils restent CLI sur le poste.
- Mettre à jour automatiquement le notebook d'un apprenant qui l'a déjà (ADR-002).

### 1.4 Objectifs de qualité

| Priorité | Objectif de qualité | Scénario vérifiable |
| --- | --- | --- |
| P0 | Fidélité du contrôle | La dernière cellule de chaque notebook généré est identique, à l'octet près, au fichier `controles/01.*` du lab (hors préfixe `-- MAGIC` des cellules Python) : 10 labs sur 10 en test. |
| P0 | Confidentialité du dépôt | `scan_depot.py` rend 0 ; aucun slug réel, hôte ni UUID dans les modèles versionnés : la substitution n'a lieu qu'à l'import. |
| P1 | Facilité d'entrée | Un apprenant atteint sa première cellule exécutable en ≤ 4 actions ; 0 remplacement manuel de `<slug>` dans un notebook généré. |
| P1 | Travail préservé | Un second `preparer` laisse intact un notebook déjà présent (0 `--overwrite` sur `/Users/...`) ; seul `--reinitialiser` le recrée. |
| P1 | Preuve intacte | `lane.py --tous` reste VERT sur les 10 labs après le changement. |

### 1.5 Parties prenantes

| Partie prenante | Attentes | Ce qu'elle cherche dans ce document |
| --- | --- | --- |
| Apprenant débutant | Ouvrir un notebook et le dérouler sans formateur | §3.2, §6.1, page apprenant |
| Formateur / opérateur | Préparer une session en une commande ; garder la preuve | §5, §6, §7, §11 |
| Auteur de lab | Écrire une étape une seule fois, sans format nouveau | §8.4, ADR-001, ADR-004 |
| Relecteur sécurité | Aucun droit élargi sur `/Workspace/formation`, aucune fuite ITS | §8.1, ADR-002, ADR-005 |

---

## 2. Contraintes d'architecture

| Type | Contrainte | Impact |
| --- | --- | --- |
| Technique | Outillage Python stdlib + CLI `databricks` ≥ 1.28.0 (ADR-0001) | Le générateur est un module pur sans dépendance ; l'import passe par `workspace import --format SOURCE --language SQL`, pas par un format `.ipynb`/`.dbc`. |
| Environnement | Workspace serverless ; apprenants simples `users` ; `/Workspace/formation` en `CAN_READ` (garde `_verifier_dossier_ferme`) | Le notebook de l'apprenant ne peut pas vivre sous `/Workspace/formation` : il va dans son dossier personnel (ADR-002). |
| Conformité | Dépôt public, aucune valeur ITS (`scan_depot.py`, hook pre-push) | Les étapes restent des modèles avec `<slug>` ; la valeur réelle n'existe que dans le notebook importé (ADR-001). |
| Processus | Chaque lab est prouvé par la lane (vierge ROUGE, négatifs, corrigé VERT) | `lane.py` et les fichiers `controles/`, `corriges/`, `negatifs/` ne changent pas ; le notebook copie le contrôle (ADR-003). |
| Convention | Format de lab (`docs/reference/format-lab.md`) : `etapes/*.md` en Markdown lisible sur GitHub | Pas de balisage nouveau : seul un bloc ```` ```sql ```` devient cellule (§8.4). `not-architecture-shaping` pour le reste du format. |
| Convention | Journal mono-niveau `journal(OUTIL, …)`, aucun chemin muet | Chaque notebook créé, gardé ou supprimé laisse une ligne. `not-architecture-shaping`. |
| Ressource | Session d'environ 10 apprenants + WU ; ~1-2 s par appel CLI | 10 labs × 11 identités ≈ 110 imports : quelques minutes de `preparer`, accepté (§10). |

---

## 3. Contexte et périmètre

### 3.1 Frontière du système

Le système est l'outillage du formateur (`outils/`) et les supports apprenants versionnés (`labs/*/etapes/`, page apprenant). Il fournit à chaque identité de la configuration un dossier `/Users/<email>/formation/` de notebooks prêts à dérouler. Il ne fournit ni compte, ni URL du workspace (valeurs ITS, données par le formateur), ni correction automatique : le contrôle affiche `OK` ou `KO : …`.

Éléments de frontière :
- entrée : `labs/*/lab.toml`, `labs/*/etapes/*.md`, `labs/*/controles/01.*`, configuration locale ;
- sortie : notebooks SQL source dans le workspace, lignes de journal ;
- hors frontière : la lane (`outils/lane.py`), inchangée, qui reste le juge de la preuve.

### 3.2 Acteurs externes et interfaces

| Objet externe | Type | Entrée | Sortie | Interface/canal | Exigence |
| --- | --- | --- | --- | --- | --- |
| Formateur | Utilisateur | `python3 outils/preparer.py --session s --config …` | Journal, code de sortie | stdio | Code 0 si tout est en place ; code ≠ 0 et ligne lisible sinon |
| CLI Databricks (profil formateur) | Outil / API | `workspace mkdirs`, `workspace import <chemin> --file f --language SQL --format SOURCE` (sans `--overwrite`), `workspace get-status`, `permissions update directories`, `workspace delete --recursive` | Code, message (`already exists`, `RESOURCE_DOES_NOT_EXIST`) | subprocess via `outils/cli.py` | Réimport sur un objet présent : code 1 « already exists » (constaté le 2026-12-09) |
| Apprenant | Utilisateur | Clics dans l'UI : Workspace > Home > `formation/<Lxx>` ; Run | Cellules exécutées, `OK`/`KO` | navigateur | ≤ 4 actions avant la 1re cellule |
| Compute serverless | Service | Cellules SQL (dont `BEGIN … END`, `EXECUTE IMMEDIATE`) et `%python` | Résultats, `dbutils.notebook.exit` | notebook | Contrôle L01 exécuté sans erreur en serverless (constaté le 2026-12-09) |
| Lane (`outils/lane.py`) | Composant | Lab | VERT/ROUGE | Python | Inchangée ; doit rester VERTE |

### 3.3 Dans le périmètre

- Générateur `md + contrôle → notebook SQL source` (`outils/cahier.py`).
- Dépôt des notebooks par `preparer` pour chaque identité ; suppression par `nettoyer` et `--reinitialiser`.
- Réécriture éditoriale des 10 `etapes/*.md` : jeton `<slug>`, délais, prérequis, pièges, cellules « à compléter » de L04 et L05.
- Page apprenant (`docs/tutorial/`) et lien en tête du `README.md`.
- Tests unitaires du générateur et de `preparer` ; vérification réelle sous le WU.

### 3.4 Hors périmètre

- Lane jouant le notebook (§1.3).
- Publication des contrôles SQL sous `/Workspace/formation` (ADR-005).
- Captures d'écran, traduction de l'UI.
- Rafraîchissement automatique d'un notebook existant.

---

## 4. Stratégie de solution

| Objectif ou contrainte | Stratégie | Détail |
| --- | --- | --- |
| Fidélité du contrôle (P0) | Le générateur recopie le fichier de contrôle du lab, sans le réécrire ; un test compare à l'octet | ADR-003, §5.2 |
| Confidentialité (P0) ; contrainte dépôt public | Modèles versionnés avec `<slug>` ; substitution au seul moment de l'import, comme `l07.json` | ADR-001, §8.1 |
| Facilité d'entrée (P1) | Notebook déjà déposé dans le Home de l'apprenant, slug substitué ; page apprenant unique | ADR-002, §6.1 |
| Travail préservé (P1) | Import sans `--overwrite` ; « already exists » = gardé ; `--reinitialiser` supprime puis recrée | ADR-002, §6.2 |
| Preuve intacte (P1) ; contrainte processus | `lane.py` inchangée ; notebook = copie du contrôle prouvé | ADR-003 |
| Contrainte environnement (`CAN_READ` sur `/Workspace/formation`) | Notebook dans `/Users/<email>/formation`, droit `CAN_MANAGE` posé explicitement pour l'apprenant | ADR-002, §8.1 |
| Contrainte technique (stdlib, CLI) | Format SOURCE SQL (texte), pas `.ipynb` | ADR-001 |
| Contrainte convention (format de lab) | Un seul critère de cellule : bloc ```` ```sql ```` exact ; tout le reste en `%md` | ADR-004, §8.4 |
| Pédagogie mixte (décision opérateur) | Cellules pré-remplies par défaut ; geste-objectif écrit `<à compléter>` dans l'étape même | ADR-004 |

---

## 5. Vue des blocs

### 5.1 Niveau 1

```mermaid
flowchart LR
  E[labs/*/etapes/*.md + controles/01.*] --> C[cahier.py : generer]
  C --> P[preparer.py : _cahiers]
  P -->|workspace import SQL SOURCE| W[(/Users/email/formation/Lxx)]
  N[nettoyer / --reinitialiser : supprimer_objets] -->|workspace delete| W
  L[lane.py inchangée] -. joue controles/ du dépôt .-> E
  A[Apprenant] -->|Run| W
```

| Nom | Responsabilité | Interface | Dépendances | Exigence | Emplacement | Risque |
| --- | --- | --- | --- | --- | --- | --- |
| Générateur | Transformer étapes + contrôle d'un lab en texte de notebook SQL source, slug substitué. **Ne** publie rien (ADR-001). | `generer(lab: Lab, dossier: Path, slug: str) -> str` | `outils/lab.py` (`Lab`, `charger_lab`) | Pur, déterministe ; contrôle recopié à l'octet | `outils/cahier.py` (nouveau) | Markdown inattendu → cellule mal découpée |
| Dépôt des notebooks | Créer `/Users/<email>/formation`, importer chaque notebook sans écraser, poser `CAN_MANAGE` à l'apprenant | `_cahiers(cfg, email) -> None`, appelé par `_apprenant` | Générateur, `_cmd`, `executer_cmd`, `_acl`, `journal` | Idempotent ; une ligne de journal par notebook | `outils/preparer.py` | Home absent ou droits non hérités |
| Suppression | Supprimer `/Users/<email>/formation` | entrée `("dossier", "formation")` de `OBJETS_APPRENANT` | `supprimer_objets` | Absent toléré et journalisé | `outils/preparer.py:25`, `supprimer_objets` | Suppression d'un dossier homonyme créé par l'apprenant |
| Supports apprenant | Étapes harmonisées, page « commencez ici » | Markdown | — | Aucune valeur ITS | `labs/*/etapes/*.md`, `docs/tutorial/demarrer-apprenant.md`, `README.md` | Dérive entre étape et notebook : aucune, le notebook est généré |
| Lane | Prouver chaque lab ; **ne** joue **pas** le notebook (ADR-003) | `lane.py <lab>` | inchangée | VERT sur 10 labs | `outils/lane.py` | — |

### 5.2 Niveau 2 : le générateur

Entrée : un `Lab` chargé (nouveau champ `etapes: tuple[Path, ...]`, ordre de `lab.toml`), son dossier, le slug. Sortie : une chaîne.

1. En-tête `-- Databricks notebook source`.
2. Pour chaque fichier de `etapes` (ordre de `lab.toml`) : découpe en segments. Un bloc clôturé dont la ligne d'ouverture est exactement ```` ```sql ```` devient une cellule SQL (contenu sans l'indentation de liste commune). Tout le reste devient une cellule `%md` : chaque ligne préfixée par `-- MAGIC ` (ligne vide : `-- MAGIC`). Les cellules sont séparées par `-- COMMAND ----------`.
3. Le texte de l'étape est gardé tel quel, y compris sa phrase « Contrôle : … », réécrite pour valoir sur GitHub et dans le notebook (« dernière cellule du notebook ; sur GitHub : `controles/01.sql` »). Une cellule `%md` « Contrôle : exécutez la cellule suivante. Résultat attendu : `OK`. » précède la cellule de contrôle (sauf `sh`).
4. Dernière cellule, selon `Controle.sorte` :
   - `sql` : le fichier tel quel ;
   - `notebook` : `-- MAGIC %python` puis chaque ligne du `.py` préfixée par `-- MAGIC ` ; la ligne d'en-tête `# Databricks notebook source` est retirée ;
   - `sh` : cellule `%md` « Dans votre terminal, depuis votre clone du dépôt : `bash labs/<dossier>/controles/01.sh` ».
5. Substitution : `<slug>` → slug réel, partout sauf dans la cellule de contrôle (le contrôle calcule le slug lui-même et ne contient aucun jeton, `outils/lab.py:85`).

Erreurs : un bloc ```` ```sql ```` non fermé, ou une étape qui contient encore `<votre_schéma>`, lèvent `ErreurFormat` (code 7, `outils/config.py:6`) : `preparer` s'arrête avant tout import de notebook. `<votre_schéma>` n'est cherché que dans les étapes (les messages KO des contrôles L01 et L11 citent `<votre schéma>`, avec espace).

---

## 6. Vue d'exécution

### 6.1 Chemin principal

```mermaid
sequenceDiagram
  participant F as Formateur
  participant P as preparer._apprenant
  participant C as cahier.generer
  participant D as CLI (profil formateur)
  participant A as Apprenant
  F->>P: preparer --session s
  loop 10 labs
    P->>C: generer(lab, dossier, slug(e))
    C-->>P: texte SQL source
  end
  P->>D: workspace mkdirs /Users/e/formation
  P->>D: workspace get-status /Users/e/formation → object_id
  P->>D: permissions update directories <id> {e: CAN_MANAGE}
  loop 10 labs
    P->>D: workspace import /Users/e/formation/Lxx-nom --language SQL --format SOURCE
    D-->>P: code 0 → journal « notebook Lxx-nom de <slug> créé »
  end
  A->>A: Workspace > Home > formation > L01-visite > Run all
  A-->>A: dernière cellule : OK
```

Le fichier temporaire du notebook est écrit dans un `tempfile.TemporaryDirectory` puis supprimé ; il porte le slug réel et ne touche jamais le dépôt.

### 6.2 Chemins d'échec

| Situation | Déclencheur | Traitement |
| --- | --- | --- |
| Notebook déjà présent | `workspace import` rend code 1 avec `already exists` | Journal « notebook Lxx de <slug> déjà présent (gardé) » ; on continue. |
| Autre échec d'import (droits, délai) | code ≠ 0 sans `already exists` | `_ok` lève `Echec(code)` : `preparer` s'arrête, code rendu au formateur. |
| Étape mal formée | `ErreurFormat` du générateur | Arrêt code 7 avant tout import de notebook (schéma, grants et job l07 de l'apprenant en cours sont déjà posés, idempotents) ; ligne « étape illisible (Lxx) : … ». La lane, qui passe par `reinitialiser`, s'arrête alors en code 7 sur chaque lab. |
| Suppression d'un dossier absent | `workspace delete` rend `RESOURCE_DOES_NOT_EXIST` | Journal « dossier formation de <slug> absent » ; continue. Autre code : `Echec`. |
| Cellule « à compléter » non remplie | L'apprenant fait Run all | La cellule échoue sur `<à compléter>` (erreur de syntaxe), Run all s'arrête là : c'est le signal voulu (ADR-004). |

### 6.3 Démarrage, reprise

- `preparer` relancé après une interruption : les notebooks déjà importés sont gardés, les manquants créés, le droit reposé (idempotent).
- Contenu d'étape modifié après un pull : les notebooks existants ne changent pas ; le formateur lance `--reinitialiser <email>` pour un apprenant qui doit repartir de zéro (documenté dans le guide).
- La lane appelle `reinitialiser` (`outils/lane.py:110`) : le WU reçoit des notebooks neufs à chaque remise à zéro.

---

## 7. Vue de déploiement

### 7.1 Environnements

| Environnement | Ressources | Différences de configuration | Dépendances externes | Charge |
| --- | --- | --- | --- | --- |
| Poste formateur | Python ≥ 3.11, CLI ≥ 1.28.0 | `config.local.toml` (hors Git) | Workspace Databricks AWS | 1 `preparer` par session |
| CI GitHub | pytest, `scan_depot.py` | aucun profil Databricks | aucune | à chaque push |
| Workspace | serverless, dossiers `/Users/<email>` | — | — | ~11 identités × 10 notebooks |

### 7.2 Unités de déploiement

| Unité | Empaquetage | Forme d'exécution | Montée en charge | Budget |
| --- | --- | --- | --- | --- |
| `outils/*.py` | fichiers du dépôt | processus CLI sur le poste | séquentiel | `preparer` + quelques minutes pour 110 imports |
| Notebooks apprenant | objets workspace `NOTEBOOK` SQL | ouverts dans l'UI, compute serverless de l'apprenant | 1 dossier par identité | ~10 objets de quelques Ko par identité |

### 7.3 Correspondance blocs / unités

| Bloc | Unité | Environnement | Remarque |
| --- | --- | --- | --- |
| Générateur | `outils/cahier.py` | poste, CI (tests) | pur |
| Dépôt des notebooks | `outils/preparer.py` | poste | profil formateur |
| Suppression | `outils/preparer.py`, `outils/nettoyer.py` | poste | profil formateur |
| Supports apprenant | `labs/`, `docs/tutorial/` | GitHub, workspace (via notebooks) | publics |
| Lane | `outils/lane.py` | poste | inchangée |

---

## 8. Concepts transverses

### 8.1 Sécurité et confidentialité

- **MUST** : aucune valeur réelle (slug, e-mail, hôte, id) n'est écrite dans un fichier du dépôt ; le notebook substitué n'existe que dans un répertoire temporaire puis dans le workspace.
- **MUST** : ne jamais élargir les droits de `/Workspace/formation` ; la garde `_verifier_dossier_ferme` reste inchangée.
- **MUST** : le droit posé sur `/Users/<email>/formation` vise l'apprenant seul, via `_acl(email, "CAN_MANAGE")` (utilisateur ou service principal selon `_principal`).
- **DON'T** : importer avec `--overwrite` sous `/Users/` en passage normal.

### 8.2 Gestion des erreurs

- **MUST** : seul le message `already exists` d'un import est toléré ; tout autre code passe par `_ok` et devient `Echec`. L'import appelle donc `executer_cmd` directement (comme `_dossiers_git`), pas `_cmd`.
- **MUST** : une étape mal formée lève `ErreurFormat` avant tout appel CLI.
- **SHOULD** : reprendre le modèle de `_dossiers_git` pour reconnaître `RESOURCE_DOES_NOT_EXIST` à la suppression.
- **DON'T** : ignorer un code de retour sans ligne de journal (l'exemple de `.bundle/l09-bundle`, `outils/preparer.py` `supprimer_objets`, n'est pas à reproduire).

### 8.3 Journalisation

- **MUST** : une ligne par notebook : « notebook Lxx-nom de <slug> créé » ou « … déjà présent (gardé) ».
- **MUST** : une ligne pour le droit posé et une pour la suppression du dossier (ou son absence).
- **DON'T** : journaliser le contenu du notebook ni l'e-mail en clair au-delà de ce que `journal` fait déjà (`sans_secret`).

### 8.4 Format des étapes (convention auteur)

- **MUST** : un bloc qui doit devenir cellule s'ouvre par ```` ```sql ```` exactement ; un bloc SQL à jouer ailleurs (SQL Editor en L02) s'ouvre par ```` ```sql editeur ````, reste dans le texte et garde la coloration GitHub.
- **MUST** : un seul jeton substitué, `<slug>`, écrit ``formation.`<slug>` `` dans les requêtes (accents graves toujours présents). Les autres `<…>` (`<vous>`, `<nom>`, `<à compléter>`…) sont des consignes et restent tels quels.
- **MUST** : une phrase qui contient `<slug>` reste juste après substitution (« Votre identifiant est `<slug>` », pas « `<slug>` est déjà remplacé »).
- **MUST** : un geste-objectif à écrire par l'apprenant porte `<à compléter>` dans le bloc, avec l'indice en commentaire SQL au-dessus.
- **SHOULD** : la phrase « Contrôle : … » reste la dernière ligne de l'étape, pour la lecture sur GitHub.
- **DON'T** : ajouter des balises HTML, des commentaires spéciaux ou un front-matter dans les étapes.

### 8.5 Tests

- **MUST** : test byte-à-byte de la cellule de contrôle pour les 10 labs ; test « aucun `<slug>` ni `<votre_schéma>` restant hors cellule de contrôle ».
- **MUST** : test que `preparer` importe sans `--overwrite`, tolère `already exists`, échoue sur tout autre code.
- **SHOULD** : vérification réelle : notebook L01, L03 et L11 du WU joués par job, puis contrôle par la lane → `OK`.

---

## 9. Décisions d'architecture

### ADR-001 : notebook généré depuis les étapes au moment de l'import

- **Statut** : Proposed
- **Contexte** : l'opérateur veut un notebook par lab ; les étapes `.md` sont la source lue sur GitHub et la base des négatifs ; le dépôt est public ; le slug n'est connu qu'à la préparation.
- **Décision** : `outils/cahier.py` génère le texte SQL source à partir de `etapes/*.md` et du contrôle, et `preparer` substitue `<slug>` juste avant l'import.
  - Écarté : notebooks `.ipynb` ou `.py` versionnés à la main par lab. Deux sources à garder en phase, et le slug resterait à remplacer par l'apprenant.
  - Écarté : un notebook par jour (option B). Run all bloqué par l'attente de L04, et l'unité ne correspond plus au lab prouvé.
- **Conséquences** :
  - Positive : une seule source par lab ; zéro remplacement manuel ; aucune valeur réelle versionnée.
  - Négative : la mise en forme d'un notebook est limitée à ce que le découpage Markdown sait produire (pas de widgets, pas de cellules masquées).

### ADR-002 : dépôt dans `/Users/<email>/formation`, sans écrasement

- **Statut** : Proposed
- **Contexte** : `/Workspace/formation` est en `CAN_READ` pour `users` (garde de sécurité) ; `CAN_READ` ne permet ni Run ni Clone ; l'apprenant doit pouvoir modifier ses cellules et garder son travail entre deux `preparer`.
- **Décision** : import dans `/Users/<email>/formation/<dossier du lab>`, sans `--overwrite` ; `already exists` vaut « gardé » ; `permissions update directories` donne `CAN_MANAGE` à l'apprenant sur ce dossier ; suppression par `nettoyer` et `--reinitialiser`.
  - Écarté : `CAN_RUN` pour `users` sur `/Workspace/formation`. Lancement possible, mais l'apprenant ne peut toujours pas modifier ses cellules (« à compléter » impossible).
  - Écarté : import avec `--overwrite` à chaque `preparer`. Un pull en cours de session effacerait le travail des apprenants.
- **Conséquences** :
  - Positive : régression L06/L07 corrigée ; travail préservé ; aucun droit élargi sur le dossier partagé.
  - Négative : un apprenant déjà servi garde une ancienne version après une correction d'étape, jusqu'à `--reinitialiser`.
  - Négative : un dossier `formation` créé par l'apprenant lui-même dans son Home serait supprimé par `nettoyer`.

### ADR-003 : le contrôle est recopié, la lane ne change pas

- **Statut** : Proposed
- **Contexte** : la preuve (vierge ROUGE, négatifs, corrigé VERT) repose sur `controles/01.*` joué par `lane.py` ; dupliquer le contrôle risque une divergence.
- **Décision** : la dernière cellule est la copie du fichier de contrôle ; un test pytest vérifie l'égalité à l'octet ; `lane.py` reste inchangée.
  - Écarté : la lane joue le notebook du WU comme corrigé. Prouve le chemin littéral, mais demande de jouer des cellules « à compléter » et double le temps de lane ; reporté.
- **Conséquences** :
  - Positive : la preuve existante couvre le contrôle que voit l'apprenant ; aucun risque de régression sur la lane.
  - Négative : les cellules pré-remplies du notebook ne sont prouvées que par la vérification réelle (§8.5), pas à chaque lane.

### ADR-004 : pédagogie mixte écrite dans l'étape même

- **Statut** : Accepted (décision opérateur du 2026-12-09)
- **Contexte** : un notebook tout pré-rempli donne `OK` sans réflexion ; tout « à compléter » ralentit un débutant.
- **Décision** : pré-rempli par défaut (L01, L03, L11 et les blocs de préparation) ; `<à compléter>` avec indice pour le geste-objectif (L04 : `REVOKE` ; L05 : prédicat de `f_region` ; L07 : la cause). L06 et L07 sont des gestes UI : le notebook les décrit en `%md`. Pas de balisage : l'auteur écrit le squelette dans le bloc ```` ```sql ````.
  - Écarté : un marqueur dédié (` ```sql a-completer `) que le générateur viderait. Deux versions d'un même bloc, et la version GitHub montrerait la solution.
- **Conséquences** :
  - Positive : la page GitHub et le notebook disent la même chose ; aucun nouveau format.
  - Négative : Run all s'arrête sur la cellule à compléter (voulu) ; la solution des gestes-objectifs n'est plus lisible dans l'étape, seulement dans `corriges/`.

### ADR-005 : pas de contrôles SQL publiés sous `/Workspace/formation`

- **Statut** : Proposed
- **Contexte** : le correcteur proposait d'étendre `outils/preparer.py:193` aux contrôles `sql` ; la doc Databricks montre que `CAN_READ` n'autorise pas Run.
- **Décision** : ne pas publier ; le contrôle est dans le notebook de l'apprenant (ADR-002, ADR-003). Les contrôles notebook déjà publiés pour la lane restent.
  - Écarté : publier quand même comme référence en lecture. Un objet que l'apprenant ne peut pas lancer l'induirait en erreur.
- **Conséquences** :
  - Positive : rien de plus dans le dossier partagé ; une seule voie pour l'apprenant.
  - Négative : la version de référence du contrôle n'est visible que sur GitHub, pas dans le workspace.

---

## 10. Exigences de qualité

| Scénario | Contexte | Stimulus | Réponse | Mesure | Priorité |
| --- | --- | --- | --- | --- | --- |
| Contrôle fidèle | pytest | génération des 10 labs | dernière cellule = fichier de contrôle | 10/10 égaux à l'octet | P0 |
| Dépôt propre | pre-push, CI | `scan_depot.py` | aucune valeur ITS | code 0 | P0 |
| Entrée facile | apprenant connecté | ouvrir L01 | 1re cellule exécutable | ≤ 4 actions ; 0 `<slug>` dans le notebook | P1 |
| Travail préservé | notebook modifié par l'apprenant | 2e `preparer` | notebook inchangé | 0 appel avec `--overwrite` sous `/Users/` (test) ; journal « gardé » | P1 |
| Preuve intacte | workspace réel | `lane.py --tous` | 10 labs | 10 VERT | P1 |
| Chemin apprenant réel | WU remis à neuf | job sur notebooks L01, L03, L11 du WU, puis contrôle par la lane | contrôle | `OK` sur les 3 | P1 |
| Contrôle L06/L07 lançable | WU, job L06 corrigé | exécution du notebook `L06` du WU | dernière cellule | run SUCCESS, sortie `OK` | P1 |

---

## 11. Risques et dette technique

### 11.1 Risques

| Risque | Déclencheur | Impact | Mitigation | Vérification | Responsable | Priorité |
| --- | --- | --- | --- | --- | --- | --- |
| L'apprenant ne peut pas modifier son notebook | Home créé par l'admin avant la 1re connexion, droits non hérités | Cellules « à compléter » bloquées | `CAN_MANAGE` posé explicitement sur `/Users/<email>/formation` (ADR-002) | Test `preparer` (appel `permissions update directories`) ; essai réel avec le WU | Formateur | P1 |
| Cellule `%python` refusée dans un notebook SQL serverless | contrôles L06/L07 | Contrôle illisible pour l'apprenant | Format `-- MAGIC %python` standard ; contrôle déjà joué en serverless par la lane | Run réel du notebook L06 du WU → `OK` (§10) | Formateur | P1 |
| Divergence notebook / contrôle prouvé | modification d'un contrôle | Faux `OK` | Copie générée, jamais éditée ; test à l'octet | pytest | Auteur de lab | P0 |
| Durée de `preparer` | ~110 imports séquentiels | Préparation plus longue | Accepté ; journal par notebook | Mesure à la vérification réelle | Formateur | P2 |
| Durée de la lane | chaque `reinitialiser` (≈ 40 sur `lane.py --tous` [estimé]) recrée les 10 notebooks du WU | Lane `--tous` plus longue (≈ 12 appels CLI par remise à neuf) | Accepté ; `lane.py` inchangée | Durée mesurée à la vérification réelle (Tâche 4) | Formateur | P2 |
| Contrôle modifiable par l'apprenant | `CAN_MANAGE` sur son dossier : il peut éditer la dernière cellule | `OK` affiché sans travail | Le `OK` du notebook est une aide à l'apprenant, pas une preuve ; la preuve reste la lane et les contrôles du dépôt | Aucune (accepté) | Formateur | P2 |
| Requêtes L11 lancées depuis le notebook | Query profile cherché dans Query History du warehouse | Étape 3 de L11 confuse | Étape réécrite : profil ouvert depuis la sortie de la cellule | Relecture par l'agent débutant | Formateur | P2 |

### 11.2 Dette technique

| Dette | Origine | Impact | Condition de remboursement | Raison du report |
| --- | --- | --- | --- | --- |
| Notebook non rafraîchi après correction d'étape | ADR-002 | Version ancienne chez un apprenant déjà servi | Quand une correction en cours de session devient fréquente : option `--rafraichir` | Préserver le travail prime |
| Cellules pré-remplies non prouvées par la lane | ADR-003 | Une coquille dans une cellule passe la lane | Quand la lane sait jouer un notebook comme corrigé (phase 2) | Coût de lane doublé |

---

## 12. Glossaire

| Terme | Sens | Synonyme / anglais | Où |
| --- | --- | --- | --- |
| Lane | Rejeu automatique d'un lab sous le WU : vierge, négatifs, corrigé | proof lane | §1.2, ADR-003 |
| WU | Identité non admin de test (« workspace user ») | — | §1.1, §10 |
| Slug | Identifiant de l'apprenant dérivé de son e-mail, nom de son schéma | — | §1.2, §8.4 |
| Notebook SQL source | Notebook Databricks au format texte, cellules séparées par `-- COMMAND ----------` | SOURCE format | §5.2 |
| `%md`, `%python` | Commandes magiques de cellule : Markdown, Python | magic commands | §5.2 |
| ACL | Liste de droits d'un objet du workspace (`CAN_READ`, `CAN_RUN`, `CAN_EDIT`, `CAN_MANAGE`) | access control list | §1.1, ADR-002 |
| Contrôle | Script du lab qui rend `OK` ou `KO : …` | check | §5.2 |
| Négatif | Script qui met le workspace dans un état faux connu ; le contrôle doit rendre KO | negative | ADR-003 |
| ITS | Organisation propriétaire du workspace ; ses valeurs ne vont pas dans le dépôt | — | §2 |
| CLI | Interface en ligne de commande `databricks` | command-line interface | §2 |
| UI | Interface web du workspace | user interface | §1.3 |
| MS Learn | Microsoft Learn, modèle « j'importe un notebook et je déroule » | — | §1.1 |
