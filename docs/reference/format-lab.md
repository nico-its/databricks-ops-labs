# Format d'un lab

Référence du dossier `labs/<lab>/` et de `lab.toml`, lus par `outils/lab.py` (`charger_lab`). Exemple minimal : `tests/fixtures/lab-mini/`. Toute erreur de format lève `ErreurFormat` (code de sortie 7).

## Arborescence

```text
labs/<lab>/
  lab.toml                  métadonnées, étapes, droits, contrôles, négatifs
  etapes/NN-<nom>.md        consigne affichée à l'apprenant
  controles/NN.<ext>        contrôle de l'étape NN
  corriges/NN.<ext>         état attendu après l'étape NN
  negatifs/NN-<nom>.<ext>   mauvaise solution plausible
```

| Dossier | Remarque |
|---|---|
| `etapes/` | Chaque fichier doit être listé dans `etapes` ; un fichier listé mais absent est refusé. |
| `controles/` | La sorte se déduit de l'extension : `.sql` = `sql`, `.py` = `notebook`, `.sh` = `sh`, autre = refusé. |
| `corriges/` | Un fichier `NN.*` par contrôle (`NN` sur deux chiffres). Un corrigé absent est refusé. |
| `negatifs/` | Zéro ou plusieurs. Chacun doit exister. |

## `lab.toml`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `id` | oui | Identifiant du lab (`L04`). |
| `titre` | oui | Titre affiché. |
| `jour` | oui | `J1`, `J2`, `J3` ou `plus-loin`. Autre valeur : refusé. |
| `duree_min` | oui | Durée prévue, en minutes. |
| `etapes` | oui | Liste de chemins relatifs vers `etapes/*.md`. |
| `droits` | oui | Liste de droits à accorder à l'apprenant ; `${nom}` est remplacé par `rendre`. |

### `[[controles]]`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `numero` | oui | Numéro du contrôle, unique. |
| `fichier` | oui | Chemin relatif ; l'extension fixe la sorte. |

Résultat attendu d'un contrôle : une valeur qui commence exactement par `OK`, ou par `KO : ` suivi du motif. La lane (hors `outils/lab.py`) applique cette règle.

### `[[negatifs]]`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `script` | oui | Chemin relatif du négatif. |
| `echecs` | oui | Liste non vide de numéros de contrôles qui doivent échouer. Un numéro sans contrôle : refusé. |

## Variables

| Variable | Valeur |
|---|---|
| `${schema}` | `formation.<slug>` |
| `${slug}` | Identifiant de l'apprenant (voir `outils/identite.py`). |
| `${depot_public}` | Dépôt public de la configuration. |

Une variable inconnue lève `ErreurFormat`.
