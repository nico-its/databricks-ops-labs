# Test du groupe tué : attendre la disparition du petit-enfant

> État : brouillon · Date : 2026-12-08 · Niveau : S · Périmètre : `tests/test_cli.py`

## 1. Contexte et objectif

`test_delai_dur_en_temps_mur_groupe_tue[<lambda>1]` a échoué une fois en CI (run 48063965672, push de b1f7b4d : « DID NOT RAISE ProcessLookupError ») et réussi sur le run pull_request du même commit (48063976742) et 25 fois sur 25 en local. Le test envoie le signal 0 au petit-enfant `sleep 60 &` juste après que `_lancer` a tué le groupe : le petit-enfant, rattaché à init après la mort du shell, peut ne pas être encore réclamé (zombie) à cet instant sur le runner Linux.

Objectif : le test vérifie toujours que le petit-enfant est tué, sans dépendre du moment où init le réclame.

## 2. Contraintes

- Ne pas affaiblir la garde : le test doit toujours échouer si le groupe n'est pas tué (petit-enfant vivant au-delà du délai d'attente).
- Pas de dépendance hors stdlib ; Linux (CI) et macOS (poste).

## 3. Solution

Une fonction de test `_mort(pid, delai=5.0) -> bool` : interroge toutes les 0,05 s jusqu'à `delai` ; vrai dès que `os.kill(pid, 0)` lève `ProcessLookupError`, ou que `/proc/<pid>/stat` existe avec l'état `Z` (zombie : tué, pas encore réclamé). Le test remplace `pytest.raises(ProcessLookupError)` par `assert _mort(pid)`.

## 9. Décisions

### ADR-001 : attendre avec échéance plutôt que relancer le test
- **Décision** : attente bornée (5 s) et zombie compté comme mort.
  - Écartée A : `pytest-rerunfailures`. Pourquoi : dépendance, et masque une vraie régression.
  - Écartée B : supprimer l'assertion. Pourquoi : retire la preuve que le groupe est tué (garde du commit f14225d).
- **Conséquences** : positive, plus de faux rouge ; négative, un échec réel prend 5 s de plus à s'afficher.

### ADR-002 : zombie = mort
- **Décision** : un processus à l'état `Z` a reçu SIGKILL et ne tourne plus ; seul son parent adoptif tarde à le réclamer.
  - Écartée : n'attendre que `ProcessLookupError`. Pourquoi : sous un init qui ne réclame pas (conteneur sans init), le test resterait rouge à tort.
- **Conséquences** : négative, sur macOS `/proc` n'existe pas : seul `ProcessLookupError` compte (le comportement local actuel, 25/25).

### ADR-003 : garder la vérification du temps écoulé inchangée
- **Décision** : la borne `< 2 * 1 + 5` reste ; l'attente ajoutée vient après.
  - Écartée : élargir la borne. Pourquoi : c'est la garde du délai en temps mur.
- **Conséquences** : négative, aucune.

## 11. Risques

| Risque | Impact | Atténuation | Vérification | Responsable | Priorité |
|---|---|---|---|---|---|
| Le test passe alors que le groupe n'est pas tué | Régression masquée | `_mort` renvoie faux pour un processus vivant au-delà de 5 s | Test de `_mort` sur un `sleep` vivant : faux | Formateur | P1 |

## 12. Glossaire

| Terme | Sens |
|---|---|
| Zombie | Processus terminé que son parent n'a pas encore réclamé (`waitpid`) |
| CI | Intégration continue GitHub Actions (`ci.yml`) |
