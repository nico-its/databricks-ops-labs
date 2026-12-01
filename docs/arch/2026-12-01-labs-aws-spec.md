# Labs pratiques Databricks sur AWS pour le parcours Ops

> Statut du document : Draft
> Auteur : opérateur core team IA, agent Claude
> Date : 2026-12-01
> Portée : labs L01 à L12 (L13 en démonstration) du parcours « Databricks Ops, en 3 jours », version AWS
> Niveau : M
> Documents liés : `its/databricks/conception/niveau-2-aws-2026-11-25.md` (notes et décisions),
> `its/databricks/conception/socle-ops-8-items.md` (8 gestes), `its/databricks/parcours-databricks-ops.html`
> (page du parcours), dépôt modèle `peounimate/coreteam-ia/klastro-labs` (format de lab, lane, ADR-0001 et ADR-0002)

Ce document est destiné à être copié tel quel dans le dépôt public des labs. Il ne contient donc
aucun identifiant ITS : ni `account_id`, ni URL de workspace, ni adresse e-mail, ni nom de client.

## Historique des révisions

| Date | Résumé | Demande |
| --- | --- | --- |
| 2026-12-01 | Version initiale | Spec des labs AWS, après la revue des deux cours Academy par un agent |
| 2026-12-01 | Revue CEO : L10, L12 et démo L13 reportés en v2 ; apprenants sans SELECT sur `system.*`, vues `formation.commun.mon_audit` et `mes_requetes` filtrées sur `current_user()` ; collision de slug refusée | `/plan-ceo-review` |
| 2026-12-01 | Dépôt public sur GitHub `nico-its` (R1 levé) ; répartition ADR-005 revue pour respecter les dépendances L06 → L08 et l'ordre des cours | Décision opérateur |

## Liste de revue

- [ ] Ch. 1 : objectifs vérifiables, parties prenantes complètes
- [ ] Ch. 2 : chaque contrainte a sa colonne d'impact
- [ ] Ch. 3 : frontière nette, interfaces externes avec leurs exigences de qualité
- [ ] Ch. 4 : la stratégie couvre les objectifs de 1.4 et les contraintes du ch. 2
- [ ] Ch. 5 : au moins un schéma, emplacements renseignés au niveau 1
- [ ] Ch. 6 : chemin nominal et chemins d'exception
- [ ] Ch. 7 : correspondance briques → unités de déploiement complète
- [ ] Ch. 8 : au moins 3 concepts transverses, 3 règles chacun
- [ ] Ch. 9 : au moins 3 ADR, chacune avec une conséquence négative
- [ ] Ch. 10 : un scénario par objectif de qualité de 1.4
- [ ] Ch. 11 : chaque risque P0/P1 a un responsable et un moyen de vérification
- [ ] Ch. 12 : tous les sigles sont définis

---

## 1. Introduction et objectifs

### 1.1 Contexte et problème

Le parcours « Databricks Ops, en 3 jours » existe en deux variantes. La variante Azure s'appuie sur
six exercices Microsoft Learn joués sur un workspace lab. La variante AWS n'a **aucun lab** : ses
deux cours Academy (*Databricks Platform Administration* et *AWS Databricks Platform Architect*)
annoncent tous deux « Includes Labs: No ». Un apprenant AWS sort donc des trois jours avec des
badges, mais sans avoir rien manipulé.

ITS dispose désormais d'un workspace Databricks sur AWS. Il est en serverless uniquement, et la
connexion passe par la console du compte avec l'adresse ITS. Les apprenants y sont **workspace
users (WU)**, sans aucun droit IAM AWS. Le niveau 2 du parcours a été recentré sur AWS le
2026-11-25, car le lab Azure ne donne ni l'admin du compte ni l'admin Entra. Une revue des deux
cours, faite le 2026-12-01, a produit 13 labs candidats (notes, section « Labs AWS proposés »).
Il faut maintenant les rendre exécutables, prouvés et publiables dans un dépôt public.

L'enjeu de calendrier est simple : sans ces labs, la variante AWS reste purement théorique. Le
format de lab prouvé par une lane existe déjà dans `klastro-labs`, et il peut être repris.

### 1.2 Objectifs

- Écrire 12 labs (L01 à L12), chacun avec une consigne, un contrôle binaire que l'apprenant
  exécute seul, un corrigé et au moins un négatif.
- Prouver chaque lab par une lane rejouable sur le workspace AWS, sous une identité WU : tous les
  contrôles sont rouges sur un état vierge, verts avec le corrigé, et rouges avec chaque négatif
  déclaré.
- Fournir un script de préparation formateur, rejouable sans effet de bord, qui crée le catalogue,
  les schémas, les droits, les données et les jobs cassés d'une session, plus le script de
  nettoyage correspondant.
- Publier les sources dans un dépôt public dont un scan bloque toute valeur propre à ITS.
- Insérer les labs comme étapes « exercice » dans les jours AWS de la page du parcours.
- Mesurer le coût réel d'une session dans `system.billing.usage`.

### 1.3 Hors objectifs

- Tout geste IAM AWS côté apprenant : création de workspace, rôle cross-account, bucket S3,
  storage credential, VPC, PrivateLink, NCC, KMS. Ces sujets restent en démonstration ou en
  lecture.
- Le compute classique : cluster policies, pools, choix du runtime, Spark UI.
- Les labs de la variante Azure, qui restent ceux de Microsoft Learn.
- Le niveau 2 complet (les 8 gestes en contrôle « sans aide » sur un environnement neutre). Ces
  labs en couvrent une partie, sans s'y substituer.
