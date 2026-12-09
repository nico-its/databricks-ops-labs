# ADR-0002 : un notebook par lab, généré depuis les étapes, dans le dossier personnel de l'apprenant

**Date** : 2026-12-09
**Statut** : accepted
**Décideurs** : opérateur du parcours Databricks Ops (décisions du 2026-12-09 : option « corrections rapides puis notebook par lab », pédagogie mixte, L07 « garder + avertir ») ; revues CEO, ingénierie, code et sécurité du 2026-12-09

## Contexte

Un agent jouant un apprenant débutant a jugé les labs difficiles sans formateur. Il n'avait aucune porte d'entrée, ne trouvait pas les contrôles (`controles/01.sql` n'était publié nulle part) et devait remplacer `<votre_schéma>` à la main. L'opérateur voulait le geste Microsoft Learn : ouvrir un notebook et le dérouler. La restriction de la racine du 2026-12-08 laissait `CAN_READ` aux apprenants sur `/Workspace/formation`, ce qui ne permet ni d'exécuter ni de cloner un notebook : les contrôles de L06 et L07 n'étaient plus lançables depuis l'interface. La preuve par lane (ADR-0001) et l'absence de valeur ITS dans le dépôt public devaient rester intactes.

## Décision

`outils/cahier.py` génère, pour chaque lab, un notebook SQL au format source à partir de `etapes/*.md` : un bloc ```` ```sql ```` devient une cellule, le reste du texte une cellule Markdown, et le contrôle du lab est recopié à l'octet en dernière cellule. `preparer` y substitue `<slug>` au moment de l'import. Il dépose le notebook dans `/Users/<email>/formation/`, sans `--overwrite`, et donne `CAN_MANAGE` à l'apprenant sur ce dossier. `nettoyer` et `--reinitialiser` suppriment ce dossier. `lane.py` ne change pas. La pédagogie est mixte : les labs d'observation sont pré-remplis, et le geste-objectif s'écrit `<à compléter>` dans l'étape même (L04, L05, L07).

## Options écartées

### Option 1 : publier les contrôles SQL sous `/Workspace/formation`, garder le format
- **Avantages** : 5 lignes dans `preparer`, aucun nouveau module.
- **Inconvénients** : avec `CAN_READ`, l'apprenant ne peut pas lancer ces notebooks ; il copie toujours le SQL et remplace le slug à la main.
- **Pourquoi non** : ne lève pas le blocage principal et ne donne pas le format Microsoft Learn.

### Option 2 : donner `CAN_RUN` à `users` sur `/Workspace/formation`
- **Avantages** : les contrôles publiés redeviennent lançables.
- **Inconvénients** : l'apprenant ne peut toujours pas modifier une cellule, donc aucun « à compléter » possible ; la garde du dossier doit être assouplie.
- **Pourquoi non** : le notebook doit être modifiable par l'apprenant, ce qui impose son dossier personnel.

### Option 3 : notebooks versionnés à la main, ou un notebook par jour
- **Avantages** : mise en forme libre (version à la main) ; un seul objet par jour.
- **Inconvénients** : deux sources par lab à garder en phase, et un slug à remplacer par l'apprenant ; avec un notebook par jour, « Run all » bloque sur l'attente de L04 et l'unité ne correspond plus au lab prouvé.
- **Pourquoi non** : la génération à l'import garde une seule source et ne versionne aucune valeur réelle.

### Option 4 : masquer le contrôle de L07 (`%run` du contrôle publié)
- **Avantages** : la réponse du diagnostic ne se lit pas en bas du notebook.
- **Inconvénients** : le contrôle reste lisible sur GitHub et dans `/Workspace/formation` ; l'affichage de la sortie par `%run` n'a pas été vérifié.
- **Pourquoi non** : l'opérateur a choisi de garder la recopie et d'avertir dans l'étape.

## Conséquences

### Positives
- L'apprenant atteint sa première cellule en quelques clics. Il n'a ni regex ni remplacement manuel à faire. Le débutant simulé passe de « difficile » à « fluide » de L01 à L07 et sur L11.
- Les contrôles de L06 et L07 sont de nouveau lançables : ils rendent `KO` sur un workspace vierge et `OK` après le corrigé (vérifié sur le workspace réel le 2026-12-09).
- La preuve ne change pas : `lane.py --tous` est VERT sur les 10 labs. Un test vérifie que la dernière cellule est identique au contrôle prouvé.
- Aucune valeur réelle n'est versionnée : le notebook substitué n'existe que dans un répertoire temporaire, puis dans le workspace.

### Négatives
- Un apprenant déjà servi garde l'ancienne version d'un notebook après une correction d'étape, jusqu'à `--reinitialiser` (dette dans `TODOS.md`).
- Les cellules pré-remplies ne sont prouvées que par la vérification réelle (L01, L03, L11), pas à chaque lane (dette dans `TODOS.md`).
- `nettoyer` efface le travail de l'apprenant, ainsi qu'un dossier `formation` qu'il aurait créé lui-même dans son Home.
- Chaque remise à neuf de la lane réimporte 10 notebooks du WU : la lane complète dure environ 45 min.

### Risques
- Les messages de la CLI (`already exists`, `doesn't exist`) sont reconnus sur leur texte. Une nouvelle version de la CLI pourrait les changer. Ils sont relevés dans `docs/reference/constats-workspace.md`.
- L08 et L09 restent des labs terminal : leur notebook n'est qu'un guide, et leur contrôle se lance au terminal.

Sources : `docs/arch/2026-12-09-notebooks-apprenant-spec.md` (ADR-001 à ADR-005), `docs/plans/2026-12-09-notebooks-apprenant-*.md`.
