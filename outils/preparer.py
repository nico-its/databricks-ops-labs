#!/usr/bin/env python3
"""Prépare (ou remet à neuf) le workspace de formation. Chaque objet est lu avant d'être créé."""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from cahier import generer
from cli import Resultat, executer_cmd, executer_sql
from config import Config, ErreurFormat, charger_config
from identite import slug
from journal import journal
from lab import charger_lab

OUTIL = "prep"
RACINE = Path(__file__).resolve().parent.parent / "preparation"
# Hors de /Shared (où `users` a CAN_MANAGE en propre) : dossier du formateur, `users` en CAN_READ.
DOSSIER_FORMATION = "/Workspace/formation"
DOSSIER_CONTROLES = f"{DOSSIER_FORMATION}/controles"  # contrôles notebook publiés ; la lane les joue d'ici
ACL_DOSSIER = {"access_control_list": [{"group_name": "users", "permission_level": "CAN_READ"},
                                       {"group_name": "admins", "permission_level": "CAN_MANAGE"}]}
LIGNES_L11 = 20_000_000
# Objets d'un apprenant, dans l'ordre de suppression ; nettoyer.py réutilise cette liste.
OBJETS_APPRENANT = (("job", "l06"), ("job", "l07"), ("job", "l09"), ("depot_git", ""), ("dossier", "formation"),
                    ("schema", ""))
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SLUGS_RESERVES = {"commun", "default", "information_schema"}
_PRINCIPAL = re.compile(r"[\w.@+-]+")
# Slug que SQL lirait comme un nombre (`123`, `1e5`, `12l`, `7bd`…) : identifiant cassé s'il n'est pas quoté.
# Un slug qui commence seulement par un chiffre (UUID de service principal) reste un identifiant valide.
_LITTERAL = re.compile(r"\d+(e\d+)?(l|s|y|d|f|bd)?")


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
        # Chemin /Users/<identité> : ni `..` ni dossier caché ; sinon e-mail ou UUID de service principal.
        if not (_UUID.fullmatch(i) or ("@" in i and not i.startswith(".") and ".." not in i)):
            raise ErreurFormat(f"identité invalide (ni e-mail ni UUID): {i}")
        if not slug(i) or slug(i) in SLUGS_RESERVES or slug(i).startswith("lane_"):
            raise ErreurFormat(f"slug réservé ou vide pour {i}")
        if _LITTERAL.fullmatch(slug(i)):
            raise ErreurFormat(f"slug numérique pour {i} : identifiant SQL invalide")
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


def _inattendu(quoi: str, detail: str) -> Echec:
    journal(OUTIL, f"réponse inattendue de {quoi}: {detail}")
    return Echec(7)


def _lire(sortie: str, quoi: str, attendu: type = list):
    """JSON de `quoi` : liste d'objets (vide si sortie vide) ou objet ; sinon Echec(7)."""
    try:
        r = json.loads(sortie) if sortie else attendu()
    except ValueError:
        raise _inattendu(quoi, "sortie non JSON") from None
    if not isinstance(r, attendu) or (attendu is list and not all(isinstance(o, dict) for o in r)):
        raise _inattendu(quoi, f"{'liste d objets' if attendu is list else 'objet'} attendu")
    return r


def _champ(obj: dict, cle: str, quoi: str):
    if cle not in obj:
        raise _inattendu(quoi, f"clé '{cle}' absente")
    return obj[cle]


def _json(cfg: Config, *args: str, attendu: type = list):
    return _lire(_cmd(cfg, *args).lignes[0][0], " ".join(args[:2]), attendu)


def _instructions(fichier: str, **valeurs: str) -> list[str]:
    # shortcut: découpe naïve sur « ; », pas de « ; » dans les littéraux ; passer à un vrai découpeur si une vue en contient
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


def _verifier_dossier_ferme(cfg: Config, id_: int) -> None:
    """Echec(4) si un principal autre que le groupe `admins` a plus que CAN_READ sur le dossier (ACL effective,
    droits hérités compris) : un apprenant pourrait y modifier les notebooks et contrôles exécutés plus tard."""
    acl = _champ(_json(cfg, "permissions", "get", "directories", str(id_), "-o", "json", attendu=dict),
                 "access_control_list", "permissions get")
    for entree in acl:
        cle = next((k for k in ("group_name", "user_name", "service_principal_name") if k in entree), None)
        if cle is None:
            raise _inattendu("permissions get", "entrée sans principal")
        if (cle, entree[cle]) == ("group_name", "admins"):
            continue
        for droit in _champ(entree, "all_permissions", "permissions get"):
            niveau = _champ(droit, "permission_level", "permissions get")
            if niveau != "CAN_READ":
                origine = "hérité" if droit.get("inherited") else "direct"
                journal(OUTIL, f"dossier {DOSSIER_FORMATION} ouvert : {entree[cle]} a {niveau} ({origine}) ; "
                        "restreindre la racine : databricks permissions set directories 0 --json "
                        f"'{json.dumps(ACL_DOSSIER, separators=(',', ':'))}'")
                raise Echec(4)
    journal(OUTIL, f"dossier {DOSSIER_FORMATION} en lecture seule pour les apprenants")