- Une plateforme de lab hébergée (Klastro, Coder) : l'apprenant travaille dans le workspace réel.

### 1.4 Objectifs de qualité

| Priorité | Objectif de qualité | Scénario vérifiable |
| --- | --- | --- |
| P0 | Labs prouvés | Avant chaque session, la lane passe sur les 12 labs : 100 % des contrôles rouges sur un état vierge, 100 % verts avec le corrigé, chaque négatif rouge sur les contrôles qu'il déclare |
| P0 | Confidentialité du dépôt public | 0 occurrence, sur la branche par défaut, d'un UUID de compte, d'un hôte `*.cloud.databricks.com`, d'une adresse `@itsgroup.com` ou d'un jeton : le scan bloque le push |
| P1 | Droits minimaux | Chaque lab passe sous une identité WU qui n'a que les droits listés dans son `lab.toml`, sans admin du workspace |
| P1 | Coût maîtrisé | Compute d'un apprenant sur les 12 labs : 5 $ au plus en prix public, mesuré dans `system.billing.usage` |
| P1 | Autonomie de l'apprenant | Un pair non-auteur fait L01 à L05 sans intervention, en 3 h au plus, et chaque contrôle tient en une requête ou une commande |

### 1.5 Parties prenantes

| Partie prenante | Préoccupation | Ce qu'elle attend du document |
| --- | --- | --- |
| Apprenant Ops (WU) | Faire chaque lab seul et savoir s'il a réussi | La liste des labs, les droits nécessaires, la forme du contrôle |
| Formateur ou référent | Préparer une session, la nettoyer, maîtriser le coût | Les scripts de préparation et de nettoyage, les droits à poser, le budget |
| Opérateur core team IA (auteur) | Écrire, prouver et publier les labs | Le format, la lane, les règles du dépôt public |
| Admin du compte Databricks | Activer les system tables, créer les identités et le warehouse | La liste exacte de ce qu'il doit activer ou créer |
| Responsable sécurité ITS | Aucune fuite dans un dépôt public | Les règles de confidentialité et le scan |

---

## 2. Contraintes d'architecture

| Type | Contrainte | Impact |
| --- | --- | --- |
| Environnement | Workspace Databricks sur AWS, **serverless uniquement** | Pas de cluster à piloter : les labs utilisent des notebooks serverless, des jobs serverless et un SQL warehouse serverless. Les gestes liés au cluster (policy, runtime, Spark UI) sortent du périmètre (ADR-002) |
| Organisation | Apprenants **workspace users**, sans IAM AWS | Tout objet privilégié (catalogue, warehouse, grants sur `system`, SP) est créé par la préparation formateur. La lane doit tourner sous une identité WU pour ne pas produire de faux verts (ADR-002, §5.2) |
| Conformité | Dépôt **public**, sans donnée sensible | Les valeurs propres à ITS sont en configuration locale ignorée par Git, et un scan bloque le push (ADR-003, §8.1) |
| Organisation | Le groupe GitLab `peounimate` est **privé** (constaté le 2026-12-01) ; le dépôt public est créé sous le compte GitHub `nico-its` | CI en GitHub Actions (`.github/workflows/`), pas en GitLab CI (ADR-003) |
| Ressource | Coût réel sur une facture ITS, et warehouse serverless facturé à la seconde | Le warehouse est fourni par le formateur avec un auto-stop court. Le nettoyage supprime les jobs planifiés. L12 mesure le coût (§8.3) |
| Environnement | Connexion par la console du compte avec l'adresse ITS. À la première connexion, il faut parfois redemander le code | `not-architecture-shaping` : c'est un prérequis déjà écrit dans la page du parcours |
| Convention | Format de lab, lane et filtre de secrets déjà écrits dans `klastro-labs` (Python stdlib) | Même arborescence et même invariant rouge/vert, outillage en Python stdlib plus la CLI `databricks` (ADR-001, ADR-004) |
| Processus | Routage core team : spec → plan → revues → exécution TDD → e2e → revue → `/cso` → ADR → ship | Les outils (lane, préparation, scan) ont des tests unitaires. Le dépôt reçoit ses propres ADR dans `docs/adrs/` |
| Ressource | 3 jours AWS déjà chargés de 2 h, 6,5 h et 6,5 h de cours | 8 h 45 de labs ne tiennent pas en entier : certains labs passent en « pour aller plus loin » (ADR-005) |

---

## 3. Contexte et périmètre

### 3.1 Frontière du système

Le système est le **dépôt des labs** et son outillage. Il fournit les consignes, les contrôles,
les corrigés, les négatifs, la préparation et le nettoyage d'une session, la lane de preuve et le
scan de confidentialité. Il ne fournit ni le workspace, ni les identités, ni l'activation des
system tables, ni le contenu des cours.

Éléments de frontière :
- **Entrées** : la configuration locale du formateur (hôte, profil CLI, liste des apprenants, nom du catalogue) et l'état du workspace.
- **Sorties** : les objets d'une session dans le workspace, un rapport de lane JSON filtré, les pages de consigne publiques.
- **Hors système** : le compte Databricks, AWS, l'Academy, la page privée du parcours (elle ne fait qu'y pointer).

### 3.2 Acteurs externes et interfaces

