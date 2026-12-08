# Revue ingénierie — plan des labs Databricks AWS

Date : 2026-12-01 · `/plan-eng-review` · Cible : `2026-12-01-labs-aws-plan.md` (désignée par l'opérateur)
Entrées : spec `../arch/2026-12-01-labs-aws-spec.md`, revue CEO `2026-12-01-labs-aws-ceo-review.md` (décisions CEO-1, CEO-2, SEC-1 et DATA-1 reprises sans être rediscutées)
Plan de test : `2026-12-01-labs-aws-test-plan.md`

## Scope Challenge

**A. Existant.** Le format de lab, la lane et `sans_mot_de_passe` viennent d'un dépôt modèle interne. Ils sont réutilisés, sauf l'adaptateur de l'API de la plateforme de labs, qui est remplacé par la CLI `databricks`. Pas de recherche web : pas de nouveau motif d'infrastructure, puisque CLI, `subprocess` et `tomllib` sont standards.
Complexité : environ 25 fichiers et 10 modules nouveaux (estimation), donc le seuil est franchi.

**B. Structure.** D1 a gardé l'**Original arrangement** (10 modules). Réponses sur le périmètre fonctionnel : aucune nouvelle coupe, celles de la CEO sont déjà appliquées. Remèdes en attente au moment de D1 : ENG-1, ENG-2, ENG-3.
Résultat : **scope accepted as-is**.

**Lignes REALITY**

| Ligne | Verdict | Résumé | Preuve |
|---|---|---|---|
| premise-table | finding | `unverified=4` (API statements, droits du propriétaire de la vue, `bundle`, sortie du notebook), tous portés par la tâche 0 | plan, tâche 0, étapes 4 à 7 |
| already-done | pass | Dépôt cible absent, aucun commit dans le dossier du parcours (dépôt privé) depuis 00dde41 | `gh repo view` ; `git log` du dossier du parcours |
| surface-check | finding | CLI non installée : les sous-commandes citées ne sont pas vérifiées par `--help` ; reporté à la tâche 0 | `which databricks` : not found |
| binding-decisions | pass | Décisions opérateur et décisions CEO respectées | `conception/niveau-2-aws-2026-11-25.md` ; revue CEO |
| numbers | finding | Lane ≤ 15 min `[estimated]`, probablement trop court (≈ 40 exécutions de contrôle, dont des notebooks serverless à ~1-2 min) ; à remesurer à la tâche 5 | spec §7.2 |
| deferred-asks | pass | Aucun ticket lié | — |
| pr-count | pass | Une PR par tâche dans le dépôt neuf, plus un commit dans le dépôt privé pour la page | plan, tâche 11 |

PLAN_REALITY : 7/7 lignes, 4 non vérifiées.

## Section 1 — Architecture

`[CRITICAL] (confidence: 9/10) plan, tâche 4 (avant revue) — « 6. finally : supprimer le bac, et supprimer les jobs dont le nom commence par lane-${slug} »` : les corrigés créent `l06-`, `l09-<slug>` et un Git folder, et ils réparent `l07-<slug>`. La deuxième lane voit ces objets sur un état « vierge ». → **ENG-2**.

Design-twice : forme 1 = 10 modules ; forme 2 = 5 modules (`securite`, `databricks`, `lab`, `lane`, `session`). L'opérateur a choisi la forme 1 (D1).

Drapeaux rouges :
- n°8, liste synchronisée à la main : les objets d'un apprenant étaient listés dans `preparer` et dans `nettoyer`. Corrigé par ENG-2 : `OBJETS_APPRENANT` et `reinitialiser` vivent dans `preparer.py`, et `nettoyer.py` les importe.
- Aucun autre drapeau.

```
 preparer.py ── OBJETS_APPRENANT, preparer(), reinitialiser() ◄── nettoyer.py
      ▲                                                    
 lane.py ── reinitialiser(email_wu) avant chaque phase et en finally
      │
      └─► contrôles (profil WU) ──► OK | KO : … | erreur ⇒ code 1 (ENG-1)
```

Dispositions : ENG-2 accepté (D3).

## Section 2 — Qualité du code

`[CRITICAL] (confidence: 8/10) plan, tâches 6 à 10 — « ${schema}.l01_visite existe … »` : un contrôle SQL écrit naïvement plante sur un état vierge, et la lane prenait ce plantage pour un KO. → **ENG-1** (reprend ENG-P1 de la revue CEO).

Dispositions : ENG-1 accepté (D2).

## Section 3 — Tests

```
CHEMINS DE CODE                                     PARCOURS UTILISATEUR
[+] outils/cli.py                                   [+] Apprenant
  ├── executer_sql [★★★] ok/4/5/délai/relance         ├── [★★ e2e lane] contrôle KO puis OK par lab
  ├── executer_notebook [★★★] ok/FAILED (ENG-1)       └── [→E2E Q5] pair non-auteur L01-L05
  └── version CLI [★★]                              [+] Formateur
[+] outils/preparer.py                                ├── [★★★] préparer x2 (idempotent)
  ├── preparer [★★★] création/rejeu/collision/no-system  └── [★★★] nettoyer (garde warehouse, orphelins)
  └── reinitialiser [★★★] l07 recréé, objets supprimés (ENG-2)
[+] outils/lane.py                                  [+] Dépôt public
  ├── invariant [★★★] vierge/négatif/corrigé           └── [★★★] scan pre-push + CI
  ├── gardes WU [★★★] admin, system.*
  ├── erreur de contrôle [★★★] (ENG-1)
  ├── rejeu x2 [★★★] (ENG-2)
  └── audit L04 [★★★] attente / veille (ENG-3)
COUVERTURE : tous les chemins nouveaux ont un test au plan | LACUNES : 0
```

`[INFORMATIONAL] (confidence: 8/10) plan, tâche 7 (avant revue) — « interrogation toutes les 60 s »` : pas de plafond face à une latence d'audit en heures. → **ENG-3**.

Dispositions : ENG-3 accepté (D4). Plan de test écrit.

## Section 4 — Performance

`[INFORMATIONAL] (confidence: 6/10) spec §7.2 — « ≤ 15 min pour la lane complète »` : à remesurer (medium confidence). Environ 10 labs × (vierge + négatifs + corrigés), et chaque contrôle notebook démarre un run serverless. Pas de changement de borne sans mesure : la tâche 5 relève la durée réelle. Si elle dépasse 15 min, une décision revient à l'opérateur.

## Avis externe

Désactivé (`codex_reviews disabled`, règle du poste). Aucune revue externe.

## Registre des décisions

| ID | Constat | Réponse | Portée acceptée |
|---|---|---|---|
| D1 structure | 10 contre 5 modules | « Original arrangement » | 10 modules conservés |
| ENG-1 | Un contrôle qui plante compté comme KO | D2 « Plantage = code 1 » | Règle d'écriture des contrôles ; `executer_notebook` FAILED/INTERNAL_ERROR/TIMEDOUT → 1 ; lane : code 1 ou 5 sur contrôle → « contrôle en erreur » ; tests `test_notebook_failed`, `test_controle_qui_plante_sur_vierge` |
| ENG-2 | Remise à neuf incomplète | D3 « Réinitialiser l'identité » | `reinitialiser(cfg, email)` dans `preparer.py`, utilisé par la lane et par `nettoyer` ; `Config.email_wu` ; tâches 4 et 5 inversées ; tests `test_reinitialiser_*`, `test_lane_rejouee_deux_fois_verte` |
| ENG-3 | Latence de l'audit L04 | D4 « Seuil 15 min, sinon J+1 » | `delai_audit_s = 900` ; marqueur `rapports/attente-audit.json` ; `--audit-veille` ; tests `test_l04_audit_lent_ecrit_attente`, `test_audit_veille_prouve_b` |

Approval readiness : PASS (D1, D2, D3, D4).

## Hors périmètre
- L10, L12 et la démo L13 : reportés par la revue CEO (D1 et D2 de cette revue-là).
- Borne de durée de la lane : non modifiée, à mesurer.

## Modes de défaillance

| Chemin | Défaillance | Test | Erreur visible |
|---|---|---|---|
| Contrôle sur un état vierge | Plantage SQL | `test_controle_qui_plante_sur_vierge` | Code 1 « contrôle en erreur » |
| Lane rejouée | Reliquat d'objets | `test_lane_rejouee_deux_fois_verte` | — (corrigé par reinitialiser) |
| L04 | Audit lent | `test_l04_audit_lent_ecrit_attente` | « en attente », jamais vert |
| Lanes en parallèle | Même identité WU, donc collision | aucun | Voir parallélisation : les lanes sont séquentielles |

Lacunes critiques : 0.

## Parallélisation

| Étape | Modules | Dépend de |
|---|---|---|
| Tâche 1 | `outils/` (sécurité), CI | — |
| Tâches 2 à 5 | `outils/` | Tâche 1, en séquence (modules partagés) |
| Tâches 6 à 10 | `labs/` | Tâche 5 |
| Tâche 11 | `docs/`, page du parcours (privée) | Tâches 6 à 10 |

L'écriture des labs (tâches 6 à 10) peut se faire en parallèle, car les dossiers `labs/` sont disjoints. Mais **les lanes réelles restent séquentielles** : elles partagent l'identité WU de test et le schéma qu'elle remet à neuf. Ordre d'exécution : 1 → 2 → 3 → 4 → 5, puis les labs en séquence, puis 11.

## Implementation Tasks

Les remèdes ENG-1, ENG-2 et ENG-3 sont intégrés aux tâches 2, 4, 5 et 7 du plan. Aucune tâche hors plan.

Sans objet pour la performance : la mesure de durée est déjà dans la tâche 5.
