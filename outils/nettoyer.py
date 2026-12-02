#!/usr/bin/env python3
"""Supprime les objets d'une session de formation (jamais le warehouse)."""
import argparse
import sys
import time
from pathlib import Path

from config import ErreurFormat, charger_config
from journal import journal
from preparer import Echec, _cmd, _json, _sql, identites, supprimer_objets, verifier_slugs

OUTIL = "net"
AGE_ORPHELIN_H = 24


def _orphelins(cfg) -> None:
    lignes = _sql(cfg, "SELECT schema_name, timestampdiff(HOUR, created, current_timestamp()) AS age_h "
                       "FROM formation.information_schema.schemata WHERE schema_name LIKE 'lane\\_%'").lignes
    for nom, age in lignes:
        if age is None:
            journal(OUTIL, f"schéma {nom}: date de création inconnue, ignoré")
        elif int(age) > AGE_ORPHELIN_H:
            _sql(cfg, f"DROP SCHEMA IF EXISTS formation.`{nom}` CASCADE")
            journal(OUTIL, f"schéma orphelin {nom} supprimé")
    limite = (time.time() - AGE_ORPHELIN_H * 3600) * 1000
    for j in _json(cfg, "jobs", "list", "-o", "json"):
        nom = j.get("settings", {}).get("name", "")
        if nom.startswith("lane-") and j.get("created_time", limite) < limite:
            _cmd(cfg, "jobs", "delete", str(j["job_id"]))
            journal(OUTIL, f"job orphelin {nom} supprimé")


def nettoyer(cfg, session: str, orphelins: bool) -> int:
    """0 ok, sinon le code de l'appel en échec."""
    try:
        ids = identites(cfg)
        verifier_slugs(ids)
        journal(OUTIL, f"session {session}: nettoyage de {len(ids)} identités")
        for email in ids:
            supprimer_objets(cfg, email)
        if orphelins:
            _orphelins(cfg)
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
    p.add_argument("--orphelins", action="store_true")
    a = p.parse_args(argv)
    try:
        cfg = charger_config(a.config)
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    return nettoyer(cfg, a.session, a.orphelins)


if __name__ == "__main__":
    sys.exit(main())
