#!/usr/bin/env python3
"""Prépare (ou remet à neuf) le workspace de formation. Chaque objet est lu avant d'être créé."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

from cli import Resultat, executer_cmd, executer_sql
from config import Config, ErreurFormat, charger_config
from identite import slug
from journal import journal
from lab import charger_lab

OUTIL = "prep"
RACINE = Path(__file__).resolve().parent.parent / "preparation"
# Hors de /Shared (où `users` a CAN_MANAGE en propre) : dossier du formateur, `users` en CAN_READ.
DOSSIER_FORMATION = "/Workspace/formation"
ACL_DOSSIER = {"access_control_list": [{"group_name": "users", "permission_level": "CAN_READ"},
                                       {"group_name": "admins", "permission_level": "CAN_MANAGE"}]}
LIGNES_L11 = 20_000_000
# Objets d'un apprenant, dans l'ordre de suppression ; nettoyer.py réutilise cette liste.
OBJETS_APPRENANT = (("job", "l06"), ("job", "l07"), ("job", "l09"), ("depot_git", ""), ("schema", ""))
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SLUGS_RESERVES = {"commun", "default", "information_schema"}
_PRINCIPAL = re.compile(r"[\w.@+-]+")


class Echec(Exception):
    def __init__(self, code: int):
        super().__init__(code)
        self.code = code


def identites(cfg: Config) -> list[str]:
    """Apprenants de la configuration puis le WU de test, sans doublon."""
    return list(dict.fromkeys([*cfg.apprenants, cfg.email_wu]))


def verifier_slugs(identites_: list[str]) -> None:
    """Lève ErreurFormat si une identité est invalide ou si deux donnent le même slug."""
    vus: dict[str, str] = {}
    for i in identites_:
        if not _PRINCIPAL.fullmatch(i):
            raise ErreurFormat(f"identité invalide: {i}")
        if not slug(i) or slug(i) in SLUGS_RESERVES or slug(i).startswith("lane_"):
            raise ErreurFormat(f"slug réservé ou vide pour {i}")
        if (autre := vus.setdefault(slug(i), i)) != i:
            raise ErreurFormat(f"collision de slug '{slug(i)}': {autre} et {i}")


def _ok(r: Resultat) -> Resultat:
    if r.code != 0:
        raise Echec(r.code)
    return r


def _sql(cfg: Config, sql: str, delai: int = 180) -> Resultat:
    return _ok(executer_sql(cfg.profil_formateur, cfg.warehouse_id, sql, delai))


def _cmd(cfg: Config, *args: str) -> Resultat:
    return _ok(executer_cmd(cfg.profil_formateur, list(args)))


def _json(cfg: Config, *args: str):
    sortie = _cmd(cfg, *args).lignes[0][0]
    return json.loads(sortie) if sortie else []


def _instructions(fichier: str, **valeurs: str) -> list[str]:
    texte = "\n".join(ligne for ligne in (RACINE / fichier).read_text(encoding="utf-8").splitlines()
                      if not ligne.startswith("--"))
    for k, v in valeurs.items():
        texte = texte.replace("{" + k + "}", str(v))
    return [s.strip() for s in texte.split(";") if s.strip()]


def _existe(cfg: Config, sql: str) -> bool:
    return bool(_sql(cfg, sql).lignes)


def _creer(cfg: Config, nom: str, existe: str, fichier: str, delai: int = 180, **valeurs: str) -> bool:
    """Exécute `fichier` si la requête `existe` ne renvoie rien ; True si créé."""
    if _existe(cfg, existe):
        journal(OUTIL, f"{nom} déjà présent")
        return False
    for s in _instructions(fichier, **valeurs):
        _sql(cfg, s, delai)
    journal(OUTIL, f"{nom} créé")
    return True


def _tables(schema: str, table: str) -> str:
    return (f"SELECT 1 FROM formation.information_schema.tables "
            f"WHERE table_schema = '{schema}' AND table_name = '{table}'")


def _vue(cfg: Config, nom: str) -> None:
    """Vue de 05-vues.sql : contenu du dépôt, recréée à chaque passage (comme les notebooks)."""
    _sql(cfg, next(s for s in _instructions("05-vues.sql") if f"commun.{nom} " in s))
    journal(OUTIL, f"vue {nom} mise à jour")


def _evenements(cfg: Config) -> None:
    try:
        lignes = int(os.environ.get("LABS_LIGNES_L11", LIGNES_L11))
    except ValueError as e:
        raise ErreurFormat("LABS_LIGNES_L11 doit être un entier") from e
    if _existe(cfg, _tables("commun", "evenements")):
        n = _sql(cfg, "SELECT count(*) FROM formation.commun.evenements").lignes
        journal(OUTIL, f"table evenements déjà présent ({n[0][0] if n else '?'} lignes)")
        return
    for s in _instructions("04-donnees-l11.sql", lignes=str(lignes)):
        _sql(cfg, s, 1800)
    journal(OUTIL, "table evenements créé")


def _importer(cfg: Config, dossier: str, nb: Path) -> None:
    _cmd(cfg, "workspace", "mkdirs", dossier)
    _cmd(cfg, "workspace", "import", f"{dossier}/{nb.stem}", "--file", str(nb),
         "--language", "PYTHON", "--format", "SOURCE", "--overwrite")
    journal(OUTIL, f"notebook {dossier.removeprefix(DOSSIER_FORMATION + '/')}/{nb.stem} mis à jour")


def _notebooks(cfg: Config) -> None:
    """Notebooks du dépôt et contrôles notebook des labs : réimportés à chaque passage (pas objet d'apprenant).

    Droits du dossier rejoués à chaque passage (`set` remplace les droits directs). Limite : un droit hérité
    de la racine du workspace (CAN_MANAGE pour `users` sur certains workspaces) ne se retire pas d'ici.
    """
    _cmd(cfg, "workspace", "mkdirs", DOSSIER_FORMATION)
    id_ = _json(cfg, "workspace", "get-status", DOSSIER_FORMATION, "-o", "json")["object_id"]
    _cmd(cfg, "permissions", "set", "directories", str(id_), "--json", json.dumps(ACL_DOSSIER))
    for nb in sorted((RACINE / "notebooks").glob("*.py")):
        _importer(cfg, f"{DOSSIER_FORMATION}/notebooks", nb)
    for d in sorted(p.parent for p in (RACINE.parent / "labs").glob("*/lab.toml")):
        lab = charger_lab(d)
        for c in lab.controles:
            if c.sorte == "notebook":
                _importer(cfg, f"{DOSSIER_FORMATION}/controles/{lab.id}", c.chemin)


def _principal(principal: str) -> dict:
    """`{user_name: …}` pour une adresse, `{service_principal_name: …}` pour un UUID (service principal)."""
    return {"service_principal_name" if _UUID.fullmatch(principal) else "user_name": principal}


def _acl(principal: str, niveau: str) -> dict:
    return {"access_control_list": [{**_principal(principal), "permission_level": niveau}]}


def _job_id(cfg: Config, nom: str) -> int | None:
    jobs = _json(cfg, "jobs", "list", "--name", nom, "-o", "json")
    return jobs[0]["job_id"] if jobs else None


def _job_l07(cfg: Config, email: str) -> None:
    nom = f"l07-{slug(email)}"
    id_ = _job_id(cfg, nom)
    # run_as : le run tourne sous l'apprenant, jamais sous le formateur qui crée le job (sinon un apprenant
    # qui modifie le notebook exécute son code avec les droits admin). Pour un service principal, le
    # formateur doit avoir le rôle « Service principal: User » sur lui.
    run_as = {"run_as": _principal(email)}
    if id_ is not None:
        journal(OUTIL, f"job {nom} déjà présent")
        # Rejoué à chaque passage : un job créé avant ce réglage tournait sous le formateur.
        _cmd(cfg, "jobs", "update", "--json", json.dumps({"job_id": id_, "new_settings": run_as}))
    else:
        reglages = json.loads((RACINE / "jobs" / "l07.json").read_text(encoding="utf-8").replace("{slug}", slug(email)))
        id_ = json.loads(_cmd(cfg, "jobs", "create", "--json", json.dumps({**reglages, **run_as})).lignes[0][0])["job_id"]
        journal(OUTIL, f"job {nom} créé")
    # Droits rejoués à chaque passage (sans effet s'ils sont déjà posés) : reprend un passage interrompu.
    _cmd(cfg, "permissions", "update", "jobs", str(id_), "--json", json.dumps(_acl(email, "CAN_MANAGE_RUN")))


def _apprenant(cfg: Config, email: str) -> None:
    s = slug(email)
    _creer(cfg, f"schéma {s}", f"SELECT 1 FROM formation.information_schema.schemata WHERE schema_name = '{s}'",
           "02-schemas.sql", slug=s)
    # GRANT et permissions update sont sans effet s'ils sont déjà posés : rejoués à chaque passage.
    for g in _instructions("03-grants.sql", slug=s, principal=email):
        _sql(cfg, g)
    _cmd(cfg, "permissions", "update", "warehouses", cfg.warehouse_id, "--json",
         json.dumps(_acl(email, "CAN_USE")))
    _job_l07(cfg, email)


def preparer(cfg: Config, session: str) -> int:
    """Crée ce qui manque pour la session ; 0 ok, sinon le code de l'appel en échec."""
    try:
        ids = identites(cfg)
        verifier_slugs(ids)
        journal(OUTIL, f"session {session}: {len(ids)} identités")
        _creer(cfg, "catalogue formation",
               "SELECT 1 FROM system.information_schema.catalogs WHERE catalog_name = 'formation'",
               "01-catalogue.sql")
        # 02-schemas.sql contient aussi le schéma de l'apprenant : seule sa 1re instruction sert ici.
        if _existe(cfg, "SELECT 1 FROM formation.information_schema.schemata WHERE schema_name = 'commun'"):
            journal(OUTIL, "schéma commun déjà présent")
        else:
            _sql(cfg, _instructions("02-schemas.sql")[0])
            journal(OUTIL, "schéma commun créé")
        for nom in ("mon_audit", "mes_requetes"):
            _vue(cfg, nom)
        _evenements(cfg)
        _notebooks(cfg)
        for email in ids:
            _apprenant(cfg, email)
        return 0
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    except Echec as e:
        journal(OUTIL, f"échec (code {e.code})")
        return e.code


def _dossiers_git(cfg: Config, dossier: str) -> list[dict]:
    """Dossiers Git directs de `dossier` ; `repos list` rend [] sur certains workspaces, d'où `workspace list`."""
    r = executer_cmd(cfg.profil_formateur, ["workspace", "list", dossier, "-o", "json"])
    objets = json.loads(r.lignes[0][0] or "[]") if r.code == 0 and r.lignes else []
    return [o for o in objets if (o.get("directory_info") or {}).get("is_git_folder")]


def _supprimer_depots(cfg: Config, email: str, s: str) -> None:
    """Supprime le dossier Git de l'apprenant (même URL que depot_public) et le négatif de L08 sous /Shared."""
    url = cfg.depot_public.rstrip("/").removesuffix(".git")
    for o in _dossiers_git(cfg, f"/Users/{email}"):
        r = _json(cfg, "repos", "get", str(o["object_id"]), "-o", "json")
        if r.get("path", "").startswith(f"/Users/{email}/") and r.get("url", "").rstrip("/").removesuffix(".git") == url:
            _cmd(cfg, "repos", "delete", str(r["id"]))
            journal("net", f"dossier Git {r.get('path')} supprimé")
    for o in _dossiers_git(cfg, "/Shared"):
        if o.get("path") == f"/Shared/l08-{s}":
            _cmd(cfg, "repos", "delete", str(o["object_id"]))
            journal("net", f"dossier Git {o['path']} supprimé")


def supprimer_objets(cfg: Config, email: str) -> None:
    """Supprime les objets de `OBJETS_APPRENANT` de l'apprenant (idempotent)."""
    s = slug(email)
    for genre, prefixe in OBJETS_APPRENANT:
        if genre == "job":
            nom = f"{prefixe}-{s}"
            for j in _json(cfg, "jobs", "list", "--name", nom, "-o", "json"):
                _cmd(cfg, "jobs", "delete", str(j["job_id"]))
                journal("net", f"job {nom} supprimé")
        elif genre == "depot_git":
            _supprimer_depots(cfg, email, s)
        else:
            _sql(cfg, f"DROP SCHEMA IF EXISTS formation.`{s}` CASCADE")
            journal("net", f"schéma {s} supprimé")
    # Fichiers du déploiement bundle de L09 (absent = code ignoré).
    executer_cmd(cfg.profil_formateur, ["workspace", "delete", f"/Users/{email}/.bundle/l09-bundle", "--recursive"])


def reinitialiser(cfg: Config, email: str) -> int:
    """Remet l'apprenant à neuf : supprime ses objets puis recrée schéma, grants et job l07 cassé."""
    try:
        verifier_slugs(identites(cfg))
        if email not in identites(cfg):
            raise ErreurFormat(f"identité hors configuration: {email}")
        supprimer_objets(cfg, email)
        _apprenant(cfg, email)
        return 0
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    except Echec as e:
        journal(OUTIL, f"échec (code {e.code})")
        return e.code


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--session", required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--reinitialiser", metavar="EMAIL")
    a = p.parse_args(argv)
    try:
        cfg = charger_config(a.config)
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    return reinitialiser(cfg, a.reinitialiser) if a.reinitialiser else preparer(cfg, a.session)


if __name__ == "__main__":
    sys.exit(main())
