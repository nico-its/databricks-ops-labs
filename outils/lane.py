#!/usr/bin/env python3
"""Lane de preuve : l'invariant d'un lab, rejoué sous l'identité WU (non admin) du workspace réel."""
import argparse
import json
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from cli import Resultat, env_sans_auth, executer_cmd, executer_notebook, executer_script, executer_sql
from config import Config, ErreurFormat, charger_config
from identite import slug
from journal import journal
from lab import Lab, charger_lab, rendre
from preparer import DOSSIER_CONTROLES, DOSSIER_FORMATION, reinitialiser
from sans_secret import sans_secret

OUTIL = "lane"
RACINE = Path(__file__).resolve().parent.parent
RAPPORTS = RACINE / "rapports"
DELAI_SH = 600  # secondes, temps mur ; au-delà le groupe du script est tué (comme la CLI)
DOSSIER_LANE = f"{DOSSIER_FORMATION}/lane"  # corrigés et négatifs notebook, supprimé en fin de lane
ATTENTE_MOTIF_S = 900  # attente par défaut d'un KO à motif (historique système en retard)
SONDAGE_S = 30  # secondes entre deux rejeux d'un contrôle en attente


@dataclass
class Verdict:
    lab: str
    vert: bool
    etapes: list[dict]
    duree_s: float
    code: int = 0


class _Arret(Exception):
    """Échec qui interrompt la lane (garde, remise à neuf, corrigé ou négatif en échec) avec son code."""
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _jouer(lab: Lab, cfg: Config, chemin: Path, dossier: str = DOSSIER_CONTROLES) -> Resultat:
    """Joue un script (contrôle, corrigé ou négatif) sous le profil WU, selon son extension."""
    v = {"schema": f"formation.{slug(cfg.email_wu)}", "slug": slug(cfg.email_wu), "depot_public": cfg.depot_public}
    if chemin.suffix == ".sql":
        return executer_sql(cfg.profil_wu, cfg.warehouse_id, rendre(chemin.read_text(encoding="utf-8"), v))
    if chemin.suffix == ".py":
        dest = f"{dossier}/{lab.id}/{chemin.stem}"
        executer_cmd(cfg.profil_formateur, ["workspace", "mkdirs", f"{dossier}/{lab.id}"])
        r = executer_cmd(cfg.profil_formateur, ["workspace", "import", dest, "--file", str(chemin),
                         "--language", "PYTHON", "--format", "SOURCE", "--overwrite"])
        if r.code:
            return r
        return executer_notebook(cfg.profil_wu, dest, {"schema": v["schema"], "slug": v["slug"]})
    env = {**env_sans_auth(), "DATABRICKS_CONFIG_PROFILE": cfg.profil_wu, "SCHEMA": v["schema"],
           "SLUG": v["slug"], "DEPOT_PUBLIC": cfg.depot_public}
    return executer_script([str(chemin)], env, DELAI_SH)


def _appliquer(lab, cfg, chemin: Path) -> None:
    r = _jouer(lab, cfg, chemin, DOSSIER_LANE)
    if r.code:
        raise _Arret(r.code, f"{chemin.name} en échec (code {r.code}): {r.message}")


def _controle(lab, cfg, numero: int) -> tuple[str, str]:
    """(verdict, détail) ; verdict ∈ OK, KO, ERREUR. Les codes 3 et 4 interrompent la lane."""
    c = next(c for c in lab.controles if c.numero == numero)
    r = _jouer(lab, cfg, c.chemin)
    if r.code in (3, 4):
        raise _Arret(r.code, f"contrôle {numero}: code {r.code}")
    sortie = r.lignes[0][0] if r.code == 0 and r.lignes and r.lignes[0] else None
    if sortie == "OK":
        return "OK", ""
    if isinstance(sortie, str) and sortie.startswith("KO : "):
        return "KO", sortie[5:]
    return "ERREUR", f"contrôle en erreur (code {r.code}): {r.message or sortie}"


def _garde(cfg: Config) -> None:
    """Refuse (code 4) un profil WU qui n'est pas `email_wu`, qui est un apprenant, admin, ou qui lit system.*.

    Les remises à neuf de la lane suppriment les objets de `email_wu` : elles n'ont lieu qu'après cette garde.
    """
    if cfg.email_wu in cfg.apprenants:
        raise _Arret(4, "email_wu figure parmi les apprenants : la lane effacerait ses objets")
    r = executer_cmd(cfg.profil_wu, ["current-user", "me", "-o", "json"])
    if r.code:
        raise _Arret(r.code, "identité du profil WU illisible")
    try:
        moi = json.loads(r.lignes[0][0])
        groupes = moi.get("groups", [])
        noms = {moi.get("userName"), moi.get("applicationId")}  # SP : userName vaut l'application id
    except (ValueError, IndexError, AttributeError) as e:
        raise _Arret(7, "réponse current-user inattendue") from e
    if cfg.email_wu not in noms:
        raise _Arret(4, "le profil WU n'est pas email_wu : remise à neuf refusée")
    if any(isinstance(g, dict) and g.get("display") == "admins" for g in groupes):
        raise _Arret(4, "profil WU admin : faux vert possible")
    r = executer_sql(cfg.profil_wu, cfg.warehouse_id, "SELECT 1 FROM system.access.audit LIMIT 1")
    code, message = r.code, r.message
    if code == 0:
        raise _Arret(4, "WU lit system.* : droits trop larges")
    # Un refus d'accès au warehouse (CAN_USE) donne aussi le code 4 : seule la classe SQL prouve le refus system.*.
    if code == 4 and not message.startswith("[INSUFFICIENT_PERMISSIONS]"):
        raise _Arret(4, f"garde system : refus d'accès inattendu (warehouse ? CAN_USE) : {sans_secret(message)}")
    if code != 4:
        raise _Arret(code, f"garde system : réponse inattendue (code {code})")


