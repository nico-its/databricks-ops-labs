# Plan (niveau S) : garde system de la lane et test de relance SQL

**Constats** (revue du ship du 2026-12-08, décisions de l'opérateur : corriger les deux) :
1. `outils/lane.py` (`_garde`, `SELECT 1 FROM system.access.audit LIMIT 1` sous le WU) accepte tout code 4 comme « le WU ne lit pas `system.*` ». Un refus d'accès au warehouse (`PERMISSION_DENIED`, CAN_USE manquant) donne aussi 4 : la garde passe alors sans rien prouver.
2. `tests/test_cli.py::test_executer_sql_relance_une_fois_sur_delai` utilise `delai=0.3` : la relance doit démarrer un sous-processus dans ce budget ; fragile sur une machine chargée (1 échec sur 3 vu par un relecteur).

**Spec (S) :**
1. La garde n'accepte que le refus SQL dont le message commence par `[INSUFFICIENT_PERMISSIONS]` (forme mesurée le 2026-12-01, constat « 5 ter »). Tout autre code 4 arrête la lane en code 4 avec `garde system : refus d'accès inattendu (warehouse ? CAN_USE)` suivi du message masqué. Les autres codes gardent leur comportement (`garde system : réponse inattendue`). Décision : vérifier la classe d'erreur plutôt qu'interroger les droits du warehouse (un appel de plus, et la classe suffit à distinguer les deux refus).
2. Le test garde son intention (une seule relance, code 0 puis code 3 après deux délais) avec un budget large : `delai=2`, étape lente `dort: 6`. Décision opérateur : relâchement de délai accepté et consigné.

### Task 1
- [ ] Faux de `tests/test_lane.py` : le refus par défaut porte le message `[INSUFFICIENT_PERMISSIONS] User does not have USE SCHEMA on Schema 'system.access'`.
- [ ] RED : `test_garde_system_refus_warehouse_arrete` (code 4 avec message `PERMISSION_DENIED: ... CAN_USE` → la lane s'arrête en 4, « garde system : refus d'accès inattendu » dans les étapes, aucun contrôle lancé) ; le test existant `test_garde_system_passe_seulement_sur_code_4` reste vert.
- [ ] GREEN : modifier `_garde` dans `outils/lane.py`.
- [ ] Test de relance SQL : `delai=2`, `dort: 6` aux deux scénarios.
- [ ] Suite verte (`/usr/bin/env python3 -m pytest -q`), `python3 outils/scan_depot.py` → 0.
- [ ] Commits : `fix: la garde system de la lane n'accepte que le refus INSUFFICIENT_PERMISSIONS` puis `test: budget de 2 s pour le test de relance SQL (fragile sous charge)`.
