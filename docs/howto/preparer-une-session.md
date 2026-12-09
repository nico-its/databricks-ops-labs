# Comment préparer une session de formation

Vous allez rendre le workspace prêt pour les apprenants : catalogue, schémas, droits, données, vues, notebooks de contrôle.

Les notebooks du dépôt et les contrôles notebook des labs sont publiés dans `/Workspace/formation` (`notebooks/`, `controles/<lab>/`), dossier du formateur où le groupe `users` a `CAN_READ`.

Chaque apprenant reçoit aussi un notebook SQL par lab, généré depuis les étapes du lab, dans son dossier personnel `/Users/<adresse>/formation/` (`L01-visite`, `L02-sql-warehouse`…). Il a `CAN_MANAGE` sur ce dossier : il lance et modifie ses cellules. Un notebook déjà présent n'est jamais écrasé : le travail de l'apprenant est gardé d'un `preparer` à l'autre.

## Prérequis côté admin du workspace

Le formateur est admin du workspace. Il demande à l'admin du workspace :

| Demande | Détail |
|---|---|
| Service principal de test (WU) | Entitlements `workspace-access` et `databricks-sql-access`, dans le seul groupe `users` (jamais admin : la lane refuse un WU admin). Secret OAuth M2M de 90 jours : **à renouveler avant l'expiration**. `CAN_USE` sur le warehouse. |
| System tables | Schémas `access` et `query` activés (état `MANAGED`). |
| Warehouse dédié | Serverless SQL 2X-Small, auto-stop 5 min. Les apprenants reçoivent `CAN_USE` dessus. |
| Racine du workspace restreinte | La racine `/` donne `CAN_MANAGE` à `users` en héritage ; `preparer` refuse (code 4) tant que `/Workspace/formation` n'est pas en lecture seule pour les apprenants. `set` remplace tous les droits directs de la racine : lisez d'abord `databricks permissions get directories 0 -o json` et reportez dans la liste les autres entrées à garder, puis `databricks permissions set directories 0 --json '{"access_control_list":[{"group_name":"users","permission_level":"CAN_READ"},{"group_name":"admins","permission_level":"CAN_MANAGE"}]}'`. |
| Rôle sur le WU de test | Le formateur a le rôle **Service principal: User** sur le service principal de test (en plus de *Manager*) : sans lui, `preparer.py` ne peut pas créer le job de L07 avec `run_as` = le WU (« must have 'servicePrincipal.user' role »). Interface : **Settings**, **Identity and access**, **Service principals**, le WU, onglet **Permissions**, **Grant access**. Pour un apprenant (adresse e-mail), un admin du workspace peut poser `run_as` sans rôle supplémentaire. |

Le groupe de compte `formation-binome` n'est pas nécessaire : L04 utilise le groupe intégré `account users`.

## Étapes

1. Installez la CLI (1.28.0 minimum) et créez deux profils dans `~/.databrickscfg` : le formateur (OAuth U2M) et le WU (OAuth M2M).
2. Copiez `config.exemple.toml` en `config.local.toml` et renseignez-le. Ce fichier n'est jamais commité (il est dans `.gitignore`).

   | Clé | Rôle |
   |---|---|
   | `profil_formateur` | Profil CLI du formateur. |
   | `profil_wu` | Profil CLI du service principal de test. |
   | `email_wu` | `current_user()` du WU : son application id (un UUID). |
   | `warehouse_id` | Identifiant du warehouse dédié. |
   | `apprenants` | Liste des adresses des apprenants. |
   | `depot_public` | URL du dépôt des labs. Il doit être **public** pour L08 (clone anonyme). |

3. Préparez :

   ```bash
   python3 outils/preparer.py --session <nom> --config config.local.toml
   ```

   Relancez cette commande **après chaque `git pull`** : elle réimporte les notebooks partagés et recrée les vues. Chaque objet est lu avant d'être créé, donc la rejouer est sans danger.

   Au 2e passage, le journal porte une ligne `cli` « already exists » par notebook d'apprenant déjà présent, suivie de « notebook <lab> de <slug> déjà présent (gardé) ». C'est normal : les notebooks des apprenants ne sont pas rafraîchis.
4. Pour remettre un seul apprenant à neuf : ajoutez `--reinitialiser <adresse>`. C'est aussi le seul moyen de lui servir des notebooks à jour après une correction d'étape : son dossier `/Users/<adresse>/formation` est supprimé (son travail avec) puis recréé.
5. Après la session :

   ```bash
   python3 outils/nettoyer.py --session <nom> --config config.local.toml
   ```

   Le warehouse n'est jamais supprimé. Le dossier `/Users/<adresse>/formation` de chaque apprenant est supprimé, **avec le travail qu'il y a fait** : prévenez les apprenants qui veulent garder une copie. Un dossier `formation` créé par l'apprenant lui-même dans son Home serait supprimé aussi.

## Vérification

Lancez la lane sur L01 ([Lancer la lane](lancer-la-lane.md)) : elle doit rendre `VERT`.

## Dépannage

- Code 7 : configuration illisible ou clé manquante ; le message nomme la clé.
- Code 4 : droit manquant (`INSUFFICIENT_PERMISSIONS`) ; revoyez les demandes à l'admin.
  Code 4 aussi avec `dossier /Workspace/formation ouvert` : un principal autre que le groupe `admins` a plus que `CAN_READ` sur le dossier (souvent hérité de la racine). Appliquez la commande de restriction de la racine citée dans le message (voir les prérequis), puis relancez `preparer`.
  Code 4 aussi avec `job l07-<slug> (<id>) refusé` : un job de ce nom existe mais n'a pas été créé par votre profil, ou exécute un autre notebook que le modèle. Inspectez-le (`databricks jobs get <id>`), supprimez-le s'il n'est pas le vôtre (`databricks jobs delete <id>`), puis relancez `preparer`.
- Code 7 avec `étape illisible (Lxx) : …` : une étape du lab est mal formée ou n'est pas encodée en UTF-8 (voir [Format d'un lab](../reference/format-lab.md)) ; aucun notebook de l'apprenant en cours n'est importé.
- Contrôle L04 ou L02 en retard : voir les latences dans [Lancer la lane](lancer-la-lane.md).
