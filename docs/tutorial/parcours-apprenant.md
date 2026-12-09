# Parcours apprenant, pas à pas

Ce guide vous accompagne du premier clic jusqu'au dernier lab, dans l'ordre. Aucune connaissance de Databricks n'est demandée : les mots techniques sont expliqués la première fois qu'ils apparaissent, et le [glossaire](#glossaire) les reprend en fin de page.

Vous allez faire dix exercices pratiques, les **labs**, sur une plateforme de données réelle. Chaque lab se termine par un **contrôle** : une vérification automatique qui répond `OK` quand l'exercice est réussi.

## Ce qu'il vous faut

| Quand | Quoi | Qui vous le donne |
|---|---|---|
| Dès le jour 1 | Un navigateur web récent (Chrome, Edge, Firefox) | vous |
| Dès le jour 1 | L'adresse (URL) du workspace, votre identifiant de connexion et la façon de vous connecter (mot de passe ou compte d'entreprise) | le formateur |
| Jour 2 | Un poste où vous pouvez installer des logiciels | vous ou votre service informatique |
| Jour 2 | Quelques notions de SQL aident, sans être obligatoires : les requêtes sont fournies | |

Le **workspace** est votre espace de travail Databricks : un site web où se trouvent vos fichiers, vos données et vos traitements. Notez son URL dès le jour 1 : vous la retaperez au jour 2.

Vous n'avez **pas** besoin de compte GitHub : le dépôt de la formation est public, on le lit sans se connecter.

Prévenez le formateur **avant** la session si vous ne pouvez rien installer sur votre poste : le jour 2 se passe en partie dans un terminal, et il prévoira une solution.

## Étape 1 : se connecter

1. Ouvrez l'URL du workspace dans votre navigateur.
2. Connectez-vous comme le formateur vous l'a indiqué.

Vous voyez une barre à gauche de l'écran, la **barre latérale**. Les entrées utiles pour la formation sont **Workspace**, **Catalog**, **SQL Editor**, **Jobs & Pipelines**, **Compute** et **Query History**.

## Étape 2 : trouver vos notebooks

Un **notebook** est une page qui mélange des consignes et des **requêtes** (des ordres donnés à la base de données, écrits en langage SQL). La page est découpée en blocs appelés **cellules**. Chaque cellule s'exécute séparément.

1. Cliquez **Workspace** dans la barre latérale.
2. Cliquez **Home** : c'est votre dossier personnel.
3. Ouvrez le dossier **formation**. Il contient un notebook par lab : `L01-visite`, `L02-sql-warehouse`, et ainsi de suite.

> **Pas de dossier `formation` dans Home ?** Vous n'êtes pas encore inscrit. Prévenez le formateur : il ajoute votre adresse et relance sa préparation. Vous n'avez rien à faire de votre côté.

> **Ce ne sont pas vos notebooks :** il existe aussi un dossier partagé `/Workspace/formation`, avec `notebooks/l06_tache` et `notebooks/l07_ingestion`. Ces deux notebooks sont exécutés automatiquement par les labs L06 et L07. Ne travaillez pas dedans : vos labs sont dans **Home > formation**.

Votre dossier `formation` est supprimé à la fin de la session. Pour garder un notebook, ouvrez-le, puis menu **File > Export > Source file** : le fichier est téléchargé sur votre poste.

## Étape 3 : brancher le notebook sur une machine

Une requête a besoin d'une machine pour s'exécuter. Databricks appelle cela du **compute**. Dans les notebooks, vous utilisez le compute **serverless** : Databricks fournit la machine, vous n'avez rien à créer.

1. Ouvrez le notebook `L01-visite`.
2. En haut à droite du notebook, cliquez **Connect**.
3. Choisissez **Serverless**.

Faites-le une fois par notebook, avant la première exécution.

## Étape 4 : exécuter les cellules

1. Cliquez dans la première cellule grise (une cellule de requête).
2. Cliquez le bouton ▶ à gauche de la cellule, ou appuyez sur **Maj + Entrée**.
3. Le résultat s'affiche sous la cellule. La première exécution peut prendre jusqu'à une minute : la machine démarre.
4. Lisez le texte qui suit, puis passez à la cellule suivante.

