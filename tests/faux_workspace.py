"""Faux workspace en mémoire : remplace `executer_cmd` / `executer_sql` et journalise les appels."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from cli import Resultat  # noqa: E402


class FauxWorkspace:
    def __init__(self):
        self.appels: list[str] = []
        self.existe: set[str] = set()      # "catalog", "schema:x", "table:s.t", "notebook"
        self.jobs: dict[str, tuple[int, dict]] = {}  # nom -> (id, réglages)
        self.repos: list[dict] = []
        self.importes: set[str] = set()     # chemins importés (workspace import)
        self.lignes_sql: dict[str, list] = {}  # fragment de SQL -> lignes renvoyées
        self.jobs_liste: list[dict] = []   # sortie de `jobs list` sans --name
        self.sans_relance: list[str] = []  # commandes passées avec relance=False
        self.formateur = "formateur@x.fr"  # userName de `current-user me`
        self.createurs: dict[str, str] = {}  # nom de job -> créateur
        # ACL effective de /Workspace/formation : relevé réel du 2026-12-08 après restriction de la racine
        self.acl_dossier = {"access_control_list": [
            {"group_name": "users", "all_permissions": [{"permission_level": "CAN_READ", "inherited": False},
                                                         {"permission_level": "CAN_READ", "inherited": True}]},
            {"group_name": "admins", "all_permissions": [{"permission_level": "CAN_MANAGE", "inherited": False}]}]}
        self._n = 100

    def brancher(self, monkeypatch, module):
        monkeypatch.setattr(module, "executer_cmd", self.cmd)
        monkeypatch.setattr(module, "executer_sql", self.sql)

    def sql(self, profil, warehouse_id, sql, delai=180):
        self.appels.append("sql: " + " ".join(sql.split()))
        for frag, lignes in self.lignes_sql.items():
            if frag in sql:
                return Resultat(0, lignes, "")
        if "count(*)" in sql:
            return Resultat(0, [["42"]], "")
        if sql.lstrip().upper().startswith("SELECT 1"):
            return Resultat(0, [["1"]] if self._cle(sql) in self.existe else [], "")
        if m := re.search(r"CREATE (?:OR REPLACE )?(CATALOG|SCHEMA|VIEW|TABLE)(?: IF NOT EXISTS)? (\S+)", sql):
            genre, nom = m.groups()
            self.existe.add({"CATALOG": "catalog", "SCHEMA": "schema:" + nom.split(".")[-1].strip("`")}.get(
                genre, "table:" + ".".join(nom.split(".")[1:])))
        if m := re.search(r"DROP SCHEMA (?:IF EXISTS )?formation\.`?(\w+)", sql):
            self.existe.discard("schema:" + m.group(1))
        return Resultat(0, [], "")

    @staticmethod
    def _cle(sql):
        if "information_schema.catalogs" in sql:
            return "catalog"
        if "information_schema.schemata" in sql:
            return "schema:" + re.search(r"schema_name = '(\w+)'", sql).group(1)
        return "table:{}.{}".format(*re.search(r"table_schema = '(\w+)' AND table_name = '(\w+)'", sql).groups())

    def cmd(self, profil, args, delai=180, relance=True):
        self.appels.append(" ".join(args))
        if not relance:
            self.sans_relance.append(" ".join(args))
        a = " ".join(args[:2])
        if a == "workspace get-status":
            id_ = 5151 if args[2].startswith("/Users/") else 4242
            return Resultat(0, [[json.dumps({"object_id": id_, "path": args[2]})]], "")
        if a == "jobs list":
            if "--name" in args:
                nom = args[args.index("--name") + 1]
                j = self.jobs.get(nom)
                if not j:
                    return Resultat(0, [["[]"]], "")
                reglages = dict(j[1])
                if "--expand-tasks" not in args:  # comme l'API réelle : sans le drapeau, pas de `tasks`
                    reglages.pop("tasks", None)
                return Resultat(0, [[json.dumps([{"job_id": j[0], "creator_user_name": self.createurs.get(
                    nom, self.formateur), "settings": reglages}])]], "")
            return Resultat(0, [[json.dumps(self.jobs_liste)]], "")
        if a == "jobs create":
            reglages = json.loads(args[args.index("--json") + 1])
            self._n += 1
            self.jobs[reglages["name"]] = (self._n, reglages)
            self.createurs[reglages["name"]] = self.formateur
            return Resultat(0, [[json.dumps({"job_id": self._n})]], "")
        if a == "current-user me":
            return Resultat(0, [[json.dumps({"userName": self.formateur})]], "")
        if a == "jobs delete":
            self.jobs = {k: v for k, v in self.jobs.items() if str(v[0]) != args[2]}
        if a == "permissions get" and args[2] == "directories":
            return Resultat(0, [[json.dumps(self.acl_dossier)]], "")
        if a == "workspace import":
            if args[2] in self.importes and "--overwrite" not in args:
                return Resultat(1, [], f"Error: {args[2]} already exists. Please pass overwrite=true to overwrite it.")
            self.importes.add(args[2])
            self.existe.add("notebook")
        if a == "workspace delete" and "--recursive" in args:
            restants = {c for c in self.importes if c != args[2] and not c.startswith(args[2] + "/")}
            if restants == self.importes and args[2].startswith("/Users/"):  # message réel relevé le 2026-12-09
                return Resultat(1, [], f"Error: Path ({args[2]}) doesn't exist.")
            self.importes = restants
        if a == "repos list":  # vide sur le workspace réel : le code ne doit pas s'y fier
            return Resultat(0, [["[]"]], "")
        if a == "workspace list":
            objets = [{"object_id": r["id"], "path": r["path"], "directory_info": {"is_git_folder": True}}
                      for r in self.repos  # le workspace accepte /Shared comme /Workspace/Shared
                      if r["path"].removeprefix("/Workspace").rsplit("/", 1)[0] == args[2].removeprefix("/Workspace")]
            return Resultat(0, [[json.dumps(objets)]], "")
        if a == "repos get":
            return Resultat(0, [[json.dumps(next(r for r in self.repos if str(r["id"]) == args[2]))]], "")
        return Resultat(0, [["{}"]], "")
