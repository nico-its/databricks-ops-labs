# Dossier de formation en lecture seule pour les apprenants

> État du document : brouillon
> Auteur : auto (Claude), pour le formateur
> Date : 2026-12-08
> Périmètre : `outils/preparer.py` (`_notebooks`), `tests/faux_workspace.py`, `tests/test_preparer.py`, `docs/howto/preparer-une-session.md`, `docs/reference/constats-workspace.md`, `TODOS.md`
> Niveau : S
> Documents liés : revue finale du ship (2026-12-08, constat red team p3#1), `docs/arch/2026-12-08-garde-job-l07-spec.md`

## Historique des révisions

| Date | Résumé du changement | Besoin à l'origine |
| --- | --- | --- |
| 2026-12-08 | Première version | Notebook partagé de L07 et contrôles modifiables par les apprenants |

## Grille de relecture

- [ ] Chap. 1 : objectifs vérifiables, parties prenantes
- [ ] Chap. 2 : contraintes avec impact
- [ ] Chap. 3 : frontière et interfaces
- [ ] Chap. 4 : stratégie reliée aux objectifs et contraintes
- [ ] Chap. 5 : schéma, emplacements
- [ ] Chap. 6 : chemin principal et chemin d'échec
- [ ] Chap. 9 : au moins 3 ADR avec conséquence négative
- [ ] Chap. 11 : risques P0/P1 avec responsable et vérification
- [ ] Chap. 12 : sigles définis

---

## 1. Introduction et objectifs

### 1.1 Contexte et problème

La racine `/` du workspace de formation donnait `CAN_MANAGE` au groupe `users` en droit direct, et tout dossier en héritait (constat du 2026-12-02). Le `CAN_READ` que `preparer` pose sur `/Workspace/formation` ne retirait donc rien. Un apprenant A pouvait réécrire `/Workspace/formation/notebooks/l07_ingestion` : le job l07 de l'apprenant B, qui tourne sous B (`run_as`), exécutait alors le code de A avec les droits de B. Il pouvait aussi réécrire `l06_tache`, que le job L06 de B exécute sous B, et les contrôles publiés (auto-notation, code exécuté sous le WU pendant la lane).

Le 2026-12-08, avec l'accord de l'opérateur, l'admin a passé `users` en `CAN_READ` sur la racine. Sur le workspace réel, le WU de test ne peut plus écrire sous `/Workspace/formation` (« does not have Manage permissions ») ni à la racine. Il écrit toujours dans son dossier personnel et dans `/Workspace/Shared`, qui a son propre droit direct. Ce réglage est global et peut être défait par n'importe quel admin : l'outillage doit le vérifier à chaque préparation, sinon la faille revient sans bruit.

### 1.2 Objectifs

- Faire refuser à `preparer` (code 4) un workspace où un principal autre que le groupe `admins` a sur `/Workspace/formation` un droit effectif autre que `CAN_READ`, hérité ou direct.
- Faire ce contrôle avant l'import des notebooks et la création des jobs, pour ne rien publier dans un dossier ouvert.
- Nommer dans le refus le principal, le droit et le remède (la commande qui restreint la racine).
- Documenter le prérequis dans le guide de préparation et mettre à jour le constat et `TODOS.md`.

### 1.3 Hors objectifs

- Restreindre la racine depuis l'outillage : réglage global, décision de l'admin, laissée à une commande documentée.
- Déplacer le code de L06/L07 hors du workspace (volume UC, `git_source`) : option écartée par l'opérateur.
- Protéger `/Workspace/Shared` : les labs n'y publient plus rien.
- Garder les dossiers personnels contre leur propre propriétaire.

### 1.4 Objectifs qualité

| Priorité | Objectif qualité | Scénario vérifiable |
| --- | --- | --- |
| P0 | Aucune préparation sur un dossier modifiable par les apprenants | ACL effective avec `users` en `CAN_MANAGE` hérité : `preparer` renvoie 4, aucun `workspace import` ni `jobs create` envoyé |
| P0 | Aucun faux refus sur le workspace restreint | Passage réel de `preparer` après la restriction : code 0 |
| P1 | Refus diagnosticable | La ligne de journal nomme le principal, le droit, et la commande de remède |
| P2 | Réponse inattendue traitée | `permissions get` sans `access_control_list` : code 7 |

### 1.5 Parties prenantes

| Partie prenante | Préoccupation | Ce qu'elle attend du document |
| --- | --- | --- |
| Formateur | Savoir pourquoi la préparation s'arrête et la corriger | Code 4, message, commande de remède |
| Apprenants | Leur identité ne peut pas servir à un autre | Garantie que le code partagé n'est pas modifiable par eux |
| Admin du workspace | Comprendre le réglage global demandé | Le prérequis et ses effets (dossiers personnels et `Shared` intacts) |

---

## 2. Contraintes d'architecture

| Type | Contrainte | Impact |
| --- | --- | --- |
| Technique | Stdlib + CLI `databricks` via `_json` / `_cmd` | ACL lue par `permissions get directories <id> -o json` |
| Environnement | `permissions set` ne remplace que les droits directs ; les droits hérités figurent dans `all_permissions` avec `inherited: true` | Le contrôle porte sur `all_permissions`, pas sur la liste posée |
| Convention | Code 4 = garde de sécurité | Refus en 4, sans nouveau code (comme ADR-003 de la garde l07) |
| Convention | Journal à un niveau (`journal`) | `not-architecture-shaping` |
| Processus | Faux workspace pour les tests | Le faux doit répondre à `permissions get directories` (ACL saine par défaut, ACL ouverte sur demande) |

---

## 3. Contexte et périmètre

### 3.1 Frontière

La garde vit dans l'étape `_notebooks` de `preparer`, après la pose de l'ACL directe et avant tout import.

- Elle fournit : accepter ou refuser le dossier de formation.
- Elle ne fournit pas : la modification de la racine, la garde des autres dossiers.

### 3.2 Interfaces externes

| Objet externe | Type | Entrée | Sortie | Interface/canal | Exigence |
| --- | --- | --- | --- | --- | --- |
| API Permissions | API externe | id du dossier | `{access_control_list:[{group_name\|user_name\|service_principal_name, all_permissions:[{permission_level, inherited}]}]}` | `databricks permissions get directories <id> -o json` (profil formateur) | sortie non JSON ou clé absente → 7 |
| Formateur | Utilisateur | `preparer.py` | code, journal | stdio | remède cité |

### 3.3 Dans le périmètre

- Lecture et contrôle de l'ACL effective de `/Workspace/formation`.
- Refus en code 4 avant tout import.
- Tests, faux workspace, guide, constat, `TODOS.md`.

### 3.4 Hors périmètre

Voir 1.3.

---

## 4. Stratégie de solution

| Objectif / contrainte | Stratégie | Détails |
| --- | --- | --- |
| P0 aucune préparation sur dossier ouvert | Lire l'ACL effective après le `set` et refuser tout droit non-lecture d'un principal autre que `admins` | §5.2, ADR-001 |
| P0 aucun faux refus | Autoriser explicitement le groupe `admins` ; accepter `CAN_READ` hérité ou direct | ADR-002 |
| P1 refus diagnosticable | Journal : principal, droit, `inherited`, commande `databricks permissions set directories 0 …` | §6.2 |
| Héritage invisible au `set` | Lire `all_permissions` | §2 |
| Code 4 | `Echec(4)` | ADR-003 |

---

## 5. Vue des blocs

### 5.1 Niveau 1

```mermaid
flowchart LR
  N[_notebooks] --> S[permissions set ACL_DOSSIER]
  N --> G[_verifier_dossier_ferme]
  G --> CLI[(permissions get directories)]
  N --> I[workspace import]
```

| Nom | Responsabilité | Interface | Dépendances | Exigence | Emplacement | Risque |
| --- | --- | --- | --- | --- | --- | --- |
| `_notebooks` | Créer le dossier, poser l'ACL, vérifier, importer | `(cfg) -> None` | `_verifier_dossier_ferme` | aucun import si refus | `outils/preparer.py:155` | Faible |
| `_verifier_dossier_ferme` | Refuser un droit effectif non-lecture hors groupe `admins` | `(cfg, id_) -> None`, `Echec(4)`, `Echec(7)` | `_json`, `_champ`, `_inattendu` | 1 appel CLI | `outils/preparer.py` (nouveau) | Moyen (faux refus) |

### 5.2 Niveau 2

1. `permissions get directories <id> -o json` → `access_control_list` (via `_champ`, sinon 7).
2. Pour chaque entrée : principal = `group_name`, `user_name` ou `service_principal_name`. Ignorer `group_name == "admins"` (pas d'exemption pour le formateur : `permissions set` remplace les droits directs, il n'a donc aucune entrée directe ; il est admin).
3. Pour les autres, tout `permission_level` de `all_permissions` différent de `CAN_READ` est un refus : journal `dossier /Workspace/formation ouvert : <principal> a <niveau> (hérité|direct) ; restreindre la racine : databricks permissions set directories 0 --json '<ACL>'`, puis `Echec(4)`.

---

## 6. Vue d'exécution

### 6.1 Chemin principal

`mkdirs` → `get-status` → `permissions set` → `permissions get` (users : `CAN_READ` direct et hérité ; admins : `CAN_MANAGE`) → accepté → imports.

### 6.2 Chemin d'échec : droit hérité ouvert

1. `permissions get` montre `users` avec `CAN_MANAGE` hérité.
2. Journal avec principal, niveau, origine et commande de remède.
3. `Echec(4)` : `preparer` renvoie 4 ; aucun import, aucun job.
4. Le formateur fait restreindre la racine, puis relance.

---

## 7. Vue de déploiement

> Sans objet : script local (niveau S). Le prérequis (racine restreinte) est appliqué une fois par l'admin, documenté dans le guide.

## 8. Concepts transverses

> Sans objet en chapitre : journal et codes suivent les conventions existantes.

---

## 9. Décisions d'architecture

### ADR-001 : restreindre la racine plutôt que déplacer le code hors du workspace

- **Statut** : acceptée (décision de l'opérateur, 2026-12-08)
- **Contexte** : sur ce workspace, tout dossier hérite du droit de la racine ; aucun dossier sous `/Workspace` n'est protégeable tant que la racine donne `CAN_MANAGE` à `users`.
- **Décision** : l'admin passe `users` en `CAN_READ` sur `/` ; l'outillage vérifie l'effet.
  - Option écartée A : code de L06/L07 dans un volume UC en lecture seule (`spark_python_task`). Pourquoi : nouveau type de tâche, consignes L06 et L07 réécrites, contrôles toujours exposés.
  - Option écartée B : `git_source` épinglé. Pourquoi : dépôt privé jusqu'au passage en public, identifiants Git par apprenant.
- **Conséquences** :
  - Positive : une correction couvre L06, L07, les contrôles et les dossiers de la lane ; vérifiée sur le workspace réel.
  - Négative : réglage global du workspace ; les utilisateurs ne créent plus d'objets à la racine (ils gardent leur dossier personnel et `Shared`).

### ADR-002 : liste d'autorisation limitée au groupe admins, lecture seule pour tous les autres

- **Statut** : proposée
- **Contexte** : l'ACL effective contient au moins `users` et `admins` ; un admin individuel peut y figurer.
- **Décision** : seul le groupe `admins` peut avoir plus que `CAN_READ`.
  - Option écartée A : vérifier seulement le groupe `users`. Pourquoi : un autre groupe ou un apprenant nommé avec `CAN_EDIT` rouvrirait la faille.
  - Option écartée B : n'accepter aucun droit au-delà de la lecture, même pour les admins. Pourquoi : le dossier ne pourrait plus être géré.
- **Conséquences** :
  - Positive : toute ouverture, quel que soit le principal, est refusée.
  - Négative : un droit direct nommé (formateur ou autre) provoque un refus ; `permissions set` le retire, et le formateur est admin.

### ADR-003 : vérifier sans corriger, code 4

- **Statut** : proposée
- **Contexte** : la correction est globale et appartient à l'admin ; l'outillage tourne avec un profil admin et pourrait la faire en silence.
- **Décision** : refuser en code 4 avec la commande de remède, sans modifier la racine.
  - Option écartée A : `preparer` restreint la racine lui-même. Pourquoi : changement global caché dans une préparation de session.
  - Option écartée B : simple avertissement. Pourquoi : la faille est une élévation entre apprenants ; continuer serait la publier.
- **Conséquences** :
  - Positive : la décision globale reste visible et humaine.
  - Négative : un workspace neuf demande une commande manuelle avant la première préparation.

---

## 10. Exigences de qualité

> Sans objet en chapitre (niveau S) : les scénarios du 1.4 sont la référence d'acceptation, chacun couvert par un test dans `tests/test_preparer.py`, plus un passage réel de `preparer` (code 0) et la lane L07.

---

## 11. Risques et dette technique

### 11.1 Risques

| Risque | Déclencheur | Impact | Atténuation | Vérification | Responsable | Priorité |
| --- | --- | --- | --- | --- | --- | --- |
| Faux refus sur le workspace restreint | Une entrée inattendue (autre groupe système) a un droit non-lecture | Préparation bloquée | Message nommant le principal ; ACL réelle relevée le 2026-12-08 (users, admins) | Passage réel de `preparer`, code 0 | Formateur | P1 |
| Racine rouverte par un admin | Changement manuel du réglage global | Faille de retour | La garde refuse à chaque préparation | Test : ACL héritée ouverte → 4 | Formateur | P1 |
| Une ACL refermée après la préparation | Racine rouverte pendant une session | Faille pendant la session | Hors objectif ; la lane n'appelle pas `preparer` (elle appelle `reinitialiser`, `outils/lane.py:110`) : l'exposition des contrôles est bornée par leur réimport juste avant chaque jeu (`outils/lane.py:50-52`) et par le `preparer` de la session suivante | — | Formateur | P2 |

### 11.2 Dette technique

Cette solution n'ajoute aucune dette technique.

---

## 12. Glossaire

| Terme | Sens | Synonymes / anglais | Où |
| --- | --- | --- | --- |
| ACL | Liste des droits d'un objet | access control list | §1.1 |
| ACL effective | Droits directs et hérités (`all_permissions`) | effective permissions | §2 |
| WU | Utilisateur du workspace non admin | workspace user | §1.1 |
| UC | Unity Catalog | — | ADR-001 |
| CLI | Outil `databricks` en ligne de commande | — | §2 |
| SCIM | API d'identité (`current-user me`) | — | §3.2 |
