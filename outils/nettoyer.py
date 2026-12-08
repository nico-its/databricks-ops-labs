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
    """0 ok, sinon le code du premier échec ; une identité en échec n'arrête pas les suivantes."""
    try:
        ids = identites(cfg)
        verifier_slugs(ids)
    except ErreurFormat as e:
        journal(OUTIL, str(e))
        return e.code
    journal(OUTIL, f"session {session}: nettoyage de {len(ids)} identités")
    codes, restantes = [], []
    for email in ids:
        try:
            supprimer_objets(cfg, email)
        except Echec as e:
            journal(OUTIL, f"{email}: échec (code {e.code})")
            codes.append(e.code)
            restantes.append(email)
    if restantes:
        journal(OUTIL, f"identités restantes: {', '.join(restantes)}")
    return codes[0] if codes else 0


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
