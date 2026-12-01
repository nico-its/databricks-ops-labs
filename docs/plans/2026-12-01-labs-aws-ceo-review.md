# Revue CEO — plan des labs Databricks AWS

Date : 2026-12-01 · `/plan-ceo-review` · Mode : **SCOPE REDUCTION** (choix explicite : routage core team, ligne plan-rev « scope cut »)
Plan : `2026-12-01-labs-aws-plan.md` · Spec : `../arch/2026-12-01-labs-aws-spec.md`

Le design doc amont existe déjà : `its/databricks/conception/niveau-2-aws-2026-11-25.md` et les documents du dossier. L'offre `/office-hours` n'a donc pas été faite.

## Étape 0

**0A Prémisse.** Le vrai problème : le parcours AWS forme sans aucune pratique, alors que les deux cours n'ont pas de lab. Le plan s'y attaque directement, puisque ses labs sont prouvés dans le vrai workspace. Coût de l'inaction : des badges sans geste, et un niveau 2 AWS impossible.

**0B Existant réutilisé.**
- Le format de lab, la lane et le filtre de secrets de `klastro-labs` (`outils/klastro_mcp.py:107`, `docs/reference/format-lab.md`, ADR-0001 et ADR-0002).
- La page du parcours `its/databricks/parcours-databricks-ops.html`.
- Les décisions du fichier `conception/niveau-2-aws-2026-11-25.md`.

On ne reconstruit que l'adaptateur Databricks (CLI à la place de MCP Klastro).

**0C État cible.**
```
  AUJOURD'HUI                 CE PLAN                         À 12 MOIS
  AWS : cours seuls,    --->  10 labs prouvés, J1-J3,   --->  niveau 2 AWS (8 gestes) sur le
  0 pratique, 0 preuve        dépôt public, lane WU          même socle, labs v2 (L10, L12),
                                                              lane rejouée avant chaque session
```

**0E Mode.** Mode explicite : SCOPE REDUCTION. Aucune nouvelle décision d'approche n'a été nécessaire.

### Lignes REALITY

| Ligne | Verdict | Résumé | Preuve |
|---|---|---|---|
| premise-table | finding | 4 prémisses non vérifiées : forme de l'API statements, droits du propriétaire de la vue sur `system.*`, commande `bundle`, sortie du notebook. Toutes sont portées par la tâche 0 du plan | plan, Tâche 0, étapes 4 à 7 |
| already-done | pass | `nico-its/databricks-ops-labs` n'existe pas (`gh repo view` : « Could not resolve ») ; aucun commit `its/databricks` depuis 00dde41 | `git log -- its/databricks` |
| surface-check | finding | CLI absente du poste : `databricks api post`, `jobs submit`, `repos create`, `bundle` ne sont pas vérifiés par `--help`. Repris par la tâche 0 | `which databricks` : not found |
| binding-decisions | pass | Décisions opérateur respectées : serverless, WU, sans IAM, dépôt public `nico-its`, labs dans les 3 jours | `conception/niveau-2-aws-2026-11-25.md` |
| numbers | finding | Durées (J1 ~6 h 15, etc.), coût ≤ 5 $ par apprenant, 1 Go : `[estimated]`, à remesurer à la première session | spec §1.4, ADR-005 |
| deferred-asks | pass | Aucun ticket lié | — |
| pr-count | pass | Un dépôt neuf, une PR par tâche, aucune référence croisée hors de la page du parcours (tâche 11) | plan, tâche 11 |

`PLAN_REALITY` : 7/7 lignes, 4 non vérifiées.

## Registre des décisions

| ID et responsable | Contrat et preuve | Actuel | Proposé | Statut | Approbation exacte |
|---|---|---|---|---|---|
| CEO-1 (0G) | L10 et L12 sont « plus loin », hors des 3 jours (ADR-005) | Dans le plan | Reportés en v2 | approved | Réponse D1 « Reporter en v2 » ; tâche 10 réduite à L11, TODOS.md |
| CEO-2 (0G) | L13 est une démo et demande un SP pré-créé | Dans le plan | Reportée | approved | Réponse D2 « Reporter » |
| SEC-1 (S3) | Plan, tâche 5 : `SELECT` sur `system.access`, `query`, `billing`, `lakeflow` pour les apprenants. Ces tables couvrent tout le compte | Grant direct | Vues `formation.commun.mon_audit` et `mes_requetes` filtrées sur `current_user()`, aucun grant `system.*`, garde dans la lane | approved | Réponse D3 « Vues filtrées » ; tests `test_preparer_sans_grant_system` et `test_lane_refuse_wu_avec_acces_system` |
| DATA-1 (S4) | Slug = partie de l'e-mail avant le @ : collisions possibles | Rien | Refus en code 7 avant toute écriture | approved | Réponse D4 « Refuser les collisions » ; test `test_preparer_refuse_collision_slug` |
| ENG-P1 (S2, à la revue ingénierie) | `executer_notebook` : un run `FAILED` ou `INTERNAL_ERROR` du notebook de contrôle n'a pas de code assigné | — | À trancher par `/plan-eng-review` | unresolved | Responsable : revue ingénierie |