| Objet externe | Type | Entrée | Sortie | Interface ou canal | Exigence de qualité |
| --- | --- | --- | --- | --- | --- |
| Workspace Databricks AWS | Service | Requêtes SQL, définitions de jobs, bundles | Résultats, états de run, objets UC | CLI `databricks` (REST : `/api/2.0/sql/statements`, `/api/2.2/jobs/*`, `bundle`), profil OAuth | Lane : un appel ≤ 180 s, sinon échec explicite |
| SQL warehouse serverless | Service | Requêtes des labs et des contrôles | Lignes de résultat, query profile | Statement Execution API, avec l'id du warehouse en configuration locale | Auto-stop ≤ 10 min |
| System tables (`system.access`, `system.lakeflow`, `system.billing`) | Stockage | `SELECT` filtré | Événements d'audit, runs, usage | SQL | Activées par l'admin du compte. Latence de l'audit : jusqu'à plusieurs heures (R3) |
| Apprenant (WU) | Utilisateur | Gestes des étapes | Objets dans son schéma, résultat de son contrôle | UI du workspace, CLI sur son poste (L08, L09) | Contrôle exécutable seul, en une requête ou une commande |
| Formateur | Utilisateur | Configuration locale, commandes `preparer` et `nettoyer` | Session prête ou nettoyée | Shell : `python3 outils/preparer.py`, `outils/nettoyer.py` | Rejouable : un second passage ne change rien |
| Identité de test WU | Service | Jeton OAuth M2M | Exécution de la lane sous droits WU | Profil CLI dédié | Mêmes droits qu'un apprenant, ni plus ni moins |
| Dépôt Git public | Fichier | Push des sources | Pages publiques | Git, GitHub `nico-its/<nom à fixer au plan>` | 0 valeur ITS (§1.4) |
| Dépôt Git de test pour L08 | Système | Clone, commit, push par l'apprenant | Historique visible | HTTPS, dépôt public dédié, en lecture seule pour le partage | Sans jeton commité |
| Page du parcours (artefact privé) | Fichier | Liens vers les consignes | Étapes « exercice » dans les jours AWS | HTML, `its/databricks/parcours-databricks-ops.html` | Lien de connexion avec `account_id` seulement ici |

Matrice des droits :

| Identité | Droits |
| --- | --- |
| Apprenant et identité de test WU | `USE CATALOG` sur le catalogue de session, `CREATE SCHEMA` (ou schéma pré-créé et `ALL PRIVILEGES` dessus), `SELECT` sur `system.access`, `system.lakeflow` et `system.billing`, `CAN USE` sur le warehouse, `CAN MANAGE RUN` sur son job cassé (L07), création de jobs |
| Formateur | Admin du workspace, propriétaire du catalogue de session, `MANAGE` sur les schémas `system.*` |
| Admin du compte | Activation des system tables, création de l'identité de test et du SP de L13 |

### 3.3 Dans le périmètre

- Les labs L01 à L12, chacun avec sa consigne, son contrôle, son corrigé et ses négatifs.
- La préparation et le nettoyage d'une session pour N apprenants.
- La lane de preuve sous identité WU, avec son rapport filtré.
- Le scan de confidentialité et la configuration locale d'exemple.
- L'insertion des labs dans les jours AWS de la page du parcours.
- Le script de démonstration formateur de L13 (SP en run-as).

### 3.4 Hors périmètre

- Les gestes IAM et réseau AWS, et la création du workspace (aligné avec 1.3).
- Le compute classique (aligné avec 1.3).
- Les labs Azure.
- Le suivi des badges Academy.

---

## 4. Stratégie de solution

| Objectif ou contrainte | Stratégie | Où |
| --- | --- | --- |
| P0 Labs prouvés | Reprendre le format de `klastro-labs` (sources versionnées, corrigés, négatifs déclarés) et sa lane : l'invariant rouge/vert/négatif est vérifié sur le vrai workspace, pas seulement relu | §5.2, §6.1, ADR-001 |
| P0 Confidentialité | Séparer le code public de la configuration locale ignorée. Scan par motifs en pre-push et en CI. Rapports filtrés avant écriture | §8.1, ADR-003 |
| P1 Droits minimaux | Lane sous une identité de test WU. Chaque `lab.toml` déclare ses droits, et la préparation n'accorde que ceux-là | §5.2, §6.2, ADR-002 |
| P1 Coût | Warehouse fourni avec auto-stop. Nettoyage systématique des jobs et des schémas. Mesure par L12 et par la lane | §6.3, §8.3 |
| P1 Autonomie | Un contrôle par lab, sous forme de requête SQL ou de commande CLI qui affiche `OK` ou `KO` avec la raison. Test par un pair (scénario Q5) | §5.1, §10 |
| Serverless uniquement | Labs limités aux notebooks, jobs et warehouse serverless. L10 remplace la montée de runtime par la version d'environnement | ADR-002 |
| Apprenants WU, sans IAM | Préparation formateur, gestes privilégiés en démonstration | §5.1, ADR-002 |
| Dépôt public | Voir P0 Confidentialité | ADR-003 |
| Groupe GitLab privé | Dépôt public sur GitHub `nico-its`, CI GitHub Actions | ADR-003 |
| Coût réel sur facture | Voir P1 Coût | §8.3 |
| Format `klastro-labs`, Python stdlib | Outillage stdlib plus la CLI `databricks` | ADR-004 |
| Routage core team | Tests unitaires de l'outillage, ADR dans le dépôt | §8.4 |
| 3 jours déjà chargés | Labs du tronc dans les jours, labs complémentaires en « pour aller plus loin » | ADR-005 |

---

## 5. Vue des briques

### 5.1 Niveau 1 : le système entier