**Exécutez les cellules une par une, de haut en bas.** N'utilisez pas le bouton **Run all** (« tout exécuter ») : il peut effacer ce que vous avez déjà fait, ou lancer le contrôle trop tôt.

Certaines cellules contiennent `<à compléter>`. Elles s'arrêtent en erreur tant que vous ne les avez pas complétées : c'est voulu. L'indice est écrit juste au-dessus, sur la ligne qui commence par `--` (un commentaire, ignoré par la machine). Remplacez `<à compléter>` par votre réponse, puis relancez la cellule.

## Étape 5 : savoir si le lab est réussi

La **dernière cellule** du notebook est le contrôle. Exécutez-la quand vous avez fini le lab.

| Réponse | Sens |
|---|---|
| `OK` (ou `Notebook exited: OK` en L06 et L07) | Lab réussi |
| `KO : …` | Il manque quelque chose : le texte après `KO` dit quoi. Corrigez, puis relancez la dernière cellule |

Exception : en L08 et L09, le contrôle ne se lance pas dans le notebook mais dans le terminal. Le guide de ces labs donne la commande.

## Votre identifiant

Databricks vous donne un identifiant tiré de votre adresse : la partie avant `@`, en minuscules, chaque caractère autre qu'une lettre ou un chiffre devenant `_`. Par exemple, `prenom.nom@exemple.fr` donne `prenom_nom`. Votre espace de données personnel et vos traitements portent ce nom.

Dans vos notebooks, il est déjà écrit à la bonne place. Au jour 2, vous le taperez vous-même dans les commandes : notez-le dès le jour 1. Pour le retrouver, exécutez cette requête dans une cellule de n'importe quel notebook (après **Connect > Serverless**) :

```sql
SELECT regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')
```

Dans ce guide et dans les consignes du dépôt, l'identifiant est noté `<slug>` : remplacez `<slug>` par votre identifiant, sans les chevrons `<` `>`.

## Les labs, jour par jour

Faites les labs **dans cet ordre**. Les numéros ne suivent pas les jours : L07, un exercice de synthèse, est gardé pour le jour 3. Il n'y a pas de L10 dans ce parcours.

### Jour 1, dans le navigateur

#### L01 : visite du workspace (30 min)

- **But :** repérer qui vous êtes pour Databricks et où sont rangées les données.
- **Dans l'interface :** cliquez une fois sur chaque entrée de la barre latérale. Dans **Catalog**, dépliez `formation` : vous voyez l'espace partagé `commun` et votre espace personnel, qui porte votre identifiant.
- **Dans le notebook :** exécutez la requête qui crée la **table** `l01_visite` (une table est un tableau de données, comme une feuille de tableur).
- **Réussi quand :** la dernière cellule affiche `OK`.

#### L02 : SQL warehouse et historique (30 min)

- **But :** lancer une requête sur une machine réservée au SQL, le **SQL warehouse**, puis la retrouver dans l'historique.
- **Dans l'interface :**
  1. **Compute**, onglet **SQL warehouses** : regardez la taille et l'état du warehouse (Running = allumé, Stopped = éteint).
  2. Ouvrez **SQL Editor**. En haut de l'éditeur, une liste déroulante affiche un nom de warehouse : choisissez celui que vous venez de voir. S'il est éteint, il s'allume tout seul en une minute environ.
  3. Tapez `SHOW SCHEMAS IN formation`, puis cliquez **Run**.
  4. Ouvrez **Query History** dans la barre latérale : votre requête y apparaît, avec sa durée.
- **Piège :** la requête doit partir du **SQL Editor**. Lancée depuis le notebook, elle passe par le serverless, pas par le warehouse, et ne compte pas.
- **Réussi quand :** la dernière cellule du notebook affiche `OK`. L'historique arrive avec jusqu'à 15 min de retard : si vous obtenez `KO`, attendez, puis relancez.

#### L03 : table, commentaire, tag et vue (30 min)