Approval readiness : PASS (CEO-1 D1, CEO-2 D2, SEC-1 D3, DATA-1 D4 ; ENG-P1 transmis à la revue ingénierie, hors périmètre CEO).

## Sections

**1. Architecture.** Rien de nouveau au-delà de SEC-1.
```
 config.local.toml ──> preparer.py ──(profil formateur)──> workspace : formation.commun (vues, données), formation.<slug>, job l07
 labs/LNN ─────────> lane.py ─────(profil WU)──────────> contrôles ──> OK/KO ──> rapport filtré (non commité)
 scan_depot.py <── pre-push + CI GitHub Actions          page parcours (dépôt privé ia) ──liens──> labs publics
```
Point unique de défaillance : le warehouse fourni. S'il est arrêté ou supprimé, toutes les lanes passent en code 5, de façon visible. Retour arrière : le dépôt reste privé jusqu'au ship, et la page garde son ancienne version d'artefact.

**2. Erreurs.** Les codes 1, 3, 4, 5, 6 et 7 sont mappés et testés (tâches 2 à 5). Un seul trou, ENG-P1 : le run du notebook de contrôle qui plante. Transmis à la revue ingénierie.

**3. Sécurité.** SEC-1 est **critique**, désormais approuvé et corrigé dans le plan. Les jetons restent dans `~/.databrickscfg`, hors du dépôt. Le scan couvre l'hôte, `account_id`, `@itsgroup.com` et `dapi`. Aucune nouvelle dépendance.

**4. Données et cas limites.** DATA-1 est approuvé. La latence de l'audit est déjà traitée (L04 tolère la veille). Une préparation rejouée ne doit pas écraser un job réparé : c'est déjà dans le plan.

**5. Qualité.** Aucun problème. La copie de `sans_secret` est assumée (dette de la spec §11.2).

**6. Tests.** La pyramide est correcte : unitaire avec un faux workspace, e2e par lane réelle. La lane dépend d'un service externe, c'est voulu. Nouveaux tests : ceux de SEC-1 et de DATA-1.

**7. Performance.** La lane complète doit tenir en ≤ 15 min, à mesurer à la tâche 5 ; c'est une estimation. Le démarrage à froid du warehouse est couvert par la relance unique.

**8. Observabilité.** Journal à un niveau, avec codes et rapport. Aucun écart.

**9. Déploiement.** Le passage en public est une porte à sens unique : une fuite reste visible dans les forks et caches. Il n'a lieu qu'au ship, après `/cso` et le scan de l'historique, ce qui est déjà au plan.

**10. Trajectoire.** Réversibilité 4/5. La dette, ce sont les deux éléments de la spec §11.2.

**11. Design.** Seules des étapes sont ajoutées à la page existante, avec les composants `step` et `tag lab` en place. Aucun nouveau motif d'interface. Il n'y a pas besoin de `/plan-design-review`.

## Hors périmètre

- **Reportés** (TODOS.md du dépôt des labs, tâche 1) :
  - L10 version d'environnement serverless (D1) ;
  - L12 coût (D1) ;
  - démo L13 run-as (D2).
- **Rejeté** : grant direct sur `system.*` (D3).

## Registre des modes de défaillance

| Chemin | Défaillance | Rattrapée ? | Test ? | Ce que voit l'utilisateur | Journalisé ? |
|---|---|---|---|---|---|
| lane : profil WU | WU admin, ou lecture de `system.*` | O (code 4) | O | Refus nommé | O |
| preparer : liste d'apprenants | Collision de slug | O (code 7) | O | Les deux e-mails | O |
| executer_notebook | Run du contrôle `FAILED` | **inconnu** (ENG-P1) | N | ? | ? |
| L04 : contrôle | Audit pas encore visible | O (KO avec la raison) | O | « relancer plus tard » | O |
| scan | Valeur ITS poussée | O (code 6) | O | Fichier et ligne | O |

Lacunes critiques : 0. ENG-P1 n'est pas silencieux à coup sûr, mais il n'est pas spécifié : il est transmis.

## Tâches d'implémentation

Les remèdes approuvés ont été appliqués directement dans les tâches 1, 4, 5, 6, 7 et 10 du plan. Aucune tâche nouvelle hors plan.

Avis externe : désactivé (règle du poste, pas de Codex). Aucune revue externe effectuée.