```mermaid
flowchart LR
  CFG[Configuration locale<br/>ignorée par Git] --> PREP[Préparation et nettoyage]
  LABS[Contenu des labs<br/>labs/LNN-*] --> LANE[Lane de preuve]
  LABS --> PREP
  PREP -->|CLI databricks| WS[(Workspace AWS<br/>serverless)]
  LANE -->|CLI databricks, identité WU| WS
  LANE --> RAP[Rapports filtrés]
  SCAN[Garde-fous du dépôt public] --> LABS
  SCAN --> RAP
  LABS -->|liens| PAGE[Page du parcours<br/>artefact privé]
```

| Nom | Responsabilité | Interface externe | Dépendances | Exigence de qualité | Emplacement | Risque |
| --- | --- | --- | --- | --- | --- | --- |
| Contenu des labs | Consigne, contrôle, corrigé, négatifs et droits de chaque lab L01 à L12. **Ne contient pas** les gestes IAM ni le compute classique (ADR-002). L13 n'est qu'un script de démonstration | Fichiers Markdown, SQL et shell, `lab.toml` | Aucune à l'écriture | Un contrôle par lab, affichant `OK` ou `KO` | `labs/LNN-<nom>/` (`lab.toml`, `etapes/NN-<nom>.md`, `controles/NN.sql` ou `.sh`, `corriges/NN.*`, `negatifs/NN-<nom>.*`), `demos/L13-run-as/` | Contrôle qui passe pour une mauvaise raison |
| Préparation et nettoyage | Crée et détruit les objets d'une session : catalogue, schémas, grants, données, job cassé de L07, notebooks fournis | `python3 outils/preparer.py --session <nom>`, `outils/nettoyer.py --session <nom>` | CLI `databricks`, configuration locale | Rejouable sans effet de bord, nettoyage complet | `outils/preparer.py`, `outils/nettoyer.py`, `preparation/` (SQL et données) | Oubli de nettoyage, donc coût |
| Lane de preuve | Prouve l'invariant de chaque lab sous identité WU, écrit un rapport | `python3 outils/lane.py labs/LNN-<nom>`, ou `--tous` | CLI `databricks`, préparation, filtre | ≤ 15 min pour les 12 labs | `outils/lane.py`, `rapports/` | Faux vert si l'identité est trop privilégiée |
| Garde-fous du dépôt public | Bloquent toute valeur ITS dans les sources et les rapports | Hook `pre-push`, job CI, fonction `sans_secret()` | Python stdlib | 0 fuite sur la branche par défaut | `outils/sans_secret.py` (repris de `sans_mot_de_passe`, ADR-0002 de `klastro-labs`), `outils/scan_depot.py`, `.githooks/pre-push`, `.github/workflows/ci.yml`, `.gitignore`, `config.exemple.toml` | Motif manquant |
| Insertion au parcours | Étapes « exercice » dans les jours AWS, avec un lien vers chaque consigne publique | HTML | Contenu des labs publié | Lien valide pour chaque lab | `its/databricks/parcours-databricks-ops.html` (dépôt privé `ia`) | Lien cassé après un renommage |

### 5.2 Niveau 2 : la lane de preuve

```mermaid
flowchart TB
  L[lane.py] --> C[charger_lab<br/>lit lab.toml]
  C --> P[preparer_bac<br/>schéma vierge de l'identité WU]
  P --> V[jouer_controles<br/>tous doivent être KO]
  V --> N[pour chaque négatif :<br/>appliquer puis contrôles déclarés KO]
  N --> K[appliquer corrigé NN<br/>contrôle NN OK, NN+1 KO]
  K --> R[ecrire_rapport<br/>via sans_secret]
  R --> X[nettoyer_bac]
```

| Nom | Responsabilité | Interface | Dépendance | Exigence | Emplacement | Risque |
| --- | --- | --- | --- | --- | --- | --- |
| `charger_lab` | Valider `lab.toml` (champs requis, fichiers présents, négatifs déclarés). Un négatif sans déclaration est refusé avant tout appel | Fonction | stdlib `tomllib` | Erreur explicite, code 7 | `outils/lane.py` | — |
| `executer` | Lancer une requête SQL ou une commande sous le profil WU, avec un délai de 180 s | Fonction | CLI `databricks` | Délai dépassé = échec, jamais succès | `outils/lane.py` | Latence du warehouse au démarrage |
| `preparer_bac` / `nettoyer_bac` | Schéma `lane_<horodatage>` dédié à un passage | Fonction | Préparation | Isolé des apprenants | `outils/lane.py` | Schéma orphelin si la lane plante |
| `ecrire_rapport` | Rapport JSON : lab, contrôles, verdicts, durées, empreinte des sources | Fonction | `sans_secret` | Aucune valeur de configuration en clair | `outils/lane.py`, `rapports/` | — |

---

## 6. Vue d'exécution

### 6.1 Chemin nominal : préparer une session puis prouver un lab

```mermaid
sequenceDiagram
  participant F as Formateur
  participant P as preparer.py
  participant L as lane.py
  participant W as Workspace AWS
  F->>P: --session S (config locale : hôte, profil, apprenants)
  P->>W: CREATE CATALOG/SCHEMA, GRANT, données, job cassé (CLI)
  W-->>P: objets créés (ou déjà présents : rien à faire)
  P-->>F: [prep] résumé : N schémas, M grants
  F->>L: labs/L04-grants-audit
  L->>W: schéma lane_<ts>, contrôles 01..n (profil WU)
  W-->>L: KO partout (attendu)
  L->>W: négatif 01-grant-mauvais-groupe puis contrôle 01
  W-->>L: KO (attendu)
  L->>W: corrigé 01 puis contrôles 01 et 02
  W-->>L: 01 OK, 02 KO (attendu)
  L->>L: rapport JSON filtré dans rapports/
  L->>W: DROP SCHEMA lane_<ts> CASCADE
  L-->>F: [lane] L04 VERT (n contrôles, durée)
```

