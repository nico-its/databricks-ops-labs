# Pourquoi une lane de preuve

Un lab qu'on n'a testé qu'en admin passe presque toujours : l'admin a tous les droits. L'apprenant, lui, bute sur un `INSUFFICIENT_PERMISSIONS` en plein cours. La lane existe pour éviter cela.

## Le problème

Une consigne peut être correcte et pourtant irréalisable avec les droits réels d'un apprenant. Un contrôle peut aussi rendre `OK` à vide, ou ne rien vérifier. Les deux défauts ne se voient qu'en rejouant le lab avec la bonne identité.

## L'approche

```text
formateur (admin) --preparer--> schéma, droits, données, vues, notebooks
        |
        +-- lane : remise à neuf du WU -> corrigé (sous WU) -> contrôle = OK
                                       -> négatif (sous WU) -> contrôle = KO (motif attendu)
```

- **Identité non admin.** La lane joue tout sous un service principal du seul groupe `users`. Une garde refuse de démarrer si ce profil n'est pas `email_wu` ou si `email_wu` est aussi un apprenant (la lane remet ses objets à neuf), si ce profil est admin, ou s'il lit `system.access.audit` en direct (faux vert possible). Les labs de trace lisent donc une vue prévue à cet effet.
- **Négatifs.** Chaque lab porte au moins une mauvaise solution plausible. Si le contrôle reste `OK`, il ne contrôle rien.
- **Attente bornée.** Les tables système arrivent en retard (`attente_ok_s`) : la lane réessaie toutes les 30 s au lieu de dormir un temps fixe.
- **Remise à neuf.** Chaque lab repart d'un état connu : un lab ne dépend pas du précédent.

## Compromis

- La preuve coûte du temps : jusqu'à 15 min pour L04 et L02.
- Le secret du WU expire tous les 90 jours.
- Les labs ne sont éprouvés que sur ce workspace et cette CLI (1.28.0 minimum).

## Limites connues

- Les notebooks du dépôt et les contrôles vivent dans `/Workspace/formation`, où `preparer.py` donne `CAN_READ` au groupe `users`. Sur ce workspace, la racine `/Workspace` donne pourtant `CAN_MANAGE` à `users`, et ce droit hérité ne se retire pas : un apprenant peut encore modifier ces notebooks. Le job de L07 tourne sous l'identité de l'apprenant (`run_as`) et son notebook refuse une table ou un schéma hors périmètre : modifier le notebook ne donne donc aucun droit de plus. Un apprenant peut toutefois modifier le notebook qu'un autre lance.
- Le contrôle de L02 vérifie un `SHOW` sur le warehouse : le texte des requêtes est masqué pour un service principal, on ne peut donc pas contrôler le texte exact.
- La cible `dev` du bundle de L09 est sans `mode: development` : les objets déployés n'ont pas le préfixe `[dev]`.

Voir aussi : [Lancer la lane](../howto/lancer-la-lane.md), [Format d'un lab](../reference/format-lab.md), [Constats sur le workspace](../reference/constats-workspace.md).
