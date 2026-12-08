# Plan : test du groupe tué sans course

> **Pour les agents :** sous-skill requise : superpowers:subagent-driven-development.

**Objectif :** `test_delai_dur_en_temps_mur_groupe_tue` attend (5 s max) la mort du petit-enfant au lieu de la vérifier à l'instant.
**Spec :** `docs/arch/2026-12-08-test-groupe-tue-spec.md`

## Contraintes globales
- Stdlib seulement ; seul `tests/test_cli.py` change.
- La borne de temps `< 2 * 1 + 5` reste inchangée.

## Points de revue
1. Processus vivant : `_mort` renvoie faux après l'échéance. Test `test_mort_faux_pour_un_processus_vivant` (lance `sleep 30`, `_mort(pid, 0.3)` est faux, puis tue et réclame le processus).
2. Processus réclamé : `_mort` vrai. Test `test_mort_vrai_apres_kill` (lance `sleep 30`, le tue, le réclame, `_mort(pid, 1)` est vrai).
3. Zombie (amendement revue) : test `test_mort_vrai_pour_un_zombie` (lance `sleep 30`, le tue sans le réclamer, `_mort(pid, 1)` est vrai ; `skipif` si `/proc/self/stat` absent), puis réclamation du processus. Couvre la branche `Z`, sinon non testée sur macOS.

### Task 1 : helper `_mort` et test réécrit
**Fichiers :** `tests/test_cli.py`.
- [ ] Étape 1 : écrire les deux tests des points de revue ; RED (`_mort` absent).
- [ ] Étape 2 : écrire `_mort(pid: int, delai: float = 5.0) -> bool` (interrogation toutes les 0,05 s ; vrai sur `ProcessLookupError` ou état `Z` lu dans `/proc/<pid>/stat` s'il existe : l'état est le premier champ après la DERNIÈRE `)` de la ligne, `comm` pouvant contenir espaces et parenthèses ; `OSError` à la lecture = processus disparu, on réinterroge) ; remplacer `with pytest.raises(ProcessLookupError): os.kill(...)` par `assert _mort(int(cli_bloquee.read_text()))`. GREEN, suite complète verte, `python3 outils/scan_depot.py` → 0.
- [ ] Étape 3 : commit `test: le test du groupe tué attend la disparition du petit-enfant (course en CI)` + `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
