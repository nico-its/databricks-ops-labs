# Plan d'implémentation : garde sur le job l07 existant

> **Pour les agents :** sous-skill requise : superpowers:subagent-driven-development (recommandée) ou superpowers:executing-plans. Les étapes utilisent des cases (`- [ ]`) pour le suivi.

**Objectif :** `preparer.py` refuse (code 4, sans rien écrire) un job `l07-<slug>` existant que le profil formateur n'a pas créé ou qui n'exécute pas le notebook du modèle.

**Architecture :** la garde vit dans `_job_id` (ADR-001). Elle lit `jobs list --name <nom> --expand-tasks -o json`, compare `creator_user_name` au `userName` de `current-user me`, puis compare le `notebook_path` de chaque tâche à celui de `preparation/jobs/l07.json` (ADR-002). Un refus donne `Echec(4)` avant toute écriture (ADR-003).

**Pile :** Python ≥ 3.11, bibliothèque standard, CLI `databricks` ≥ 1.28.0, pytest.

**Spec :** `docs/arch/2026-12-08-garde-job-l07-spec.md`

## Contraintes globales

- Bibliothèque standard seulement ; tous les appels CLI passent par `_json` / `_cmd` / `executer_cmd` avec `cfg.profil_formateur`.
- Code 4 = garde de sécurité, code 7 = réponse inattendue (`_champ`, `_lire`) : aucun nouveau code.
- Le chemin attendu est lu dans `preparation/jobs/l07.json` (`tasks[*].notebook_task.notebook_path`), jamais recopié dans le code.
- Journal à un seul niveau : `journal(OUTIL, …)`. La ligne de refus est `job <nom> (<id>) refusé : <raison>, créateur <creator>`, où `<raison>` ∈ {`créateur`, `tâches`}.
- Aucune écriture (`jobs update`, `jobs create`, `permissions update`) sur un job refusé.

## Points de revue

