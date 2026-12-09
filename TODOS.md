# TODOS

Éléments reportés en v2 par la revue CEO du 2026-12-01.

- **L10** : version d'environnement serverless (la v1 arrive en fin de support le 2027-03-12).
- **L12** : coût par `system.billing`.
- **Démo L13** : service principal en run-as.

Reportés par la revue finale de la branche (2026-12-02) :

- **CI** : actions GitHub épinglées par tag, pas par SHA.
- **L04 (b)** : la consigne n'est pas reliée au groupe `account users` (le droit accordé n'est pas contrôlé sur ce groupe).
- **L11** : l'historique de la table est conservé après `CREATE OR REPLACE` ; repartir d'une table neuve (`DROP` puis `CREATE`).
- **L11, consignes** : désactiver le cache de résultats avant de mesurer, garder les valeurs *Files read* et *Bytes read* du Query profile, dire où trouver *Query History*.
- **`nettoyer.py`** : laisse `CAN_USE` sur le warehouse, `USE CATALOG formation` et les droits sur `formation.commun` des apprenants.

Reportés par la revue avant atterrissage (2026-12-03) :

- ~~**ACL effective de `/Workspace/formation`** : `users` hérite peut-être `CAN_MANAGE` de la racine du workspace ; un apprenant pourrait alors modifier les notebooks et contrôles partagés. Vérifier l'ACL effective (`permissions get directories`) sur le workspace réel ; si l'héritage s'applique, donner à chaque apprenant sa copie des notebooks ou republier les contrôles juste avant la lane.~~ **Résolu (2026-12-08)** : racine restreinte (`users` `CAN_READ`) et garde de `preparer` (code 4 si le dossier est modifiable par un autre principal que `admins`).

Reportés par la revue finale du ship (2026-12-08), à traiter avant la fusion et le passage en public :

- ~~**P1 — Notebook l07 modifiable par les apprenants** : la racine `/Workspace` donne `CAN_MANAGE` à `users`, hérité partout (constat du 2026-12-02, `docs/reference/constats-workspace.md`). Un apprenant peut réécrire `/Workspace/formation/notebooks/l07_ingestion` ; le job l07 d'un autre apprenant exécute alors ce code sous l'identité de sa victime (`run_as`). La garde sur le créateur du job ne couvre pas ce cas. Servir le code depuis une source non modifiable par les apprenants (fichier dans un volume UC en READ seulement, ou `git_source` épinglé) et garder cette source dans `_job_id`. Le point « ACL effective de `/Workspace/formation` » ci-dessus est donc confirmé.~~ **Résolu (2026-12-08)** : racine restreinte (`users` `CAN_READ`) et garde de `preparer` (code 4 si le dossier est modifiable par un autre principal que `admins`).
- ~~**P1 — Contrôles publiés modifiables** : même cause pour `/Workspace/formation/controles` et le dossier de la lane (auto-notation, code exécuté sous le WU). La lane doit réimporter le contrôle depuis le dépôt juste avant de le jouer, ou lire une source non modifiable.~~ **Résolu (2026-12-08)** : racine restreinte (`users` `CAN_READ`) et garde de `preparer` (code 4 si le dossier est modifiable par un autre principal que `admins`).
- **P2 — `executer_sql` peut rejouer une requête** : après un délai de sondage, la relance part même si l'annulation a échoué (L04, INSERT). Ne relancer que si l'état est CANCELED.
- **P2 — Budget des corrigés L06 et L07** : les corrigés attendent jusqu'à 2 × 540 s, au-delà du `delai` de 600 s d'`executer_notebook` ; lane rouge possible au démarrage à froid du serverless.
- **P2 — `supprimer_objets`** : supprime les jobs `l06/l07/l09-<slug>` par leur nom sans vérifier leur créateur ; préfixe `/Users/<email>/` comparé en respectant la casse pour les dossiers Git.
- **P3 — `jobs submit` sans `idempotency_token`** : un délai sur la soumission laisse un run sans id (borné par `timeout_seconds`).
- **P3 — Lab sans contrôle accepté** : `controles = []` donne une lane verte ; `--tous` sans lab rend 0. `.databricks/` absent du `.gitignore` (état local du bundle L09).
- **P3 — Garde du dossier de formation, objets enfants** : `_verifier_dossier_ferme` lit l'ACL de `/Workspace/formation`, pas celle de chaque notebook ou contrôle. Relevé du 2026-12-08 : 0 objet ouvert sur 10 ; seul un admin peut désormais poser un droit direct. Étendre la garde aux objets importés si un cas apparaît.

Reportés par la spec des notebooks apprenant (2026-12-09) :

- **Notebook non rafraîchi après correction d'étape** : un apprenant déjà servi garde l'ancienne version jusqu'à `--reinitialiser`. Ajouter une option `--rafraichir` quand une correction en cours de session devient fréquente.
- **Cellules pré-remplies non prouvées par la lane** : la lane joue les contrôles du dépôt, pas le notebook ; une coquille dans une cellule passe la lane. À traiter quand la lane saura jouer un notebook comme corrigé (phase 2).
- **Home d'un apprenant jamais connecté** : `workspace mkdirs /Users/<email>/formation` peut créer le Home au nom de l'admin (revue sécurité du 2026-12-09, B1). Non vérifié : la configuration réelle ne compte que le WU. Vérifier à la première session avec un vrai apprenant ; si le Home est créé, refuser (code 4) un Home absent au lieu de le créer.