### 6.2 Chemins d'exception

| Cas | Catégorie | Traitement |
| --- | --- | --- |
| Le contrôle passe en vert sur l'état vierge | Échec de validation | Lane rouge, code 1, contrôle nommé dans le rapport : le contrôle est trop faible |
| L'identité WU reçoit `PERMISSION_DENIED` sur un geste du corrigé | Échec de droits | Lane rouge, code 4, droit manquant nommé. On corrige le `lab.toml` et la préparation, jamais l'identité |
| La system table est absente ou vide (`TABLE_OR_VIEW_NOT_FOUND`) | Dépendance en échec | Lane rouge, code 5, message « system tables à activer par l'admin du compte » |
| L'événement d'audit n'est pas encore visible (L04) | Délai | Le contrôle L04 cherche aussi l'événement de la veille. Sans aucun événement : KO avec « audit non visible, latence » |
| Le warehouse démarre lentement ou dépasse 180 s | Délai | Une seule relance, puis échec, code 3. Jamais de succès par défaut |
| La lane plante au milieu | Interruption | `nettoyer_bac` en `finally`. `nettoyer.py --orphelins` supprime les `lane_*` de plus de 24 h |
| Un motif secret apparaît dans un rapport ou dans le diff poussé | Données | `sans_secret` masque `***`. Le scan bloque le push, code 6 |

### 6.3 Démarrage, arrêt, reprise

- **Avant la session** : `preparer.py` (rejouable), puis `lane.py --tous` sur l'identité WU, et la session n'ouvre que si tout est vert.
- **Après la session** : `nettoyer.py --session S` supprime les jobs (L06, L07, L09), met en pause les planifications et supprime les schémas des apprenants. Le warehouse reste, en auto-stop.
- **Publication** : après une lane verte, la page du parcours reçoit ou met à jour l'étape « exercice » de chaque lab, avec un lien vers sa consigne publique. Un lab renommé est corrigé dans la page à la même MR (scénario Q1).
- **Reprise** : la préparation et le nettoyage sont rejouables. Un second passage n'écrit rien et le signale.

---

## 7. Vue de déploiement

### 7.1 Environnements

| Environnement | Ressources | Différences de configuration | Dépendances externes | Trafic |
| --- | --- | --- | --- | --- |
| Poste de l'auteur | Python 3.11+, CLI `databricks`, Git | `config.local.toml` (ignoré) | Workspace AWS | Lane à la demande |
| CI du dépôt public | GitHub Actions, runner hébergé, sans secret | Aucune configuration Databricks | Aucune | Chaque push : tests unitaires et scan |
| Workspace AWS de formation | Serverless, warehouse 2X-Small fourni | Catalogue par session | System tables, compte Databricks | ≤ 10 apprenants simultanés |
| Poste de l'apprenant | Navigateur. CLI pour L08 et L09 | Profil OAuth U2M personnel | Workspace, dépôt de test L08 | — |

### 7.2 Unités de déploiement

| Unité | Empaquetage | Forme d'exécution | Montée en charge | Budget |
| --- | --- | --- | --- | --- |
| Dépôt des labs | Dépôt Git public | Fichiers lus par l'apprenant | — | — |
| Outils formateur | Scripts Python stdlib | Processus local | Un formateur | ≤ 15 min pour la lane complète |
| Objets de session | Catalogue, schémas, jobs, données | Objets Databricks | Un schéma par apprenant | ≤ 5 $ de compute par apprenant, ≤ 1 Go de données par session |
| Étapes « exercice » | HTML de la page privée | Artefact | — | — |

### 7.3 Correspondance briques → unités

| Brique | Unité | Environnement | Remarque |
| --- | --- | --- | --- |
| Contenu des labs | Dépôt des labs, objets de session | Dépôt public, workspace | Les données et notebooks fournis sont poussés par la préparation |
| Préparation et nettoyage | Outils formateur | Poste de l'auteur | Profil admin du workspace |
| Lane de preuve | Outils formateur | Poste de l'auteur | Profil WU de test, jamais en CI (ADR-003) |
| Garde-fous du dépôt public | Dépôt des labs, CI | CI et poste | Hook `pre-push` activé par `git config core.hooksPath .githooks` |
| Insertion au parcours | Étapes « exercice » | Page privée | Dépôt privé `ia` |

---

## 8. Concepts transverses

### 8.1 Confidentialité du dépôt public

- **MUST** : toute valeur propre à ITS (hôte, `account_id`, id du warehouse, e-mails, noms des apprenants) vit dans `config.local.toml`, ignoré par Git. Le dépôt ne contient que `config.exemple.toml`, avec des valeurs fictives.
- **MUST** : `scan_depot.py` tourne en `pre-push` et en CI. Il bloque sur : UUID en contexte `account`, hôte `*.cloud.databricks.com`, `@itsgroup.com`, jetons `dapi*` et `dose*`, motifs de `sans_secret`.
- **MUST** : les rapports de lane passent par `sans_secret()` avant écriture. Un rapport commité n'est jamais édité à la main.
- **SHOULD** : les consignes désignent les objets par des variables (`<votre_schema>`), jamais par un nom réel.
- **DON'T** : copier dans ce dépôt la page du parcours ou le lien de connexion du compte.