1. Liste `tasks` vide ou absente des `settings` : refus « tâches » (un job sans tâche n'est pas le modèle). Test `test_job_l07_sans_tache_refuse`.
2. Une tâche légitime plus une tâche étrangère : refus « tâches » (toutes les tâches doivent correspondre). Test `test_job_l07_tache_en_plus_refuse`.
3. Tâche `spark_python_task` sans `notebook_task` : refus « tâches ». Test `test_job_l07_tache_sans_notebook_refuse`.
4. Job étranger retrouvé après un délai sur `jobs create` (ADR-001) : code 4, pas de `permissions update`. Test `test_job_l07_delai_puis_job_etranger_refuse`.
5. `current-user me` sans `userName` : code 7. Test `test_job_l07_formateur_illisible`.

---

### Tâche 1 : garde dans `_job_id`, faux workspace, doc

**Fichiers :**
- Modifier : `outils/preparer.py:183-189` (`_job_id`) ; ajouter `_formateur` juste au-dessus.
- Modifier : `tests/faux_workspace.py` (`jobs list --name`, `jobs create`, `current-user me`).
- Modifier : `docs/howto/preparer-une-session.md:57` (ligne « Code 4 »).
- Tests : `tests/test_preparer.py`.

**Interfaces :**
- Produit : `_formateur(cfg: Config) -> str`, qui renvoie le `userName` de `current-user me -o json` (via `_json(..., attendu=dict)` puis `_champ(..., "userName", "current-user me")`).
- Produit : `_job_id(cfg: Config, nom: str) -> int | None` (signature inchangée). Elle lève désormais `Echec(4)` sur un job étranger. `--expand-tasks` est ajouté après `--name nom`, et l'ordre des arguments reste `jobs list --name <nom> --expand-tasks -o json`, pour que les remplacements par préfixe `jobs list --name l07-x` des tests existants continuent de s'appliquer.

- [ ] **Étape 1 : adapter le faux workspace.** Dans `FauxWorkspace.__init__`, ajouter `self.formateur = "formateur@x.fr"` et `self.createurs: dict[str, str] = {}` (nom → créateur). `jobs create` enregistre `self.createurs[nom] = self.formateur`. `jobs list --name` renvoie `[{"job_id": id, "creator_user_name": self.createurs.get(nom, self.formateur), "settings": reglages}]`, mais **sans la clé `tasks` dans `settings` si `--expand-tasks` est absent des arguments**. C'est ce que fait l'API réelle, et sans ce comportement un oubli du drapeau passerait les tests (revue CEO, C3). `current-user me` renvoie `{"userName": self.formateur}`. Lancer `python3 -m pytest -q` : toujours vert, le faux reste compatible.

- [ ] **Étape 2 : écrire les tests qui échouent** dans `tests/test_preparer.py`. Ajouter un assistant `_job_etranger(ws, createur=None, taches=None)`, qui place dans `ws.jobs["l07-x"]` un job d'id 900 avec `settings = {"name": "l07-x", "tasks": taches}`, `taches` valant par défaut la tâche du modèle (`notebook_path` `/Workspace/formation/notebooks/l07_ingestion`), et qui pose `ws.createurs["l07-x"] = createur or ws.formateur`. Tests, tous avec `_cfg(["x@x.fr"])` :

```python
def _sans_ecriture_sur_900(ws):
    return not [a for a in ws.appels if a.startswith(("jobs update", "permissions update jobs 900", "jobs create"))]

def test_job_l07_createur_etranger_refuse(ws, capsys):
    _job_etranger(ws, createur="a@x.fr")
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_ecriture_sur_900(ws)
    err = capsys.readouterr().err
    assert "job l07-x (900) refusé : créateur" in err and "a@x.fr" in err

def test_job_l07_notebook_etranger_refuse(ws, capsys):
    _job_etranger(ws, taches=[{"task_key": "t", "notebook_task": {"notebook_path": "/Users/a@x.fr/x"}}])
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert _sans_ecriture_sur_900(ws)
    assert "refusé : tâches" in capsys.readouterr().err

def test_job_l07_sans_tache_refuse(ws): ...            # taches=[] -> 4, sans écriture
def test_job_l07_tache_en_plus_refuse(ws): ...         # tâche du modèle + tâche /Users/a@x.fr/x -> 4
def test_job_l07_tache_sans_notebook_refuse(ws): ...   # [{"task_key": "t", "spark_python_task": {"python_file": "/x.py"}}] -> 4

def test_job_l07_legitime_avec_cles_par_defaut_accepte(ws):
    # Clés ajoutées par l'API (constat 2026-12-08) : pas de faux refus.
    _job_etranger(ws, taches=[{"task_key": "ingestion", "disabled": False, "run_if": "ALL_SUCCESS",
                               "timeout_seconds": 0, "email_notifications": {},
                               "notebook_task": {"notebook_path": "/Workspace/formation/notebooks/l07_ingestion",
                                                 "source": "WORKSPACE"}}])
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 0
    assert any(a.startswith("permissions update jobs 900") for a in ws.appels)

def test_job_l07_delai_puis_job_etranger_refuse(ws, monkeypatch):
    # `jobs create` en délai ; la relecture trouve un job créé par a@x.fr.
    # Remplacer executer_cmd : sur "jobs create", appeler _job_etranger(ws, createur="a@x.fr") et renvoyer Resultat(3, [], "délai").
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 4
    assert not [a for a in ws.appels if a.startswith("permissions update jobs 900")]

def test_job_l07_formateur_illisible(ws, monkeypatch):
    _job_etranger(ws)
    _remplacer(ws, monkeypatch, "current-user me", Resultat(0, [["{}"]], ""))
    assert preparer.preparer(_cfg(["x@x.fr"]), "s") == 7
```

- [ ] **Étape 3 : vérifier que les nouveaux tests échouent.** Lancer `python3 -m pytest -q tests/test_preparer.py -k "job_l07"`. Attendu : les tests de refus et `formateur_illisible` échouent (code 0 au lieu de 4 ou 7), et le test `legitime_avec_cles_par_defaut` passe déjà.

- [ ] **Étape 4 : implémenter `_formateur` et la garde dans `_job_id`** (`outils/preparer.py`), dans l'ordre du §5.2 de la spec. Garder `Echec(7)` pour plusieurs jobs avant tout contrôle. Lire `job_id` et `creator_user_name` par `_champ` (une clé absente donne 7). `settings.get("tasks") or []`. Le chemin du modèle se lit à chaque appel dans `RACINE / "jobs" / "l07.json"`, sans substitution, car le chemin ne contient pas `{slug}`. Une tâche est conforme si `t.get("notebook_task", {}).get("notebook_path") == chemin`. Mettre à jour la docstring : « Echec(4) si le job n'est pas celui du formateur (créateur ou tâches) ».

- [ ] **Étape 5 : vérifier que tout passe.** Lancer `python3 -m pytest -q`. Attendu : tous verts, existants compris (`test_job_l07_en_double_echoue` reste à 7, et le paramétré `'[{"id": 1}]'` reste à 7).

- [ ] **Étape 6 : doc.** Dans `docs/howto/preparer-une-session.md`, sous « Code 4 », ajouter le cas `job l07-<slug> (<id>) refusé`. Remède : inspecter le job (`databricks jobs get <id>`), puis le supprimer (`databricks jobs delete <id>`) s'il n'est pas le vôtre, puis relancer `preparer`. Lancer `python3 outils/scan_depot.py` : attendu 0.

- [ ] **Étape 7 : commit.**

```bash
git add outils/preparer.py tests/faux_workspace.py tests/test_preparer.py docs/howto/preparer-une-session.md
git commit -m "fix(securite): preparer refuse un job l07 qu'il n'a pas créé (code 4)"
```

### Tâche 2 : vérification sur le workspace réel

- [ ] **Étape 1 :** lancer `python3 outils/preparer.py --session verif --config config.local.toml` deux fois. Attendu : code 0 les deux fois, avec « job l07-… déjà présent » au 2e passage (risque P1 de faux refus levé : `creator_user_name` et `userName` au même format).
- [ ] **Étape 2 :** lancer `caffeinate -i python3 outils/lane.py labs/L07-incident`. Attendu : `VERT`.