def _notebooks(cfg: Config) -> None:
    """Notebooks du dépôt et contrôles notebook des labs : réimportés à chaque passage (pas objet d'apprenant).

    Droits du dossier rejoués à chaque passage (`set` remplace les droits directs), puis ACL effective vérifiée :
    un droit hérité de la racine du workspace ne se retire pas d'ici, la garde refuse (code 4) avant tout import.
    """
    _cmd(cfg, "workspace", "mkdirs", DOSSIER_FORMATION)
    id_ = _champ(_json(cfg, "workspace", "get-status", DOSSIER_FORMATION, "-o", "json", attendu=dict),
                 "object_id", "workspace get-status")
    _cmd(cfg, "permissions", "set", "directories", str(id_), "--json", json.dumps(ACL_DOSSIER))
    _verifier_dossier_ferme(cfg, id_)
    for nb in sorted((RACINE / "notebooks").glob("*.py")):
        _importer(cfg, f"{DOSSIER_FORMATION}/notebooks", nb)
    for d in sorted(p.parent for p in (RACINE.parent / "labs").glob("*/lab.toml")):
        lab = charger_lab(d)
        for c in lab.controles:
            if c.sorte == "notebook":
                _importer(cfg, f"{DOSSIER_CONTROLES}/{lab.id}", c.chemin)


def _principal(principal: str) -> dict:
    """`{user_name: …}` pour une adresse, `{service_principal_name: …}` pour un UUID (service principal)."""
    return {"service_principal_name" if _UUID.fullmatch(principal) else "user_name": principal}


def _acl(principal: str, niveau: str) -> dict:
    return {"access_control_list": [{**_principal(principal), "permission_level": niveau}]}


def _formateur(cfg: Config) -> str:
    """`userName` du profil formateur."""
    return _champ(_json(cfg, "current-user", "me", "-o", "json", attendu=dict), "userName", "current-user me")


def _job_id(cfg: Config, nom: str) -> int | None:
    """Id du job `nom`, None s'il n'existe pas ; Echec(7) s'il y en a plusieurs (lequel garder ?) ;
    Echec(4) si le job n'est pas celui du formateur (créateur ou tâches)."""
    jobs = _json(cfg, "jobs", "list", "--name", nom, "--expand-tasks", "-o", "json")
    if len(jobs) > 1:
        journal(OUTIL, f"jobs l07 en double : {len(jobs)} jobs {nom} (reinitialiser les supprime tous)")
        raise Echec(7)
    if not jobs:
        return None
    id_ = _champ(jobs[0], "job_id", "jobs list")
    createur = _champ(jobs[0], "creator_user_name", "jobs list")
    # Chemin lu dans le modèle (sans `{slug}`) : seul notebook qu'un job l07 a le droit d'exécuter.
    modele = json.loads((RACINE / "jobs" / "l07.json").read_text(encoding="utf-8"))
    chemin = modele["tasks"][0]["notebook_task"]["notebook_path"]
    taches = (jobs[0].get("settings") or {}).get("tasks") or []
    raisons = []
    if createur != _formateur(cfg):
        raisons.append("créateur")
    if not taches or any((t.get("notebook_task") or {}).get("notebook_path") != chemin for t in taches):
        raisons.append("tâches")
    if raisons:
        journal(OUTIL, f"job {nom} ({id_}) refusé : {', '.join(raisons)}, créateur {createur}")
        raise Echec(4)
    return id_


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
        # Sans relance : un délai sur create peut avoir créé le job, une seconde création le doublerait.
        r = executer_cmd(cfg.profil_formateur, ["jobs", "create", "--json", json.dumps({**reglages, **run_as})],
                         relance=False)
        if r.code == 3:
            if (id_ := _job_id(cfg, nom)) is None:
                journal(OUTIL, f"délai sur la création du job {nom}, job absent : relancer preparer")
                raise Echec(3)
            journal(OUTIL, f"délai sur la création du job {nom}, job retrouvé")
        else:
            id_ = _champ(_lire(_ok(r).lignes[0][0], "jobs create", dict), "job_id", "jobs create")
            journal(OUTIL, f"job {nom} créé")
    # Droits rejoués à chaque passage (sans effet s'ils sont déjà posés) : reprend un passage interrompu.
    _cmd(cfg, "permissions", "update", "jobs", str(id_), "--json", json.dumps(_acl(email, "CAN_MANAGE_RUN")))


def _textes(email: str) -> dict[str, str]:
    """Texte du notebook de chaque lab ; lève ErreurFormat si une étape est illisible."""
    s = slug(email)
    return {d.name: generer(charger_lab(d), d, s)
            for d in sorted(p.parent for p in (RACINE.parent / "labs").glob("*/lab.toml"))}


