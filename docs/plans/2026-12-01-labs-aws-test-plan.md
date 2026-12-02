# Plan de test
Produit par /plan-eng-review le 2026-12-01
Branche : feat/databricks-parcours-page (dépôt privé) ; cible : `nico-its/databricks-ops-labs`
Dépôt : nico-its/ia

## Pages et routes concernées
- Page du parcours (artefact privé), jours AWS. À vérifier : une étape « exercice » par lab (L01 à L09, L11), un lien vers `etapes/` du dépôt public, des durées J1 ~6 h 15, J2 ~8 h 15 et J3 ~7 h 15.
- Workspace AWS de formation, SQL editor et Jobs. À vérifier : chaque contrôle s'y exécute sous un WU et rend `OK` ou `KO : …`.

## Interactions clés à vérifier
- Connexion par la console du compte avec l'adresse ITS, avec le code redemandé à la première connexion, sur la page du parcours.
- L'apprenant lance le contrôle d'un lab avant et après le geste. Avant : `KO : raison`. Après : `OK`. Dans le workspace.
- Le formateur lance `preparer.py` deux fois. Le second passage n'affiche que des lignes « déjà présent ». Sur le poste formateur.

## Cas limites
- Contrôle lancé sur un état vierge : `KO : …`, jamais une erreur SQL brute (ENG-1).
  Valeur : protects=lisibilité du contrôle et preuve « rouge sur vierge » ; fails_when=le contrôle lit une table absente ; why_new=nouvelle règle d'écriture ; seam=none ; no_claim=aucune au-delà de protects
- L04 avec un audit en retard : `KO : audit non visible (latence), relancer plus tard`, puis vert le lendemain.
  Valeur : protects=un L04 jamais vert sans trace d'audit ; fails_when=filtre `updatePermissions` faux ; why_new=latence réelle inconnue ; seam=none ; no_claim=la latence exacte du compte ITS, mesurée à la tâche 0
- Deux apprenants dont les e-mails donnent le même slug : la préparation refuse, en code 7.
  Valeur : protects=isolation des schémas ; fails_when=collision silencieuse ; why_new=slug dérivé de l'e-mail ; seam=none ; no_claim=aucune au-delà de protects
- Un WU qui lit directement `system.access.audit` : la lane refuse, en code 4.
  Valeur : protects=confidentialité de l'audit du compte ; fails_when=grant `system.*` réintroduit ; why_new=SEC-1 ; seam=none ; no_claim=aucune au-delà de protects

## Chemins critiques
- Préparation, puis lane `--tous` deux fois de suite, puis nettoyage : les deux lanes sont vertes, et il ne reste aucun job `l06/l07/l09-<slug>` ni schéma d'apprenant.
  Valeur : protects=lanes rejouables (ENG-2) ; fails_when=reliquat d'objets d'un passage précédent ; why_new=remise à neuf partagée ; seam=none ; no_claim=la tenue en charge à 10 apprenants simultanés
- Un pair non-auteur joue L01 à L05 sans aide, en 3 h au plus (scénario Q5 de la spec).
  Valeur : protects=autonomie de l'apprenant ; fails_when=consigne ambiguë ou contrôle muet ; why_new=nouveaux labs ; seam=none ; no_claim=les labs L06 à L11
- Push d'un commit contenant un hôte `*.cloud.databricks.com` : bloqué par le pre-push et par la CI.
  Valeur : protects=0 fuite dans le dépôt public ; fails_when=motif manquant dans le scan ; why_new=dépôt public ; seam=none ; no_claim=les secrets de formats inconnus

## Tests à retirer
- Aucun (dépôt neuf).

## Décisions en attente
- Aucune.
