# Parcours formateur, pas à pas

Ce guide vous mène de « je viens de découvrir ce dépôt » à « mes apprenants ont leurs notebooks et peuvent commencer », puis jusqu'au nettoyage. Il suppose que vous savez ouvrir un terminal et coller une commande, rien de plus. Les mots techniques sont définis dans le [glossaire](#glossaire) en fin de page.

Le guide a été éprouvé sur macOS ; Windows n'a pas été testé. Sous Windows, travaillez dans WSL (un Linux intégré à Windows) : installez la CLI selon la [documentation Databricks](https://docs.databricks.com/aws/en/dev-tools/cli/install), remplacez `brew install` par `sudo apt install`, `open -e` par `nano`, et retirez `caffeinate -i` des commandes. Si `databricks auth login` n'ouvre pas le navigateur, copiez l'adresse qu'il affiche dans votre navigateur Windows.

## Le dépôt en cinq lignes

- `labs/` : les dix exercices (L01 à L09, puis L11 ; il n'y a pas de L10). Chacun a ses consignes (`etapes/`), son contrôle automatique (`controles/`) et sa solution (`corriges/`, pour vous seul).
- `outils/` : trois commandes que **vous** lancez depuis votre poste. `preparer` avant la session, `nettoyer` après, `lane` pour vérifier qu'un lab marche.
- `preparer` crée tout ce dont les apprenants ont besoin dans le workspace : leur espace de données personnel, leurs droits, les données d'exemple, les jobs de L07, et **un notebook par lab dans leur dossier personnel**.
- Les apprenants ne touchent pas au dépôt, sauf au jour 2 (L08, L09) où ils le copient sur leur poste. Le dépôt est public : personne n'a besoin de compte GitHub.
- `config.local.toml` est le seul fichier qui contient les valeurs de votre organisation. Il reste sur votre poste et n'est jamais publié.

## Qui fait quoi

| Rôle | Qui | Ce qu'il fait |
|---|---|---|
| Admin du workspace | souvent l'équipe plateforme | Crée les comptes et règle une fois les droits (étape 1) |
| Formateur | vous | Doit **aussi** être admin du workspace. Lance `preparer`, anime, lance `nettoyer` |
| Compte de test (« WU ») | un compte technique, sans personne derrière | Rejoue les labs avec les mêmes droits qu'un apprenant, pour prouver qu'ils marchent |
| Apprenants | les stagiaires | Suivent le [parcours apprenant](parcours-apprenant.md) |

## Étape 1 (J-7) : demander les prérequis à l'admin du workspace

Il vous faut un workspace Databricks **sur AWS**, avec Unity Catalog (le système de gestion des données et des droits) et le serverless activés. Copiez la liste ci-dessous telle quelle dans votre demande à l'admin : elle contient tout ce qu'il faut. Seule la commande du point 7 est détaillée ailleurs, sur la page liée.

1. **Vous rendre admin du workspace**, si vous ne l'êtes pas déjà. Vérifiez vous-même : si vous voyez **Settings > Identity and access** et pouvez y gérer les utilisateurs, vous l'êtes.
2. **Créer les comptes des apprenants** dans le workspace, avec l'adresse e-mail exacte qu'ils utiliseront pour se connecter. `preparer` ne crée pas de compte.
3. **Créer un compte de test** : un *service principal* (compte technique, sans mot de passe), avec :
   - les droits d'usage `workspace-access` et `databricks-sql-access` ;
   - membre du seul groupe `users`, **jamais** admin (la vérification refuse un compte de test admin) ;
   - un secret OAuth M2M (durée 90 jours : notez la date et faites-le renouveler avant) ;
   - le droit `CAN_USE` sur le warehouse du point 5.

   L'admin vous transmet son **application id** et son **secret**.
4. **Vous donner deux rôles sur ce compte de test** : *Manager* et **Service principal: User**. Dans l'interface : **Settings > Identity and access > Service principals**, le compte de test, onglet **Permissions**, **Grant access**. Sans le second, `preparer` ne peut pas créer le job de L07.
5. **Créer un SQL warehouse dédié** : type Serverless, taille 2X-Small, arrêt automatique après 5 min. Les apprenants reçoivent `CAN_USE` dessus. Son identifiant se lit dans l'adresse de sa page, après `/sql/warehouses/`.
6. **Activer les tables système** `access` et `query` (historiques d'audit et de requêtes, utilisés par L02 et L04).
7. **Mettre la racine du workspace en lecture seule pour le groupe `users`.** Par défaut, tout le monde peut tout modifier à la racine, y compris le dossier partagé de la formation. `preparer` refuse de démarrer tant que ce n'est pas corrigé. La commande est dans [Préparer une session](../howto/preparer-une-session.md#prérequis-côté-admin-du-workspace). **Laissez l'admin la lancer** : mal utilisée, elle retire des droits à tout le workspace.

## Étape 2 (J-7) : installer vos outils

1. **Homebrew** (installateur de logiciels pour macOS) : vérifiez avec `brew --version`, sinon suivez [brew.sh](https://brew.sh).
2. **git** : `git --version`. S'il manque : `brew install git`.
3. **Python 3.11 ou plus** : `python3 --version`. Si la version est plus ancienne : `brew install python@3.12`, puis fermez et rouvrez le terminal.
4. **La CLI Databricks** (1.28.0 ou plus) : `brew install databricks`, puis `databricks --version`.
5. **Le dépôt** :

   ```bash
   cd ~/Documents
   git clone https://github.com/nico-its/databricks-ops-labs
   cd databricks-ops-labs
   ```

   Toutes les commandes suivantes se lancent depuis ce dossier.
6. **Connectez la CLI à votre compte.** `<URL du workspace>` est l'adresse que vous ouvrez dans le navigateur, jusqu'à `.com` inclus. Le navigateur s'ouvre, validez :

   ```bash
   databricks auth login --host <URL du workspace> --profile formateur
   ```

   Cette commande crée le fichier `~/.databrickscfg`, qui range vos connexions (appelées **profils**).
7. **Déclarez le compte de test.** Protégez d'abord le fichier, qui va contenir un secret : `chmod 600 ~/.databrickscfg`. Ouvrez-le avec `open -e ~/.databrickscfg` et ajoutez à la fin, avec les valeurs reçues de l'admin (s'il contient déjà une section `[wu]`, remplacez-la au lieu d'en ajouter une seconde) :

   ```ini
   [wu]
   host          = <URL du workspace>
   client_id     = <application id du compte de test>
   client_secret = <secret du compte de test>
   ```

   Enregistrez. Ne recopiez jamais ce secret ailleurs : ni dans `config.local.toml`, ni dans un ticket ou un message.
8. **Vérifiez** : `databricks -p formateur current-user me` affiche votre adresse, `databricks -p wu current-user me` affiche l'application id du compte de test.

## Étape 3 (J-1) : remplir la configuration

1. La première fois seulement, copiez le modèle (`-n` refuse d'écraser un fichier déjà rempli), puis ouvrez la copie :

   ```bash
   cp -n config.exemple.toml config.local.toml
   open -e config.local.toml
   ```

2. Remplacez les valeurs d'exemple, en gardant les guillemets :

   | Ligne | Ce que vous y mettez |
   |---|---|
   | `profil_formateur` | `"formateur"` (le nom choisi à l'étape 2) |
   | `profil_wu` | `"wu"` |
   | `email_wu` | l'application id du compte de test. Le nom de la ligne dit « email », mais c'est bien l'application id |
   | `warehouse_id` | l'identifiant du warehouse (étape 1, point 5) |
   | `apprenants` | **les adresses de vos apprenants**, par exemple `["alice@exemple.fr", "bruno@exemple.fr"]`. N'y mettez jamais l'application id du compte de test. Deux adresses qui ont la même partie avant `@` sont refusées : elles donneraient le même identifiant |
   | `depot_public` | laissez la valeur |

> **Point d'attention :** seules les adresses listées dans `apprenants` reçoivent leurs notebooks. Une personne absente de la liste ouvre **Home** et n'y trouve pas de dossier `formation`. C'est la cause la plus fréquente de « je ne trouve pas mes notebooks ».

## Étape 4 (J-1) : préparer le workspace

Choisissez un nom de session (par exemple `decembre`). Ce n'est qu'une étiquette affichée dans les messages : elle ne délimite rien. Toutes les commandes agissent sur les adresses de la liste `apprenants`, quelle que soit l'étiquette. Lancez :

```bash
python3 outils/preparer.py --session decembre --config config.local.toml
```

La commande affiche une ligne par action : « créé » pour ce qui est nouveau, « déjà présent » pour ce qui existait. La première fois, comptez quelques minutes : elle génère aussi une table d'exemple de 20 millions de lignes. Si le warehouse est lent, cela peut prendre davantage : 30 min par essai, avec une relance automatique.

Vous pouvez la relancer à tout moment : elle complète ce qui manque et ne touche pas au travail des apprenants. Aux relances, des lignes `already exists` suivies de « déjà présent (gardé) » s'affichent : c'est normal. En contrepartie, **elle ne met pas à jour un notebook déjà remis à un apprenant** (voir l'étape 6).

Si elle s'arrête sur `échec (code N)`, lisez la ligne juste au-dessus : elle nomme ce qui manque.

| Code | Ce qui manque le plus souvent | Que faire |
|---|---|---|
| 4 avec `dossier /Workspace/formation ouvert` | La racine n'est pas en lecture seule (étape 1, point 7) | Transmettez le message à l'admin |
| 4 avec `INSUFFICIENT_PERMISSIONS` | Un droit de l'étape 1 n'est pas en place | Transmettez le message à l'admin |
| 4 avec `job l07-… refusé` | Un job de ce nom existe déjà, créé par quelqu'un d'autre | Voir [Préparer une session](../howto/preparer-une-session.md#dépannage) |
| 3 | Délai dépassé (création d'un job, ou requête lente sur le warehouse) | Relancez la commande |
| 5 | CLI `databricks` absente ou trop ancienne, ou table ou schéma introuvable (la ligne au-dessus le nomme) | Pour la CLI, refaites l'étape 2, point 4 ; sinon transmettez le message à l'admin |
| 7 | Une ligne de `config.local.toml` manque ou est mal écrite (le message la nomme), ou un fichier du dépôt est abîmé | Corrigez la ligne et relancez ; sinon refaites `git pull` |

## Étape 5 (J-1) : vérifier

1. **Le workspace :** dans le navigateur, ouvrez **Workspace**. Le dossier `/Workspace/formation` contient `notebooks/` (`l06_tache`, `l07_ingestion`) et `controles/` (un dossier `lane/`, vide, peut apparaître après une vérification). Ce sont des pièces internes : les apprenants n'y travaillent pas.
2. **Un lab de bout en bout :** rejouez L01 avec le compte de test (`caffeinate -i` empêche le Mac de se mettre en veille pendant la vérification) :

   ```bash
   caffeinate -i python3 outils/lane.py labs/L01-visite
   ```

   Comptez une à deux minutes. Résultat attendu : une ligne qui commence par `L01: VERT`. `ROUGE` signale un problème : voir [Lancer la lane](../howto/lancer-la-lane.md#dépannage).
3. **Avant la première session, vérifiez tous les labs** : `caffeinate -i python3 outils/lane.py --tous` (environ 45 min). C'est le seul moyen de savoir que les tables système et le warehouse, utilisés par L02 et L04, sont bien en place. Chaque lab doit afficher `VERT`.

### Tester soi-même en apprenant

Pour voir ce que voit un stagiaire :

1. Ajoutez votre propre adresse à la liste `apprenants` de `config.local.toml`.
2. Relancez `preparer` (étape 4).
3. Ouvrez **Workspace > Home > formation** : vos dix notebooks y sont. Suivez le [parcours apprenant](parcours-apprenant.md).

Votre compte étant administrateur, deux choses diffèrent d'un vrai apprenant : en L05 vous voyez toutes les lignes (un admin passe outre les filtres), et vous pouvez modifier le job de L07. Pour l'expérience exacte, demandez à l'admin un second compte non admin, et ajoutez-le à `apprenants`.

## Étape 6 (jour J) : animer

- **Au démarrage :** donnez aux apprenants l'URL du workspace et le lien vers le [parcours apprenant](parcours-apprenant.md). Demandez-leur de noter leur identifiant dès le jour 1 : ils le taperont au jour 2.
- **Ordre des labs :** jour 1 L01 à L06 puis L11 ; jour 2 L08 et L09 (terminal) ; jour 3 L07.
- **Attentes normales :** en L02 et L04, le contrôle peut répondre `KO` pendant 5 à 15 min, le temps que l'historique arrive. Faites avancer l'apprenant sur le lab suivant, puis faites-lui relancer le contrôle.
- **Un apprenant bloqué :** la solution de chaque lab est dans `labs/<lab>/corriges/`. Ne la partagez pas telle quelle : en L07, elle donne la réponse de l'enquête.
- **Un apprenant ajouté en cours de route :** ajoutez son adresse à `apprenants`, puis relancez la commande de l'étape 4.
- **Un apprenant qui veut repartir de zéro :**

  ```bash
  python3 outils/preparer.py --session decembre --config config.local.toml --reinitialiser alice@exemple.fr
  ```

  **Tout son travail est supprimé** (son dossier `formation`, son schéma et ses tables, ses jobs, son Git folder de L08 et ses fichiers de L09), puis recréé neuf. Il devra refaire les labs déjà faits, y compris L06 avant L08. Ne le faites jamais pendant qu'il travaille : prévenez-le, laissez-le exporter ses notebooks, et traitez une adresse à la fois.
- **Après une mise à jour du dépôt** (`git pull`) : relancez la commande de l'étape 4. Les pièces partagées sont mises à jour, mais pas les notebooks déjà remis aux apprenants. Pour qu'un apprenant reçoive la nouvelle version, utilisez `--reinitialiser`, ce qui efface son travail.

## Étape 7 (après la session) : nettoyer

1. Prévenez les apprenants : leur dossier `formation` va disparaître. Ils exportent ce qu'ils veulent garder (menu **File > Export** du notebook).
2. Lancez :

   ```bash
   python3 outils/nettoyer.py --session decembre --config config.local.toml
   ```

**Relisez la liste `apprenants` avant de lancer.** `nettoyer` supprime le travail de **toutes** les adresses de la liste, quelle que soit l'étiquette `--session`. Si un autre groupe y figure encore, son travail disparaît aussi : ne gardez dans la liste que les apprenants de la session terminée. À l'inverse, une adresse retirée de la liste n'est pas nettoyée. Pour chaque apprenant et pour le compte de test, la commande supprime ses jobs (`l06-…`, `l07-…`, `l09-…`), ses fichiers de L09, son Git folder de L08, son dossier `formation` et son schéma personnel. Cette suppression est définitive.

Restent en place, pour la session suivante : le warehouse, le catalog `formation` avec son schéma partagé `commun`, le dossier `/Workspace/formation` et le compte de test.

Si une ligne `identités restantes: …` s'affiche, le nettoyage a échoué pour ces comptes : relancez la commande. Elle ne refait que ce qui reste.

## Glossaire

| Mot | En clair |
|---|---|
| Workspace | L'espace de travail Databricks, ouvert dans le navigateur |
| Admin du workspace | Compte qui peut gérer utilisateurs et droits dans le workspace |
| Service principal | Compte technique utilisé par un programme, sans personne derrière |
| WU | Le nom court du compte de test, un service principal |
| Application id, secret | L'identifiant et le mot de passe d'un service principal |
| Groupe `users` | Groupe qui contient tous les utilisateurs du workspace |
| Droits d'usage (entitlements) | Ce qu'un compte a le droit d'utiliser : l'interface, le SQL |
| `CAN_USE`, `CAN_READ`, `CAN_MANAGE` | Niveaux de droit : utiliser, lire, tout gérer |
| Racine du workspace | Le dossier tout en haut de **Workspace**, qui contient tous les autres |
| SQL warehouse | Machine réservée aux requêtes SQL |
| Serverless | Machine fournie par Databricks à la demande, rien à créer |
| Tables système | Historiques tenus par Databricks (actions, requêtes) |
| Unity Catalog, catalog, schéma | Le rangement des données : un catalog contient des schémas, qui contiennent des tables |
| Job | Traitement automatique, lancé à la main ou à heure fixe |
| Git folder | Dossier du workspace relié à un dépôt GitHub |
| CLI | L'outil `databricks` utilisé dans le terminal |
| Profil | Une connexion enregistrée de la CLI, désignée par un nom (`formateur`, `wu`) |
| Lane | Vérification qui rejoue un lab avec le compte de test ; `VERT` = le lab marche |

## Et ensuite

- [Préparer une session](../howto/preparer-une-session.md) : le détail technique et tous les cas d'erreur.
- [Lancer la lane](../howto/lancer-la-lane.md) : vérifier tous les labs avant une session (`--tous`, environ 45 min).
- [Créer un lab et le prouver](creer-un-lab.md) : ajouter votre propre exercice.
