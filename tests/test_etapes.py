"""Lint des étapes (spec §8.4) : un seul jeton substitué, `<slug>`, quoté dans le SQL."""
import re
from pathlib import Path

ETAPES = sorted(Path(__file__).resolve().parent.parent.glob("labs/*/etapes/*.md"))


def test_etapes_trouvees():
    assert len(ETAPES) == len(list(Path(__file__).resolve().parent.parent.glob("labs/*/lab.toml")))


def test_etapes_sans_ancien_jeton():
    for f in ETAPES:
        t = f.read_text(encoding="utf-8")
        assert "<votre_schéma>" not in t, f
        assert "regexp_replace" not in t, f


def test_etapes_slug_quote():
    for f in ETAPES:
        for m in re.finditer(r"formation\.(?!`<slug>`)<slug>", f.read_text(encoding="utf-8")):
            raise AssertionError(f"{f}: {m.group(0)}")


def test_a_completer_dans_bloc_sql():
    for lab in ("L04", "L05", "L07"):
        t = next(f for f in ETAPES if f"/{lab}-" in str(f)).read_text(encoding="utf-8")
        blocs = re.findall(r"^\s*```sql\n(.*?)```", t, re.S | re.M)
        assert any("<à compléter>" in b for b in blocs), lab


def test_slug_pas_dans_code_inline_simple():
    # `…`<slug>`…` : un code inline à un seul accent grave ne peut pas en contenir un autre.
    for f in ETAPES:
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("   ```") or ligne.startswith("```"):
                continue
            assert not re.search(r"(?<!`)`[^`\n]*`<slug>`[^`\n]*`(?!`)", ligne), (f, ligne)
