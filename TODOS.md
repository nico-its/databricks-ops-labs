# TODOS

Éléments reportés en v2 par la revue CEO du 2026-12-01.

- **L10** : version d'environnement serverless (la v1 arrive en fin de support le 2027-03-12).
- **L12** : coût par `system.billing`.
- **Démo L13** : service principal en run-as.

Reportés par la revue finale de la branche (2026-12-02) :

- **CI** : actions GitHub épinglées par tag, pas par SHA.
- **`executer_cmd`** : la relance sur délai rejoue aussi les commandes qui créent (`jobs create` peut créer deux jobs) ; réserver la relance aux lectures ou vérifier avant de rejouer.
- **L04 (b)** : la consigne n'est pas reliée au groupe `account users` (le droit accordé n'est pas contrôlé sur ce groupe).
- **L11** : l'historique de la table est conservé après `CREATE OR REPLACE` ; repartir d'une table neuve (`DROP` puis `CREATE`).
- **L11, consignes** : désactiver le cache de résultats avant de mesurer, garder les valeurs *Files read* et *Bytes read* du Query profile, dire où trouver *Query History*.
- **`nettoyer.py`** : laisse `CAN_USE` sur le warehouse, `USE CATALOG formation` et les droits sur `formation.commun` des apprenants.
