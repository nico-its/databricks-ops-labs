"""Lint des étapes (spec §8.4) : un seul jeton substitué, `<slug>`, quoté dans le SQL."""
import re
from pathlib import Path

ETAPES = sorted(Path(__file__).resolve().parent.parent.glob("labs/*/etapes/*.md"))


def test_etapes_trouvees():
    assert len(ETAPES) == 10


def test_etapes_sans_ancien_jeton():
    for f in ETAPES:
        t = f.read_text(encoding="utf-8")
        assert "<votre_schéma>" not in t, f
        assert "regexp_replace" not in t, f


def test_etapes_slug_quote():
    for f in ETAPES:
        for m in re.finditer(r"formation\.(?!`<slug>`)<slug>", f.read_text(encoding="utf-8")):
            raise AssertionError(f"{f}: {m.group(0)}")
