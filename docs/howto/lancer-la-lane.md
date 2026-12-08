# Comment lancer la lane de preuve

Vous allez rejouer un lab (ou tous) sous l'identité du WU de test et lire le verdict.

## Prérequis

Une session préparée, à jour après le dernier `git pull` ([Préparer une session](preparer-une-session.md)).

## Étapes

1. Un lab :

   ```bash
   caffeinate -i python3 outils/lane.py labs/L04-grants-audit
   ```

   Tous les labs : `caffeinate -i python3 outils/lane.py --tous`. `caffeinate -i` est nécessaire sur macOS : la mise en veille arrête les minuteurs d'attente.
2. Lisez la ligne de verdict : `<lab>: VERT (code 0, … s)` ou `<lab>: ROUGE (code N, … s)`, suivie d'une ligne par étape en échec. La dernière ligne donne le chemin du rapport JSON, écrit dans `rapports/` (ignoré par Git).
3. Pour coller un résumé dans une PR publique, utilisez le rapport : les secrets, hôtes et UUID y sont masqués. Les identifiants de warehouse (16 caractères hexadécimaux) ne le sont **pas** : relisez le résumé, ou passez-le au scan (`python3 outils/scan_depot.py --stdin`), avant de le coller.

## Latences à attendre

| Lab | Cause | Attente |
|---|---|---|
| L04 | `system.access.audit` en retard : mesuré une fois à 5-7 min | la lane réessaie toutes les 30 s, jusqu'à 15 min |
| L02 | `system.query.history` en retard : environ 5-6 min | même mécanisme, jusqu'à 15 min |
| L09 | déploiement du bundle | jusqu'à 5 min |
| Contrôles notebook | démarrage serverless | 25 à 60 s chacun |

## Vérification

Code de sortie 0 = tout vert. Sinon le premier code non nul est renvoyé.

## Dépannage

| Code | Sens |
|---|---|
| 1 | contrôle ou négatif rouge (« négatif rouge pour une autre raison » : le contrôle échoue, mais pas pour le motif attendu) |
| 3 | délai dépassé : le run notebook ou l'instruction SQL en cours est annulé côté Databricks, sans relance de la soumission SQL |
| 4 | droit refusé, ou garde de sécurité : WU admin, WU qui lit `system.*`, profil WU qui n'est pas `email_wu`, ou `email_wu` présent parmi les apprenants. Avec `garde system : refus d'accès inattendu (warehouse ? CAN_USE)` : la lecture de `system.access.audit` a été refusée pour une autre raison que `[INSUFFICIENT_PERMISSIONS]`, souvent le WU sans `CAN_USE` sur le warehouse |
| 5 | dépendance absente : table ou schéma introuvable, CLI `databricks` absente ou trop ancienne |
| 7 | configuration ou format de lab invalide, réponse inattendue de la CLI, ou plantage de l'outillage |

Tests de l'outillage : `python3 -m pytest -q`. Scan de confidentialité : `python3 outils/scan_depot.py` (0 = propre, 6 = trouvaille, 7 = fichier passé en argument illisible).
