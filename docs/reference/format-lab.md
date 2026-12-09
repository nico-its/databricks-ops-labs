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
| `etapes/` | Chaque fichier listé dans `etapes` doit exister, sinon refusé ; un fichier non listé est ignoré. |
| `controles/` | La sorte se déduit de l'extension : `.sql` = `sql`, `.py` = `notebook`, `.sh` = `sh`, autre = refusé. |
| `corriges/` | Exactement un fichier `NN.sql`, `NN.py` ou `NN.sh` par contrôle (`NN` sur deux chiffres) ; les autres suffixes (`.bak`) sont ignorés. Absent ou ambigu : refusé. |
| `negatifs/` | Zéro ou plusieurs. Chacun doit exister. |

## `lab.toml`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `id` | oui | Identifiant du lab (`L04`) : majuscules et chiffres seulement, sinon refusé. |
| `titre` | oui | Titre affiché. |
| `jour` | oui | `J1`, `J2`, `J3` ou `plus-loin`. Autre valeur : refusé. |
| `duree_min` | oui | Durée prévue, en minutes. |
| `etapes` | oui | Liste de chemins relatifs vers `etapes/*.md`. |
| `droits` | oui | Liste de droits à accorder à l'apprenant ; `${nom}` est remplacé par `rendre`. |
| `attente_ok_s` | non | Entier ≥ 0 (défaut 0). Quand un contrôle est attendu `OK`, la lane le rejoue toutes les 30 s jusqu'à `OK` ou jusqu'à ce délai (secondes). Pour un contrôle qui lit une table système en retard (`system.query.history`). |

### `[[controles]]`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `numero` | oui | Numéro du contrôle, entier, unique (un doublon est refusé). |
| `fichier` | oui | Chemin relatif ; l'extension fixe la sorte. |

Un contrôle est exécutable tel quel par l'apprenant (collé dans le SQL editor, ou notebook lancé) : il ne contient donc aucune variable de lane `${schema}`, `${slug}` ou `${depot_public}` (refusé : « contrôle avec variable »). La syntaxe shell (`${VAR:-défaut}`) reste permise ; un contrôle `.sh` lit `DEPOT_PUBLIC` avec une valeur par défaut. Il dérive le schéma de `current_user()` avec la même expression que `SLUG_SQL` (`outils/identite.py`). Les variables restent permises dans les corrigés et les négatifs, qui ne servent qu'à la lane.

Résultat attendu d'un contrôle : une valeur qui commence exactement par `OK`, ou par `KO : ` suivi du motif. La lane (hors `outils/lab.py`) applique cette règle.

### `[[negatifs]]`

| Clé | Obligatoire | Rôle |
|---|---|---|
| `script` | oui | Chemin relatif du négatif. |
| `motif` | non | Chaîne non vide. Le négatif doit rendre KO le contrôle visé pour cette raison : la raison (`KO : …`) doit contenir `motif`. Tant que le contrôle est KO pour une autre raison, la lane le rejoue toutes les 30 s jusqu'à `attente_ok_s` (900 s si absent) ; au-delà : code 1, « négatif rouge pour une autre raison ». |
| `echecs` | oui | Liste non vide d'entiers, numéros de contrôles qui doivent échouer. Un numéro sans contrôle : refusé. |

## Étapes et notebook de l'apprenant

`preparer` génère un notebook SQL par lab depuis ses étapes (`outils/cahier.py`) : le texte devient des cellules Markdown, chaque bloc SQL une cellule SQL, et le premier contrôle est recopié tel quel en dernière cellule. Règles d'écriture d'une étape :

- Un bloc qui doit devenir cellule s'ouvre par ```` ```sql ```` exactement. Un bloc SQL à jouer ailleurs (SQL Editor en L02) s'ouvre par ```` ```sql editeur ```` : il reste dans le texte et garde la coloration sur GitHub.
- Un seul jeton est substitué : `<slug>`, écrit ``formation.`<slug>` `` dans les requêtes (accents graves toujours présents). Les autres `<…>` (`<vous>`, `<nom>`, `<à compléter>`…) sont des consignes et restent tels quels. L'ancien jeton `<votre_schéma>` est refusé.
- Une phrase qui contient `<slug>` reste juste après substitution (« Votre identifiant est `<slug>` », pas « `<slug>` est déjà remplacé »).
- Un geste que l'apprenant doit écrire porte `<à compléter>` dans le bloc, avec l'indice en commentaire SQL au-dessus : la cellule échoue tant qu'elle n'est pas remplie.
- La phrase « Contrôle : … » reste de préférence la dernière ligne de l'étape, pour la lecture sur GitHub.
- Pas de balises HTML, de commentaires spéciaux ni de front-matter dans les étapes.

Une étape illisible lève `ErreurFormat` (« étape illisible (Lxx) : … », code 7). Les étapes sont lues en UTF-8 : un fichier dans un autre encodage est aussi une étape illisible.

## Variables

| Variable | Valeur |
|---|---|
| `${schema}` | `formation.<slug>` |
| `${slug}` | Identifiant de l'apprenant (voir `outils/identite.py`). |
| `${depot_public}` | Dépôt public de la configuration. |

Une variable inconnue lève `ErreurFormat`, de même qu'un `${` qui ne forme pas une variable. Il n'existe pas d'échappement : un `${` littéral ne peut pas s'écrire.

Tout chemin (`etapes`, `fichier`, `script`) doit rester dans le dossier du lab : `../` ou un chemin absolu est refusé. `duree_min` est un entier, `droits` une liste de chaînes.
