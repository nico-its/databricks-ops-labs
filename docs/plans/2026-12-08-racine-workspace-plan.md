# Plan d'implémentation : dossier de formation en lecture seule

> **Pour les agents :** sous-skill requise : superpowers:subagent-driven-development (recommandée) ou superpowers:executing-plans. Les étapes utilisent des cases (`- [ ]`).

**Objectif :** `preparer.py` refuse (code 4, avant tout import ou job) un workspace où `/Workspace/formation` reste modifiable par un principal autre que le groupe `admins`.

**Architecture :** nouvelle fonction `_verifier_dossier_ferme(cfg, id_)` appelée dans `_notebooks` juste après `permissions set`. Elle lit `permissions get directories <id> -o json` et inspecte `all_permissions` (directs et hérités) de chaque entrée (ADR-001 à 003 de la spec).

**Pile :** Python ≥ 3.11 stdlib, CLI `databricks` ≥ 1.28.0, pytest.

**Spec :** `docs/arch/2026-12-08-racine-workspace-spec.md`

## Contraintes globales

- Appels CLI par `_json` / `_cmd` (profil formateur) ; clé absente (`access_control_list`, `all_permissions` d'une entrée, ou aucune des trois clés de principal) → `_champ` / `_inattendu` → code 7.
- Code 4 = garde de sécurité ; aucun nouveau code.
- Principal autorisé au-delà de `CAN_READ` : `group_name == "admins"` seul (revue CEO, C1 : `permissions set` remplace tous les droits directs, donc une entrée directe du formateur ne peut pas exister ; le profil formateur est admin, spec ADR-003). Tout autre principal (`group_name`, `user_name`, `service_principal_name`) : chaque `permission_level` de `all_permissions` doit valoir `CAN_READ`.
- Ligne de refus : `dossier /Workspace/formation ouvert : <principal> a <niveau> (hérité|direct) ; restreindre la racine : databricks permissions set directories 0 --json '{"access_control_list":[{"group_name":"users","permission_level":"CAN_READ"},{"group_name":"admins","permission_level":"CAN_MANAGE"}]}'`
- Aucun `workspace import` ni `jobs create` après un refus.

## Points de revue

1. `users` avec `CAN_MANAGE` **hérité** seulement (le cas réel d'avant) : refus. Test `test_dossier_ouvert_par_heritage_refuse`.
2. Un autre groupe ou un `service_principal_name` avec `CAN_EDIT` direct : refus. Test paramétré `test_dossier_ouvert_autres_principaux_refuse`.
3. `users` avec `CAN_READ` direct et hérité, `admins` `CAN_MANAGE` (ACL réelle du 2026-12-08) : accepté. Test `test_dossier_ferme_accepte`.
4. ~~Le formateur nommé avec `CAN_MANAGE` direct : accepté.~~ Coupé (revue CEO, C1) : état impossible après `permissions set`.
5. Réponse sans `access_control_list`, entrée sans `all_permissions` ou sans clé de principal : code 7. Test paramétré `test_dossier_acl_illisible`.

---

### Task 1 : garde dans `_notebooks`, faux workspace, docs

**Fichiers :**
- Modifier : `outils/preparer.py` (`_notebooks` vers la ligne 155 ; ajouter `_verifier_dossier_ferme` au-dessus ; mettre à jour la docstring de `_notebooks`, dont la phrase « Limite : un droit hérité… ne se retire pas d'ici »).
- Modifier : `tests/faux_workspace.py` : répondre à `permissions get directories <id>` avec une ACL saine par défaut (`users` : `CAN_READ` direct + `CAN_READ` hérité ; `admins` : `CAN_MANAGE`), remplaçable par un attribut `self.acl_dossier`.
- Modifier : `tests/test_preparer.py`.
- Modifier : `docs/howto/preparer-une-session.md` (prérequis « racine restreinte » + commande ; ligne « Code 4 » complétée) ; `docs/reference/constats-workspace.md` (ligne « Droits des dossiers » : restriction appliquée le 2026-12-08 et son effet mesuré) ; `TODOS.md` (les deux P1 de la revue finale : notebook l07 et contrôles, résolus par la racine restreinte et la garde ; le point « ACL effective de `/Workspace/formation` » aussi).
- Modifier : `docs/arch/2026-12-08-racine-workspace-spec.md` (alignement demandé par la revue CEO, voir étape 6).

**Interfaces :**
- Produit : `_verifier_dossier_ferme(cfg: Config, id_: int) -> None`, lève `Echec(4)` ou `Echec(7)`.
- Consomme : `_json`, `_champ`, `_inattendu`, `journal` (existants). `_formateur` n'est plus consommé (revue CEO, C1).

- [ ] **Étape 1 : faux workspace.** Ajouter `self.acl_dossier` (ACL saine ci-dessus) et la réponse à `permissions get directories`. Suite verte inchangée.
- [ ] **Étape 2 : tests qui échouent** (`tests/test_preparer.py`), avec `_cfg(["x@x.fr"])` :

```python
def _acl(*entrees):  # entrees : (clé, nom, [(niveau, hérité)])
    return {"access_control_list": [{k: n, "all_permissions": [{"permission_level": l, "inherited": h} for l, h in p]}
                                    for k, n, p in entrees]}

def test_dossier_ouvert_par_heritage_refuse(ws, capsys):
    ws.acl_dossier = _acl(("group_name", "users", [("CAN_READ", False), ("CAN_MANAGE", True)]),
                          ("group_name", "admins", [("CAN_MANAGE", False)]))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert not [a for a in ws.appels if a.startswith(("workspace import", "jobs create"))]
    err = capsys.readouterr().err
    assert "dossier /Workspace/formation ouvert : users a CAN_MANAGE (hérité)" in err
    assert "databricks permissions set directories 0" in err

@pytest.mark.parametrize("entree", [("group_name", "equipe", [("CAN_EDIT", False)]),
                                    ("service_principal_name", "11111111-2222-3333-4444-555555555555", [("CAN_RUN", False)]),
                                    ("user_name", "a@x.fr", [("CAN_MANAGE", False)])])
def test_dossier_ouvert_autres_principaux_refuse(ws, entree, capsys): ...  # ACL saine + entree -> 4, aucun import,
    # f"ouvert : {entree[1]} a {entree[2][0][0]} (direct)" dans err (revue Eng, E3)

def test_dossier_ferme_accepte(ws, capsys):  # ACL réelle du 2026-12-08 (défaut du faux) -> 0,
    # « dossier /Workspace/formation en lecture seule pour les apprenants » dans err (revue Eng, E2)
    ...

@pytest.mark.parametrize("sortie", ['{}', '{"access_control_list": [{"group_name": "users"}]}',
                                    '{"access_control_list": [{"all_permissions": []}]}'])
def test_dossier_acl_illisible(ws, monkeypatch, sortie):  # _remplacer "permissions get directories" -> sortie -> 7, aucun import
    ...
```

Et dans `test_preparer_cree_tout`, ajouter `"permissions get directories 4242"` à `_ordre` entre `"permissions set directories 4242"` et `"workspace import /Workspace/formation/notebooks/"` (revue Eng, E1 : la garde lit l'ACL après le `set`, avant tout import).

- [ ] **Étape 3 : RED.** `/usr/bin/env python3 -m pytest -q tests/test_preparer.py -k "dossier or cree_tout"` : les tests de refus et `illisible` échouent, ainsi que `ferme_accepte` (ligne d'acceptation absente) et `cree_tout` (appel `permissions get` absent).
- [ ] **Étape 4 : implémenter** `_verifier_dossier_ferme` selon les contraintes globales et l'appeler dans `_notebooks` entre `permissions set` et le premier `_importer`. Le principal d'une entrée est la valeur de la première clé présente parmi `group_name`, `user_name` et `service_principal_name`. « hérité » si `inherited` est vrai, sinon « direct ». Aucune de ces clés → `_inattendu` (code 7). `all_permissions` et `permission_level` lus par `_champ` ; `inherited` absent vaut « direct » (il ne change que le message) (revue Eng, E4). Un seul refus suffit : journaliser le premier trouvé. Acceptation : une ligne de journal `dossier /Workspace/formation en lecture seule pour les apprenants` (revue CEO, section 8 : pas de chemin muet).
- [ ] **Étape 5 : GREEN.** Suite complète verte et sans bruit ; `python3 outils/scan_depot.py` → 0.
- [ ] **Étape 6 : docs** comme listé dans Fichiers. Dans le guide, avant la commande de remède : « `set` remplace tous les droits directs de la racine ; lisez d'abord `databricks permissions get directories 0 -o json` et reportez dans la liste les autres entrées à garder » (revue CEO, section 3). Aligner la spec : ADR-002, §4, §5.1, §5.2 et §3.2 sans le formateur ; §11.1 ligne 3 : la lane ne passe pas par `preparer` (elle appelle `reinitialiser`, `outils/lane.py:110`) ; l'exposition des contrôles est bornée par leur réimport juste avant chaque jeu (`outils/lane.py:50-52`) et par le `preparer` de la session suivante (revue CEO, R1).
- [ ] **Étape 7 : commit.** `fix(securite): preparer refuse un dossier de formation modifiable par les apprenants (code 4)` + `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

### Task 2 : vérification sur le workspace réel

- [ ] **Étape 1 :** lancer `python3 outils/preparer.py --session verif --config config.local.toml`. Attendu : code 0 (racine restreinte depuis le 2026-12-08) et la ligne « dossier /Workspace/formation en lecture seule pour les apprenants » dans le journal.
- [ ] **Étape 2 :** lancer `caffeinate -i python3 outils/lane.py labs/L07-incident`. Attendu : `VERT`.
- [ ] **Étape 3 :** lancer `caffeinate -i python3 outils/lane.py labs/L08-git-cli` et `labs/L09-bundle`. Attendu : `VERT` : les dossiers personnels restent modifiables.
