#!/usr/bin/env python3
"""Supprime les objets d'une session de formation (jamais le warehouse)."""
import argparse
import sys
from pathlib import Path

from config import ErreurFormat, charger_config
from journal import journal
from preparer import Echec, identites, supprimer_objets, verifier_slugs

OUTIL = "net"


def nettoyer(cfg, session: str) -> int:
    """0 ok, sinon le code de l'appel en échec."""
    try:
        ids = identites(cfg)
        verifier_slugs(ids)
        journal(OUTIL, f"session {session}: nettoyage de {len(ids)} identités")
        for email in ids:
            supprimer_objets(cfg, email)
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
    a = p.parse_args(argv)
    try:
        cfg = charger_config(a.config)
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    return nettoyer(cfg, a.session)


if __name__ == "__main__":
    sys.exit(main())
