# Plan (niveau S) : `email_wu` distinct des apprenants dans `config.exemple.toml`

**Constat :** revue du ship du 2026-12-08 (audit de la doc). `config.exemple.toml` met la même adresse dans `email_wu` et `apprenants`. La garde de la lane refuse un WU listé parmi les apprenants (code 4) : une copie telle quelle échoue.

**Spec (S) :** `email_wu` de l'exemple prend la valeur fictive `00000000-1111-2222-3333-444444444444`, déjà dans `FACTICES` du scan. C'est aussi la forme réelle : un service principal, dont `current_user()` renvoie l'application id (constat du 2026-12-01). `apprenants` reste inchangé. Pas de code de production touché. Décision : valeur fictive existante plutôt qu'une nouvelle entrée `FACTICES`, pour ne pas toucher au scanner.

### Task 1
- [ ] RED : `tests/test_config.py::test_config_exemple_se_charge` vérifie aussi `cfg.email_wu not in cfg.apprenants`.
- [ ] GREEN : changer `email_wu` dans `config.exemple.toml` ; suite verte ; `python3 outils/scan_depot.py` → 0.
- [ ] Commit `fix: config.exemple.toml, email_wu distinct des apprenants (garde de la lane)`.