def _cahiers(cfg: Config, email: str) -> None:
    """Un notebook SQL par lab dans /Users/<email>/formation, sans écraser : le travail de l'apprenant est gardé.

    Textes générés avant tout appel (une étape illisible lève ErreurFormat avant tout import) ; droit posé avant
    les imports : un passage interrompu laisse l'apprenant maître de son dossier.
    """
    s = slug(email)
    textes = _textes(email)
    dossier = f"/Users/{email}/formation"
    _cmd(cfg, "workspace", "mkdirs", dossier)
    id_ = _champ(_json(cfg, "workspace", "get-status", dossier, "-o", "json", attendu=dict),
                 "object_id", "workspace get-status")
    _cmd(cfg, "permissions", "update", "directories", str(id_), "--json", json.dumps(_acl(email, "CAN_MANAGE")))
    journal(OUTIL, f"dossier formation de {s} : CAN_MANAGE posé")
    with tempfile.TemporaryDirectory() as tmp:
        for nom, texte in textes.items():
            f = Path(tmp) / f"{nom}.sql"
            f.write_text(texte, encoding="utf-8")
            # Relance sur délai : un import fait au 1er essai rend « already exists » au 2e, journalisé gardé.
            r = executer_cmd(cfg.profil_formateur, ["workspace", "import", f"{dossier}/{nom}", "--file", str(f),
                                                    "--language", "SQL", "--format", "SOURCE"])
            if r.code and "already exists" in r.message:
                journal(OUTIL, f"notebook {nom} de {s} déjà présent (gardé)")
                continue
            _ok(r)
            journal(OUTIL, f"notebook {nom} de {s} créé")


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
    _cahiers(cfg, email)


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
    """Dossiers Git directs de `dossier` ; `repos list` rend [] sur certains workspaces, d'où `workspace list`.

    Dossier absent (apprenant jamais connecté) : []. Tout autre échec remonte son code.
    """
    r = executer_cmd(cfg.profil_formateur, ["workspace", "list", dossier, "-o", "json"])
    if r.code and "RESOURCE_DOES_NOT_EXIST" in r.message:
        journal("net", f"{dossier} absent : aucun dossier Git")
        return []
    objets = _lire(_ok(r).lignes[0][0], "workspace list")
    return [o for o in objets if isinstance(o.get("directory_info"), dict) and o["directory_info"].get("is_git_folder")]


def _sans_workspace(chemin) -> str:
    """`/Workspace/Shared/x` et `/Shared/x` désignent le même objet : forme courte."""
    return str(chemin).removeprefix("/Workspace")


def _supprimer_depots(cfg: Config, email: str, s: str) -> None:
    """Supprime le dossier Git de l'apprenant (même URL que depot_public) et le négatif de L08 sous /Shared."""
    url = cfg.depot_public.rstrip("/").removesuffix(".git")
    for o in _dossiers_git(cfg, f"/Users/{email}"):
        r = _json(cfg, "repos", "get", str(_champ(o, "object_id", "workspace list")), "-o", "json", attendu=dict)
        if (_sans_workspace(r.get("path", "")).startswith(f"/Users/{email}/")
                and str(r.get("url", "")).rstrip("/").removesuffix(".git") == url):
            _cmd(cfg, "repos", "delete", str(_champ(r, "id", "repos get")))
            journal("net", f"dossier Git {r.get('path')} supprimé")
    for o in _dossiers_git(cfg, "/Shared"):
        # Le négatif de L08 crée /Workspace/Shared/l08-<slug> ; le listing peut rendre l'une ou l'autre forme.
        if _sans_workspace(o.get("path", "")) == f"/Shared/l08-{s}":
            _cmd(cfg, "repos", "delete", str(_champ(o, "object_id", "workspace list")))
            journal("net", f"dossier Git {o['path']} supprimé")


def supprimer_objets(cfg: Config, email: str) -> None:
    """Supprime les objets de `OBJETS_APPRENANT` de l'apprenant (idempotent)."""
    s = slug(email)
    for genre, prefixe in OBJETS_APPRENANT:
        if genre == "job":
            nom = f"{prefixe}-{s}"
            for j in _json(cfg, "jobs", "list", "--name", nom, "-o", "json"):
                _cmd(cfg, "jobs", "delete", str(_champ(j, "job_id", "jobs list")))
                journal("net", f"job {nom} supprimé")
        elif genre == "depot_git":
            _supprimer_depots(cfg, email, s)
        elif genre == "dossier":
            r = executer_cmd(cfg.profil_formateur, ["workspace", "delete", f"/Users/{email}/{prefixe}", "--recursive"])
            # CLI réelle : « Error: Path (…) doesn't exist. », sans RESOURCE_DOES_NOT_EXIST (relevé 2026-12-09).
            if r.code and ("doesn't exist" in r.message or "RESOURCE_DOES_NOT_EXIST" in r.message):
                journal("net", f"dossier {prefixe} de {s} absent")
            else:
                _ok(r)
                journal("net", f"dossier {prefixe} de {s} supprimé")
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
        _textes(email)  # étape mal formée : code 7 avant toute suppression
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