def _remise_a_neuf(cfg: Config) -> None:
    if (code := reinitialiser(cfg, cfg.email_wu)):
        raise _Arret(code, f"remise à neuf en échec (code {code})")


def prouver_lab(lab: Lab, cfg: Config) -> Verdict:
    debut = time.monotonic()
    etapes: list[dict] = []
    code = 0

    def attendre(etape: str, numero: int, attendu: str, motif: str | None = None) -> None:
        nonlocal code
        verdict, detail = _controle(lab, cfg, numero)
        # Attente seulement pour un OK espéré ou un KO à motif, et seulement sur KO (une ERREUR échoue vite).
        delai = (lab.attente_ok_s if attendu == "OK" else (lab.attente_ok_s or ATTENTE_MOTIF_S) if motif else 0)
        limite = time.monotonic() + delai
        autre = lambda: verdict == "KO" and (attendu == "OK" or bool(motif) and motif not in detail)  # noqa: E731
        while autre() and time.monotonic() < limite:  # historique système en retard
            time.sleep(min(SONDAGE_S, max(0, limite - time.monotonic())))
            verdict, detail = _controle(lab, cfg, numero)
        ok = verdict == attendu and (motif is None or motif in detail)
        if verdict == attendu and not ok:
            detail = f"négatif rouge pour une autre raison : {detail}"
        etapes.append({"etape": etape, "controle": numero, "attendu": attendu, "obtenu": verdict,
                       "ok": ok, "detail": detail})
        if not ok:
            code = code or 1
            journal(OUTIL, f"{lab.id} {etape} contrôle {numero}: attendu {attendu}, obtenu {verdict} {detail}")

    def arret(message: str, rc: int) -> None:
        nonlocal code
        code = code or rc
        etapes.append({"etape": "arrêt", "ok": False, "detail": message})
        journal(OUTIL, f"{lab.id} arrêt: {message}")

    numeros = sorted(c.numero for c in lab.controles)
    garde_ok = False
    try:
        try:
            _garde(cfg)
            garde_ok = True
            _remise_a_neuf(cfg)
            for n in numeros:
                attendre("vierge", n, "KO")
            for g in lab.negatifs:
                _remise_a_neuf(cfg)
                for n in numeros:
                    if n < min(g.echecs):
                        _appliquer(lab, cfg, lab.corriges[n])
                _appliquer(lab, cfg, g.script)
                for n in sorted(g.echecs):
                    attendre(f"négatif {g.script.name}", n, "KO", g.motif)
            _remise_a_neuf(cfg)
            for i, n in enumerate(numeros):
                _appliquer(lab, cfg, lab.corriges[n])
                attendre("corrigé", n, "OK")
                if i + 1 < len(numeros):
                    attendre("corrigé", numeros[i + 1], "KO")
        except (_Arret, ErreurFormat) as e:
            arret(str(e), e.code)
    finally:
        if garde_ok:  # sinon le profil n'est pas sûr : aucune remise à neuf
            try:  # ne lève jamais : une exception ici masquerait le code de la lane
                executer_cmd(cfg.profil_formateur, ["workspace", "delete", DOSSIER_LANE + "/" + lab.id, "--recursive"])
                if (rc := reinitialiser(cfg, cfg.email_wu)):
                    arret(f"remise à neuf finale en échec (code {rc})", rc)
            except Exception as e:  # noqa: BLE001
                arret(f"remise à neuf finale en erreur ({type(e).__name__}: {e})", 7)
    return Verdict(lab.id, code == 0, etapes, round(time.monotonic() - debut, 1), code)


def _publier(v: Verdict) -> None:
    rapport = sans_secret({"lab": v.lab, "vert": v.vert, "code": v.code, "duree_s": v.duree_s,
                           "etapes": v.etapes})
    RAPPORTS.mkdir(parents=True, exist_ok=True)
    chemin = RAPPORTS / f"{date.today():%Y-%m-%d}-{v.lab}.json"
    chemin.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{v.lab}: {'VERT' if v.vert else 'ROUGE'} (code {v.code}, {v.duree_s} s)")
    for e in rapport["etapes"]:
        if not e["ok"]:
            print(f"  - {e['etape']} {e.get('controle', '')}: {e['detail']}")
    print(f"rapport: {chemin.relative_to(RACINE) if chemin.is_relative_to(RACINE) else chemin.name}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=RACINE / "config.local.toml")
    p.add_argument("lab", nargs="?", type=Path)
    p.add_argument("--tous", action="store_true")
    a = p.parse_args(argv)
    if bool(a.lab) == a.tous:
        p.error("un lab ou --tous")
    try:
        cfg = charger_config(a.config)
        dossiers = sorted(d.parent for d in (RACINE / "labs").glob("*/lab.toml")) if a.tous else [a.lab]
        labs = [charger_lab(d) for d in dossiers]
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    codes = []
    for lab in labs:
        debut = time.monotonic()
        try:
            v = prouver_lab(lab, cfg)
        except Exception as e:  # noqa: BLE001 - un lab qui plante n'arrête pas --tous
            journal(OUTIL, f"{lab.id} plantage: {type(e).__name__}: {e}")
            v = Verdict(lab.id, False, [{"etape": "arrêt", "ok": False, "detail": f"plantage {type(e).__name__}: {e}"}],
                        round(time.monotonic() - debut, 1), 7)
        _publier(v)
        codes.append(v.code)
    return next((c for c in codes if c), 0)


if __name__ == "__main__":
    sys.exit(main())
