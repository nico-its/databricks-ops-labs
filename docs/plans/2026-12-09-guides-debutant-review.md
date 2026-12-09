# Revue : guides pas à pas débutant (2026-12-09)

Livrable documentaire (ligne `deliver`) : plan, exécution, tests e2e, CI et `/cso` sans objet ; aucun code modifié.

## Relectures débutant (agent simulé, guide seul)

| Passe | Apprenant | Formateur |
|---|---|---|
| 1 | 5 bloquants, 9 gênants, 11 mineurs | 3 bloquants, 12 gênants, 13 mineurs |
| 2 | 0 bloquant, 5 gênants, 5 mineurs | 0 bloquant, 6 gênants, 4 mineurs |

Après la passe 2, tous les points gênants et les contradictions relevés ont été corrigés.

## Revue `/review`

- **Sous-agents :**
  - exactitude : 4 informatifs ;
  - red-team : 2 critiques, 5 informatifs ;
  - adversariale : 6 informatifs.
- **Voix extérieure :** désactivée (pas de Codex).
- **Critique 1 :** `nettoyer` vide toutes les adresses de `apprenants`, quelle que soit l'étiquette `--session`. Corrigé : le guide le dit en gras et fait relire la liste avant de lancer.
- **Critique 2 :** le clone du jour 2 contient `corriges/`. Corrigé : consigne en L08 et dans « Pour aller plus loin », piège L07 reformulé.
- **Informatifs corrigés :**
  - `cp -n` ;
  - `chmod 600` avant l'édition ;
  - durées et codes 3/5 ;
  - périmètre de `--reinitialiser` ;
  - Python sous Windows ;
  - clone déjà présent ;
  - vérification d'identité avant L09 ;
  - machine arrêtée après une pause.
- **Écartés :**
  - **Page `demarrer-apprenant.md` sans lien entrant :** gardée comme renvoi pour d'éventuels liens externes.
  - **Ligne d'installation Homebrew :** renvoi au site officiel brew.sh.
  - **`-p formation` sur les commandes bundle :** remplacé par la vérification `current-user me`, pour rester aligné sur les étapes et les contrôles.
- **Re-revue ciblée des correctifs :** NO FINDINGS.

## Vérifications

- `python3 -m pytest -q` : 412 passés, 1 ignoré.
- `python3 outils/scan_depot.py` : 0 trouvaille.
- Non vérifié : comportement réel sous Windows et Git Bash.