### 8.2 Journalisation

Niveau **unique**, comme `klastro-labs` : l'outillage fait quelques centaines de lignes, s'exécute
à la main et produit un rapport structuré. Plusieurs niveaux de log n'apporteraient rien.

- **MUST** : chaque outil écrit sur stderr des lignes `[lane|prep|net] HH:MM:SSZ message`, une par appel au workspace et une par verdict.
- **MUST** : chaque message passe par `sans_secret()` avant affichage.
- **MUST** : aucun chemin silencieux. Chaque sortie non nulle annonce son code (1 contrôle, 3 délai, 4 droits, 5 dépendance, 6 secret, 7 format) et sa raison sur une ligne.
- **SHOULD** : le rapport JSON reprend les mêmes verdicts, pour être lu sans le journal.
- **DON'T** : journaliser la sortie brute de la CLI ou des requêtes sans filtre.

### 8.3 Coût et nettoyage

- **MUST** : le warehouse est créé par le formateur avec un auto-stop ≤ 10 min. Les apprenants n'ont que `CAN USE`.
- **MUST** : les jobs planifiés des labs sont créés en pause, ou mis en pause par le contrôle. `nettoyer.py` les supprime.
- **MUST** : le jeu de données de L11 est généré par la préparation (≤ 1 Go), jamais commité.
- **SHOULD** : la lane relève, en fin de passage, les DBU consommés par son schéma dans `system.billing.usage`, quand la latence le permet.
- **DON'T** : un lab qui laisse tourner quoi que ce soit après son contrôle.

### 8.4 Tests

- **MUST** : TDD sur l'outillage (`tests/`, `python3 -m pytest`), avec un faux workspace qui simule la CLI `databricks`, sur le modèle de `faux_klastro.py`.
- **MUST** : chaque lab a au moins un négatif déclaré, avec les contrôles qu'il doit faire échouer.
- **MUST** : la preuve e2e est la lane réelle sous identité WU. Son rapport vert est exigé avant la fusion d'un lab.
- **SHOULD** : un pair non-auteur joue L01 à L05 avant la première session (scénario Q5).
- **DON'T** : marquer un lab livré sur une simple relecture.

### 8.5 Format d'un lab

- **MUST** : `lab.toml` déclare `id`, `titre`, `jour` (J1, J2, J3 ou « plus loin »), `duree`, `droits` (liste), `controles` et `negatifs` (avec les contrôles visés).
- **MUST** : le contrôle affiche exactement `OK` ou `KO : <raison>` sur sa première ligne.
- **SHOULD** : consigne ≤ 1 page, en français. Les termes de l'interface restent en anglais.
- **DON'T** : un contrôle qui modifie l'état.

---

## 9. Décisions d'architecture

### ADR-001 : sources versionnées et lane de preuve, sur le modèle de `klastro-labs`

- **Statut** : Proposed
- **Contexte** : les labs sont joués sans formateur. Un contrôle faux laisse l'apprenant croire à une réussite. Le format éprouvé dans `klastro-labs` (ADR-0001) prouve un invariant rouge/vert/négatif, mais il cible Klastro. Ici, la cible est un workspace réel, partagé et facturé.
- **Décision** : chaque lab est un dossier versionné (`lab.toml`, `etapes/`, `controles/`, `corriges/`, `negatifs/`). La lane prouve l'invariant sur le workspace AWS avant chaque session et avant chaque fusion.
  - Alternative rejetée A : des pages de consigne seules, à la manière de MS Learn. Rejetée, car aucune preuve que le contrôle distingue le bon geste du mauvais.
  - Alternative rejetée B : une plateforme de lab hébergée (Klastro). Rejetée, car le geste Ops se fait dans le vrai workspace, avec ses droits.
- **Conséquences** :
  - Positives : contrôles prouvés, même discipline que les autres labs du pôle, format déjà documenté.
  - Négatives : il faut écrire et maintenir un négatif par lab, et chaque passage de lane consomme un peu de compute.

### ADR-002 : serverless uniquement, apprenants WU, gestes privilégiés en démonstration

- **Statut** : Accepted (décisions opérateur du 2026-11-25 et du 2026-12-01)
- **Contexte** : le workspace AWS est serverless. Les apprenants sont WU, sans IAM. La moitié du cours *AWS Platform Architect* porte sur IAM, S3, le réseau et KMS.
- **Décision** : les labs n'utilisent que des notebooks, jobs et warehouse serverless, sous les droits WU. Workspace, IAM, S3, storage credential, NCC, KMS, SCIM et SP (L13) sont montrés par le formateur. L10 porte sur la version d'environnement serverless (la v1 arrive en fin de support le 2027-03-12).
  - Alternative rejetée A : apprenants admins du workspace. Rejetée par l'opérateur, car il faut des droits limités.
  - Alternative rejetée B : compute classique pour les items runtime et Spark UI. Rejetée, car hors du choix serverless, et le coût fixe du NAT et d'EC2 revient.
- **Conséquences** :
  - Positives : coût fixe nul, aucun risque IAM, labs proches des droits réels d'un Ops chez un client.
  - Négatives : la partie AWS du cours n'est pas pratiquée. L'item 4 du socle (infra) reste en démonstration.

### ADR-003 : dépôt public, configuration locale, scan bloquant, lane jamais en CI

