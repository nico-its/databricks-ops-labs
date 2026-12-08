# ADR-0001 : labs Databricks AWS prouvés par une lane sous identité non admin

**Date** : 2026-12-08
**Statut** : accepted
**Décideurs** : opérateur du parcours Databricks Ops (décisions du 2026-11-25 et du 2026-12-01), revues CEO et ingénierie du 2026-12-01 et du 2026-12-08

## Contexte

Le parcours Ops de 3 jours sur Databricks AWS a besoin de labs que les apprenants jouent sans formateur, sur un vrai workspace partagé et facturé. Un contrôle faux laisse croire à une réussite. Les apprenants sont de simples utilisateurs du workspace (WU) : ils n'ont pas de droits IAM, et le workspace est serverless. Le dépôt doit être public, alors qu'une fuite d'une valeur ITS (hôte, UUID, id de warehouse) y serait définitive. La revue de sécurité du 2026-12-08 a aussi montré qu'un apprenant pouvait faire adopter par la préparation un job qu'il avait créé lui-même, et exécuter du code sous l'identité d'un autre.

## Décision

Dix labs (L01 à L09, L11) sont des dossiers versionnés (`lab.toml`, `etapes/`, `controles/`, `corriges/`, `negatifs/`). Pour chacun, une lane prouve, sous une identité WU non admin, qu'un workspace vierge échoue, que chaque négatif échoue pour le bon motif, et que le corrigé réussit. L'outillage (`outils/`) est en Python stdlib et pilote la CLI `databricks` ≥ 1.28.0. Les valeurs ITS restent dans `config.local.toml` (ignoré par Git). `scan_depot.py` bloque au `pre-push` et en CI, et `sans_secret` masque les rapports. La préparation n'adopte un job `l07-<slug>` existant que si le formateur l'a créé et qu'il exécute le notebook du modèle ; sinon, elle s'arrête avec le code 4.

## Options écartées

### Option 1 : consignes seules, sans contrôle prouvé (façon Microsoft Learn)
- **Avantages** : rapide à écrire, aucun outillage.
- **Inconvénients** : aucune preuve que le contrôle distingue le bon geste du mauvais.
- **Pourquoi non** : les labs sont joués sans formateur ; un faux vert y passe inaperçu.

### Option 2 : outillage par `databricks-sdk` ou Terraform
- **Avantages** : API typée (SDK), état déclaratif (Terraform).
- **Inconvénients** : une dépendance à épingler et un environnement virtuel (SDK), un état à garder hors d'un dépôt public (Terraform).
- **Pourquoi non** : les formateurs installent déjà la CLI pour L08 et L09 ; la stdlib suffit pour des objets de session éphémères.

### Option 3 : lane en CI avec un jeton de workspace
- **Avantages** : une preuve automatique à chaque push.
- **Inconvénients** : un jeton de workspace exposé à un pipeline public.
- **Pourquoi non** : la lane tourne avant chaque session sur le poste du formateur, ce qui suffit ; le rapport est joint à la PR.

### Option 4 : garde l07 sur le créateur seul, ou suppression automatique du job étranger
- **Avantages** : moins de code (créateur seul) ; aucune intervention du formateur (suppression).
- **Inconvénients** : un job modifié ensuite par un autre admin n'est pas contrôlé ; la suppression efface la trace de la tentative.
- **Pourquoi non** : le contrôle du chemin du notebook coûte une ligne, et le formateur doit savoir qu'une tentative a eu lieu.

## Conséquences

### Positives
- Chaque lab est prouvé sous les droits réels d'un apprenant (rapports `rapports/` du 2026-12-02 au 2026-12-08, tous VERTS).
- Aucun secret ni valeur ITS dans le dépôt : il peut passer public après un scan de l'historique.
- Coût fixe nul (serverless) et aucun risque IAM pour les apprenants.
- Un apprenant ne peut plus exécuter de code sous l'identité d'un autre par le job l07.

### Négatives
- La partie AWS du cours (IAM, S3, réseau, KMS) n'est pas pratiquée : elle est montrée par le formateur.
- Aucune preuve automatique à chaque push ; la lane se lance à la main (environ 25 à 600 s par lab).
- Un négatif à écrire et à maintenir par lab.
- Un apprenant peut bloquer la préparation en créant un job au nom d'un autre (code 4 ou 7), sans élévation de droits.

### Risques
- La sortie de la CLI peut changer d'une version à l'autre : la version minimale est épinglée et vérifiée au lancement.
- Le secret OAuth du WU de test expire le 2027-03-01 : il faut le renouveler avant.
- Les apprenants héritent peut-être `CAN_MANAGE` sur `/Workspace/formation` : point à vérifier, suivi dans `TODOS.md`.
- Un profil formateur de type service principal n'a pas été vérifié pour la garde l07 : un écart de format donnerait un faux refus (code 4), pas une faille.

Sources : `docs/arch/2026-12-01-labs-aws-spec.md` (ADR-001 à ADR-005), `docs/arch/2026-12-08-garde-job-l07-spec.md` (ADR-001 à ADR-003), `docs/plans/`.