- **But :** créer une table documentée et une **vue** (une requête enregistrée, qui se lit comme une table), puis les retrouver dans le catalogue.
- **Dans le notebook :** exécutez les cellules dans l'ordre. Elles sont déjà remplies. Elles ajoutent à la table un commentaire (une description) et un **tag** (une étiquette `domaine = ventes`).
- **Dans l'interface :** **Catalog**, dépliez `formation`, puis votre schéma, et ouvrez la table `ventes`. Onglet **Overview** : vous retrouvez le commentaire et le tag. Onglet **Lineage** : vous voyez que la vue `v_ventes` est construite à partir de `ventes`.
- **Réussi quand :** la dernière cellule affiche `OK`.

#### L04 : donner puis retirer un droit (45 min)

- **But :** autoriser d'autres utilisateurs à lire une table, retirer cette autorisation, puis retrouver ces deux actions dans le **journal d'audit** (l'historique des actions faites sur la plateforme).
- **Dans le notebook :** exécutez les cellules une par une. La cellule de l'étape 3 contient `<à compléter>` : écrivez la commande qui retire le droit donné juste avant. Indice : reprenez la commande `GRANT … TO …` de la cellule précédente et remplacez `GRANT` par `REVOKE` et `TO` par `FROM`.
- **Piège :** ne relancez jamais la première cellule après le `GRANT` : elle recrée la table et efface la preuve.
- **Réussi quand :** la dernière cellule affiche `OK`. Le journal d'audit arrive avec 5 à 15 min de retard. `KO : audit non visible (latence), relancer plus tard` veut dire : le retard n'est pas écoulé, attendez puis relancez la dernière cellule. Vous pouvez passer à L05 pendant ce temps.

#### L05 : filtrer les lignes et masquer une colonne (30 min)

- **But :** faire en sorte qu'un utilisateur ne voie que certaines lignes d'une table (un **filtre de lignes**), et que les adresses e-mail soient cachées (un **masque de colonne**).
- **Avant de commencer :** faites L04 d'abord. Les deux labs utilisent la même table `clients`. Ne refaites pas L04 après L05.
- **Dans le notebook :** la cellule de l'étape 2 contient `<à compléter>`. Écrivez une condition vraie pour les lignes de la région `nord`, **ou** pour un membre du groupe `admins`. Indice : la fonction juste en dessous, `m_email`, teste déjà l'appartenance au groupe avec `is_account_group_member('admins')`. Reliez les deux conditions avec `OR`, et comparez `region` au texte `'nord'` avec `=`.
- **Réussi quand :** la lecture de la table ne montre que les lignes `nord`, avec des e-mails `***`, et la dernière cellule affiche `OK`.

#### L06 : un traitement en deux tâches (45 min)

- **But :** construire un **job**, c'est-à-dire un traitement automatique. Le vôtre a deux **tâches** (deux étapes) qui s'enchaînent, une **relance** automatique en cas d'erreur, une **alerte** par e-mail et une **planification** (une heure de lancement) mise en pause.
- **Dans l'interface :** tout se fait dans **Jobs & Pipelines**. Le notebook liste les clics un par un, avec les valeurs exactes à saisir : suivez-le ligne par ligne. Pendant cette partie, n'exécutez aucune cellule : seule la dernière, le contrôle, s'exécute à la fin.
- **Réussi quand :** dans **Jobs & Pipelines**, votre job, onglet **Runs**, le **run** (l'exécution du job) a l'état **Succeeded**, en vert. Exécutez alors la dernière cellule du notebook : elle affiche `Notebook exited: OK`.

#### L11 : rendre une requête plus rapide (45 min)

- **But :** mesurer le travail d'une requête, puis la rendre plus rapide en rangeant autrement la table.
- **Dans le notebook :** exécutez les cellules dans l'ordre. Elles sont déjà remplies.
- **Dans l'interface :** ouvrez le **Query profile** de la requête lente, c'est-à-dire le détail de son exécution : **Query History** dans la barre latérale, cliquez la ligne de la requête, puis **See query profile**. En haut du profil, relevez **Files read** (nombre de fichiers lus) et **Bytes read** (volume lu). Après la réorganisation, relevez-les à nouveau : ils doivent être bien plus petits. Moins de lecture, c'est une requête plus rapide.
- **Réussi quand :** la dernière cellule affiche `OK`.

### Jour 2, dans le terminal

Le **terminal** est une fenêtre où l'on tape des commandes au clavier, au lieu de cliquer.

- **macOS :** appuyez sur **Cmd + Espace**, tapez `Terminal`, puis **Entrée**.
- **Windows :** installez [Git for Windows](https://git-scm.com/download/win) et [Python](https://www.python.org/downloads/windows/) (cochez **Add python.exe to PATH** pendant l'installation), puis ouvrez **Git Bash** depuis le menu Démarrer. N'utilisez pas PowerShell : la commande `bash` des contrôles n'y existe pas. Si `python3 --version` ne répond pas dans Git Bash alors que `python --version` répond, prévenez le formateur.

Pour lancer une commande : copiez-la depuis ce guide, collez-la dans le terminal (**Cmd + V** sur macOS, clic droit puis **Paste** dans Git Bash), remplacez les parties entre `< >`, puis appuyez sur **Entrée**.

Vérifiez que `git` et `python3` sont installés :

```bash
git --version
python3 --version
```

Chaque commande doit afficher un numéro de version. Sur macOS, une fenêtre peut proposer d'installer les « outils de ligne de commande » : cliquez **Installer**, attendez la fin (quelques minutes), puis relancez la commande. Si aucun numéro ne s'affiche toujours, prévenez le formateur. `python3` sert au contrôle de L08 et L09.

Le notebook de L08 et celui de L09 reprennent les mêmes consignes : vous n'avez rien à y exécuter.

#### L08 : la ligne de commande et le Git folder (45 min)

- **But :** installer l'outil en ligne de commande de Databricks, la **CLI**, vous y connecter, et relier un dossier du workspace au **dépôt** de la formation (le dossier de fichiers publié sur GitHub).
- **Avant de commencer :** L06 doit être fait : le job `l06-<slug>` doit exister.

1. **Installez la CLI.**
   - macOS : il faut d'abord **Homebrew**, un installateur de logiciels. Vérifiez avec `brew --version`. S'il manque, ouvrez [brew.sh](https://brew.sh), copiez la ligne de commande affichée sous « Install Homebrew », collez-la dans le terminal, puis **Entrée**. Le terminal demande le mot de passe de votre session Mac : les caractères ne s'affichent pas pendant la frappe, c'est normal. À la fin, il affiche parfois deux ou trois commandes sous « Next steps » : lancez-les aussi. Puis lancez `brew install databricks`. Si vous n'avez pas le mot de passe administrateur de votre poste, prévenez le formateur.
   - Windows : lancez `winget install Databricks.DatabricksCLI` dans PowerShell (c'est la seule commande à lancer dans PowerShell), puis fermez et rouvrez Git Bash.
   - Vérifiez : `databricks --version` doit afficher `1.28` ou plus.
2. **Connectez-vous.** Remplacez `<URL du workspace>` par l'URL notée au jour 1 :

   ```bash
   databricks auth login --host <URL du workspace> --profile formation
   ```

   Le navigateur s'ouvre et vous demande de vous connecter : validez. Revenez ensuite au terminal et lancez :

   ```bash
   export DATABRICKS_CONFIG_PROFILE=formation
   databricks current-user me
   ```

   La seconde commande affiche votre adresse : vous êtes connecté. Si vous fermez le terminal, relancez la ligne `export` dans le nouveau.
3. **Créez le Git folder.** Dans le navigateur : **Workspace > Home**, bouton **Create**, puis **Git folder**. Collez `https://github.com/nico-its/databricks-ops-labs` dans **Git repository URL**, choisissez **GitHub** comme **Git provider**, gardez le nom proposé, validez. Il doit être directement dans **Home**, pas dans un sous-dossier.
4. **Explorez.** Ouvrez le Git folder : la branche `main` est affichée, avec un bouton **Pull** (« récupérer les nouveautés »). Vous ne modifiez rien.
5. **Interrogez Databricks depuis le terminal :**

   ```bash
   databricks jobs list --name l06-<slug>
   ```

   La commande doit afficher votre job de L06.
6. **Lancez le contrôle.** Ces commandes copient le dépôt sur votre poste (`git clone`), entrent dans le dossier du lab (`cd`), puis lancent le contrôle. Si `git clone` répond `already exists`, la copie est déjà faite : passez à la ligne `cd` suivante. Le dépôt contient aussi les solutions, dans les dossiers `corriges/` et `negatifs/` de chaque lab : ne les ouvrez pas.

   ```bash
   cd ~
   git clone https://github.com/nico-its/databricks-ops-labs
   cd databricks-ops-labs/labs/L08-git-cli
   bash controles/01.sh
   ```

- **Réussi quand :** la dernière commande affiche `OK`.

#### L09 : déployer un job décrit dans un fichier (60 min)

- **But :** créer un job à partir d'un fichier texte qui le décrit, un **bundle**, le lancer, puis le supprimer proprement.
- **Avant de commencer :** L08 doit être fait. Dans un terminal neuf, relancez `export DATABRICKS_CONFIG_PROFILE=formation`, puis `databricks current-user me` : la commande doit afficher **votre** adresse. Sinon, les commandes suivantes agiraient dans un autre workspace : refaites l'étape 2 de L08.

1. **Placez-vous dans le dossier du bundle :**

   ```bash
   cd ~/databricks-ops-labs/labs/L09-bundle/bundle
   ```

2. **Vérifiez la description** (`validate` relit le fichier et signale les erreurs) :

   ```bash
   databricks bundle validate --var slug=<slug>
   ```

   Attendu : `Validation OK!`.
3. **Créez le job** (`deploy` l'envoie dans le workspace) :

   ```bash
   databricks bundle deploy -t dev --var slug=<slug>
   ```

   Dans le navigateur, **Jobs & Pipelines** affiche maintenant `l09-<slug>`.
4. **Lancez-le** (`run` attend la fin, jusqu'à 5 min) :

   ```bash
   databricks bundle run l09 -t dev --var slug=<slug>
   ```

   Attendu : la commande finit sur `SUCCESS`.
5. **Lancez le contrôle maintenant**, depuis le même dossier, tant que le job existe :

   ```bash
   bash ../controles/01.sh
   ```

   Attendu : `OK`.
6. **Supprimez ce que vous avez créé** (`destroy` efface le job et ses fichiers, rien d'autre) :

   ```bash
   databricks bundle destroy -t dev --var slug=<slug>
   ```

   Tapez `y` puis **Entrée** pour confirmer. `l09-<slug>` disparaît de **Jobs & Pipelines**.

### Jour 3, dans le navigateur

#### L07 : diagnostiquer un incident (45 min)

- **But :** comprendre pourquoi un job échoue, le relancer avec la bonne valeur, et noter la cause.
- **Avant de commencer :** le job `l07-<slug>` doit apparaître dans **Jobs & Pipelines**. Sinon, prévenez le formateur.
- **Dans l'interface :** lancez le job (**Run now**). Il échoue. Onglet **Runs**, ouvrez le run en échec, puis la tâche `ingestion` : le message d'erreur nomme une table introuvable. Cherchez le vrai nom dans **Catalog**, `formation` > `commun`. Relancez avec la flèche à côté de **Run now** > **Run now with different parameters**, en mettant dans `table_source` le nom complet de la bonne table, sous la forme `formation.commun.<nom>`.
- **Dans le notebook :** complétez la cellule `<à compléter>` avec la cause, en une phrase entre apostrophes, par exemple `'Le nom de la table était faux'`. Si votre phrase contient une apostrophe, doublez-la : `'l''erreur'`.
- **Piège :** n'ouvrez pas le code de la dernière cellule avant d'avoir trouvé la table : il contient la réponse. Exécutez-la seulement à la fin.
- **Réussi quand :** la dernière cellule affiche `Notebook exited: OK`.

## Ça ne marche pas

| Ce que vous voyez | Ce que ça veut dire | Que faire |
|---|---|---|
| Impossible de vous connecter au workspace | Compte pas encore créé, ou mauvaise méthode de connexion | Prévenez le formateur |
| Pas de dossier `formation` dans **Home** | Vous n'êtes pas encore inscrit | Prévenez le formateur |
| Une cellule ne s'exécute pas | Le notebook n'est pas branché sur une machine | **Connect > Serverless** (étape 3) |
| Erreur sur une cellule `<à compléter>` | Normal : la cellule attend votre réponse | Lisez l'indice au-dessus, complétez, relancez |
| `KO` en L02 ou L04 alors que vous avez tout fait | L'historique arrive en retard | Attendez 10 à 15 min, relancez la dernière cellule |
| `KO` en L06 ou L07, ou en L02 après 15 min d'attente | Un geste dans l'interface manque | Relisez la fiche du lab, faites le geste, relancez la dernière cellule |
| En L05, vous voyez toutes les lignes | Votre compte est administrateur : un admin voit tout | Le contrôle répond quand même `OK`, car il vérifie que le filtre et le masque sont posés. Signalez-le au formateur, puis passez au lab suivant |
| Job `l07-<slug>` absent | Le formateur ne l'a pas encore créé | Prévenez-le |
| `command not found` dans le terminal | L'outil n'est pas installé, ou le terminal n'a pas été rouvert après l'installation | Fermez et rouvrez le terminal ; sinon refaites l'installation |
| `bash` introuvable sous Windows | Vous êtes dans PowerShell | Ouvrez Git Bash |
| Après une pause, plus rien ne s'exécute dans le notebook | La machine s'est arrêtée | **Connect > Serverless**, puis relancez seulement la cellule voulue (en L04, jamais la première) |

## Glossaire

| Mot | En clair |
|---|---|
| Workspace | Votre espace de travail Databricks, ouvert dans le navigateur |
| Notebook | Page de consignes et de requêtes, découpée en cellules |
| Cellule | Un bloc du notebook, exécuté séparément |
| Requête, SQL | Un ordre donné à la base de données ; SQL est le langage de ces ordres |
| Table | Un tableau de données, comme une feuille de tableur |
| Vue | Une requête enregistrée, qui se lit comme une table |
| Tag | Une étiquette posée sur une table pour la classer |
| Compute | La machine qui exécute vos requêtes |
| Serverless | Compute fourni par Databricks, utilisé par les notebooks |
| SQL warehouse | Machine réservée aux requêtes SQL, utilisée par **SQL Editor** |
| Catalog | Le premier niveau de rangement des données (ici `formation`) |
| Schéma | Un dossier de tables dans un catalog. Le vôtre porte votre identifiant |
| Lineage | Le schéma qui montre de quelles tables une autre table ou vue est construite |
| Grant / Revoke | Donner / retirer un droit à quelqu'un |
| Journal d'audit | Historique des actions faites sur la plateforme |
| Latence | Retard entre une action et son apparition dans l'historique |
| Filtre de lignes / masque de colonne | Cacher certaines lignes / remplacer le contenu d'une colonne par `***` |
| Job | Traitement automatique, lancé à la main ou à heure fixe |
| Tâche | Une étape d'un job |
| Run | Une exécution d'un job |
| Query profile | Le détail de l'exécution d'une requête : ce qu'elle a lu, combien de temps |
| Liquid clustering | Le rangement de table utilisé en L11 : il accélère les recherches sur une colonne |
| Terminal | Fenêtre où l'on tape des commandes |
| CLI | L'outil `databricks` qu'on utilise dans le terminal |
| Dépôt, cloner | Dossier de fichiers publié sur GitHub ; cloner, c'est le copier sur son poste |
| Git folder | Dossier du workspace relié à un dépôt GitHub |
| Bundle | Fichier texte qui décrit un job, pour le créer en une commande |
| `<slug>` | Votre identifiant, à mettre à la place de `<slug>` dans les commandes |

## Pour aller plus loin

- Les consignes détaillées de chaque lab, avec toutes les requêtes : dossier `labs/<lab>/etapes/` de ce dépôt. Les dossiers `corriges/` et `negatifs/` contiennent les solutions : gardez-les pour après la formation.
- Documentation officielle : [Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/), [jobs](https://docs.databricks.com/aws/en/jobs/), [CLI](https://docs.databricks.com/aws/en/dev-tools/cli/), [bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/).