- **Statut** : Accepted (dépôt public GitHub `nico-its`, décision opérateur du 2026-12-01)
- **Contexte** : l'opérateur veut un dépôt public. Le groupe `peounimate` est privé, donc un projet public ne peut pas y vivre : le dépôt est créé sous le compte GitHub `nico-its`. Une fuite dans un dépôt public est définitive, puisque l'historique la conserve.
- **Décision** : le dépôt est public. Toute valeur ITS est en configuration locale ignorée. Un scan tourne en `pre-push` et en CI. La lane, qui a besoin d'un jeton, ne tourne que sur le poste de l'auteur.
  - Alternative rejetée A : dépôt privé et export périodique vers un miroir public. Rejetée, car deux sources de vérité et un export à oublier.
  - Alternative rejetée B : lane en CI avec un jeton en variable masquée. Rejetée, car un jeton de workspace exposé à un pipeline public, pour un gain faible (la lane tourne avant les sessions).
- **Conséquences** :
  - Positives : réutilisable hors ITS, aucun secret dans le pipeline.
  - Négatives : aucune preuve automatique à chaque push. Le rapport de lane doit être joint à la MR à la main.
  - Neutre : le dépôt sort de l'écosystème GitLab du pôle ; ses MR deviennent des PR GitHub.

### ADR-004 : outillage en Python stdlib plus la CLI `databricks`

- **Statut** : Proposed
- **Contexte** : `klastro-labs` est en Python stdlib, et les formateurs installent déjà la CLI pour L08 et L09. Un SDK ajoute une dépendance à épingler dans un dépôt public.
- **Décision** : les outils appellent la CLI `databricks` par `subprocess` (`api post /api/2.0/sql/statements`, `jobs`, `bundle`) et ne parsent que du JSON.
  - Alternative rejetée A : `databricks-sdk` pour Python. Rejetée, car c'est une dépendance hors stdlib et un environnement virtuel à maintenir pour les formateurs.
  - Alternative rejetée B : Terraform (provider `databricks`) pour la préparation. Rejetée, car il faut un état Terraform à garder hors du dépôt public, pour un gain faible sur des objets de session éphémères.
- **Conséquences** :
  - Positives : aucune dépendance Python, même outil pour le formateur et l'apprenant.
  - Négatives : la sortie de la CLI peut changer d'une version à l'autre, d'où une version minimale épinglée et vérifiée au lancement.

### ADR-005 : répartition des labs dans les 3 jours AWS

- **Statut** : Proposed, à valider par l'opérateur
- **Contexte** : les jours AWS font 2 h, 6,5 h et 6,5 h de cours. Les 12 labs font environ 8 h 30. Les labs doivent s'insérer dans les 3 jours, choix de l'opérateur du 2026-12-01.
- **Décision** : durées de cours reprises de la page du parcours (J1 ~2 h, J2 ~6,5 h, J3 ~6,5 h). L06 précède L08 (son contrôle liste le job de L06) ; L08 et L09 suivent le cours qui traite Git folders, CLI et bundles (J2).
  - J1 (Fondamentaux, ~2 h) : L01, L02, L03, L04, L05, L06, L11. Environ 4 h 15 de labs, journée ~6 h 15. Remplace le temps « combler les pré-requis AWS » prévu par la page.
  - J2 (Administration, ~6,5 h) : L08, L09. Environ 1 h 45 de labs, journée ~8 h 15.
  - J3 (AWS, ~6,5 h) : L07. Environ 45 min de lab, journée ~7 h 15.
  - « Pour aller plus loin » : L10, L12, et la démonstration L13.
  - Alternative rejetée A : un quatrième jour. Rejetée, car le format « 3 jours » est déjà communiqué.
  - Alternative rejetée B : tous les labs dans les jours. Rejetée, car J2 et J3 dépasseraient 9 h.
- **Conséquences** :
  - Positives : le tronc (accès, jobs, incident, automatisation) est pratiqué dans les 3 jours.
  - Négatives : J2 dépasse 8 h ; J1 n'a plus de temps pour combler les pré-requis AWS (IAM, S3, VPC). La montée de version (L10) et le coût (L12) deviennent facultatifs.

---

## 10. Exigences de qualité

| Scénario | Contexte | Stimulus | Réponse | Mesure | Priorité |
| --- | --- | --- | --- | --- | --- |
| Q1 Lab prouvé | Lab modifié avant une session | `lane.py --tous` sous identité WU | Rouge sur vierge, vert avec corrigé, négatifs rouges | 12/12 labs verts. Tout contrôle vert sur vierge = lane rouge | P0 |
| Q2 Fuite bloquée | L'auteur commite un `account_id` ou un hôte de workspace | `git push` | `pre-push`, puis la CI, refusent, avec le fichier et la ligne | 0 occurrence sur la branche par défaut, vérifiée par le scan à chaque push | P0 |
| Q3 Droits minimaux | Identité WU avec les seuls droits de `lab.toml` | Lane d'un lab dont le corrigé exige un droit non déclaré | Lane rouge, code 4, droit nommé | 0 lab vert sous un profil admin seulement | P1 |
| Q4 Coût | Session de 10 apprenants, 12 labs | Fin de session puis `nettoyer.py` | Aucun job planifié actif, warehouse en auto-stop | ≤ 5 $ de compute par apprenant dans `system.billing.usage`. 0 job actif après nettoyage | P1 |
| Q5 Autonomie | Pair non-auteur, sans aide | Joue L01 à L05 | Chaque contrôle donne `OK` ou une raison exploitable | 5/5 OK en ≤ 3 h, 0 intervention | P1 |
| Q6 Préparation rejouable | Session déjà préparée | Second `preparer.py` | Aucun changement, signalé | 0 objet modifié au second passage | P2 |

