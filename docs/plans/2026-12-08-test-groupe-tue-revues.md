# Revues du plan : test du groupe tué

> Date : 2026-12-08 · Plan : `2026-12-08-test-groupe-tue-plan.md` · Spec : `docs/arch/2026-12-08-test-groupe-tue-spec.md`

## Revue CEO (périmètre, mode SCOPE_REDUCTION)

- INFO : périmètre déjà minimal (un fichier de test, stdlib, aucun changement de `outils/cli.py`). Rien à retirer.
- INFO : correctif plus simple examiné (n'attendre que `ProcessLookupError`, 5 s) : écarté, resterait rouge sous un init qui ne réclame pas ; le zombie compté mort coûte 3 lignes.
- INFO : pas de rerun ni de suppression d'assertion : bon choix, la garde du commit f14225d est conservée.

## Revue ingénierie

- Garde conservée : OUI. Un petit-enfant vivant (`sleep 60`) donne `_mort` faux après 5 s, donc le test échoue si le groupe n'est pas tué. Le test 1 du plan le prouve sur `_mort`.
- MOYENNE : l'analyse de `/proc/<pid>/stat` n'était pas précisée ; `comm` peut contenir espaces et `)`. Amendement : état = premier champ après la dernière `)`.
- MOYENNE : la branche zombie n'était testée nulle part (les deux tests réclament le processus). Amendement : test 3, zombie non réclamé, `skipif` sans `/proc`.
- BASSE : course de lecture (le processus est réclamé entre `kill(0)` et l'ouverture de `/proc`). Amendement : `OSError` = disparu, on réinterroge.
- BASSE : réutilisation de PID en 5 s : improbable ; au pire faux rouge, jamais faux vert (garde intacte). Acceptée.
- BASSE : un vrai échec coûte 5 s de plus. Acceptée (ADR-001).

## Amendements appliqués au plan

1. Point de revue 3 : test du zombie.
2. Étape 2 : règle d'analyse après la dernière `)` et traitement d'`OSError`.

## Verdict

Plan approuvé avec amendements appliqués. Aucune décision ouverte.

## GSTACK REVIEW REPORT

| Revue | Statut | Constats |
|---|---|---|
| CEO Review | CLEAR | 0 bloquant, périmètre minimal |
| Eng Review | CLEAR | 2 moyens et 3 bas, amendés ou acceptés |

NO UNRESOLVED DECISIONS