---

## 11. Risques et dette technique

### 11.1 Risques

| Risque | Déclencheur | Impact | Atténuation | Vérification | Responsable | Priorité |
| --- | --- | --- | --- | --- | --- | --- |
| R1 Dépôt créé privé par erreur, ou rendu public avant le scan | Création du dépôt GitHub `nico-its` | Labs invisibles, ou fuite au premier push | Créer le dépôt avec le scan et `.gitignore` dans le premier commit, puis passer en public | `gh repo view --json visibility` ; scan vert sur le premier commit | Opérateur core team IA | P1 |
| R2 Fuite d'une valeur ITS | Copier-coller depuis la page du parcours ou un rapport | Exposition permanente dans l'historique public | Configuration locale, scan pre-push et CI, filtre sur les rapports | Q2. Test du scan avec un faux `account_id` | Opérateur core team IA | P0 |
| R3 System tables non activées ou en retard | Admin du compte non sollicité. Audit visible plusieurs heures après | L04, L07 et L12 impossibles ou rouges | Demande à l'admin avant le plan. Contrôle L04 tolérant à la veille | Lane, code 5. Requête `max(event_time)` à la préparation | Admin du compte Databricks (TODO : nommer) | P1 |
| R4 Faux vert dû à une identité trop privilégiée | Lane lancée avec le profil formateur | Lab infaisable pour un vrai WU | Profil WU distinct imposé par `lane.py` (refus si l'identité est admin) | Q3 | Opérateur core team IA | P1 |
| R5 Journées surchargées | ADR-005 | Fatigue, labs bâclés | L10 et L12 en facultatif. Mesure des durées réelles lors de Q5 | Durées relevées sur la première session | Référent du parcours | P1 |
| R6 Changement de nom ou de sortie de la CLI (bundles renommés « Declarative Automation Bundles ») | Mise à jour de la CLI | Lane ou L09 cassés | Version minimale épinglée, vérifiée au lancement | Lane | Opérateur core team IA | P2 |
| R7 Assistant ou notifications e-mail désactivés sur le compte ITS | Paramètres du compte | L01 (Assistant) et L06 (alerte) partiels | Vérifier au premier passage, sinon étape facultative | Lane L01 et L06 | Formateur | P2 |

### 11.2 Dette technique

| Dette | Origine | Impact | Condition de remboursement | Raison du report |
| --- | --- | --- | --- | --- |
| `sans_secret` copié de `klastro-labs` plutôt que partagé | Deux dépôts distincts, l'un public | Correctifs à reporter à la main | Un troisième dépôt en a besoin : extraire un module partagé | Le partage entre un dépôt privé et un dépôt public complique la publication |
| Pas de preuve automatique à chaque push (ADR-003) | Lane hors CI | Une régression peut passer jusqu'à la lane suivante | Runner privé avec jeton WU de lecture seule | Coût et risque d'un jeton en CI |

---

## 12. Glossaire

| Terme | Sens | Synonyme ou anglais | Où |
| --- | --- | --- | --- |
| WU | Utilisateur du workspace, sans droit d'admin | workspace user | §1.1, §3.2 |
| WA | Admin du workspace | workspace admin | §3.2 |
| SP | Identité non humaine | service principal | §3.3, ADR-002 |
| UC | Catalogue de gouvernance Databricks | Unity Catalog | §3.2 |
| DAB | Déploiement d'objets Databricks décrits en code | Databricks Asset Bundles, aussi « Declarative Automation Bundles » | R6 |
| CLI | Outil en ligne de commande `databricks` | command-line interface | ADR-004 |
| DBU | Unité de consommation facturée par Databricks | Databricks Unit | §8.3 |
| NCC | Configuration réseau du serverless, au niveau compte | network connectivity configuration | ADR-002 |
| KMS | Service de clés de chiffrement AWS | Key Management Service | ADR-002 |
| IAM | Gestion des identités et des droits AWS | Identity and Access Management | §1.3 |
| SCIM | Protocole de provisionnement des identités | System for Cross-domain Identity Management | ADR-002 |
| OAuth U2M / M2M | Connexion de la CLI : par l'utilisateur (U2M) ou par une machine (M2M) | user-to-machine, machine-to-machine | §3.2, §7.1 |
| CI | Pipeline d'intégration continue du dépôt | continuous integration | §7.1 |
| MR | Demande de fusion | merge request | ADR-003 |
| TDD | Test écrit avant le code | test-driven development | §8.4 |
| Lane | Passage automatisé qui prouve l'invariant d'un lab | — | §5.2 |
| Négatif | Mauvaise solution plausible, qui doit faire échouer les contrôles déclarés | — | §5.1 |
| Corrigé | État attendu après une étape | — | §5.1 |
| Contrôle | Requête ou commande qui rend `OK` ou `KO : raison` | check | §8.5 |
| Session | Groupe d'apprenants préparé ensemble | — | §6.3 |
| Labs L01 à L13 | Voir la liste dans les notes `niveau-2-aws-2026-11-25.md` | — | §1.2 |

> TODO(R3) : nommer l'admin du compte qui active les system tables, et obtenir sa confirmation.
> TODO(ADR-005) : validation de la répartition par jour.
