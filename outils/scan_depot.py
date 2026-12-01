"""Scan de confidentialité : aucune valeur ITS ni jeton dans les fichiers suivis par Git.

Usage : python3 outils/scan_depot.py [fichier ...] | --stdin
Sortie : 0 propre, 6 trouvaille. Valeurs fictives tolérées : celles écrites dans config.exemple.toml.
"""
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from journal import journal  # noqa: E402
from sans_secret import DATABRICKS, JWT, PEM_DEBUT, PREFIXES  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
EXEMPLE = RACINE / "config.exemple.toml"
MOTIFS = {
    "secret": [PREFIXES, JWT, PEM_DEBUT, DATABRICKS],
    "its": [re.compile(r"[\w.+-]+@itsgroup\.com", re.I)],
    "compte": [re.compile(r"account\w*\W{0,5}[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)],
}


class Trouvaille(NamedTuple):
    chemin: str
    ligne: int
    motif: str


def _factices() -> str:
    return EXEMPLE.read_text() if EXEMPLE.exists() else ""


# Jeux d'essai de faux secrets (clés PEM, JWT) : exclus de la catégorie « secret » seulement.
FIXTURES_SECRETS = ("tests/test_sans_secret.py",)


def _scanner_texte(chemin: str, texte: str) -> list[Trouvaille]:
    factices = _factices()
    trouvees = []
    for n, ligne in enumerate(texte.splitlines(), 1):
        for nom, motifs in MOTIFS.items():
            if nom == "secret" and chemin.endswith(FIXTURES_SECRETS):
                continue
            for motif in motifs:
                if any(m.group() not in factices for m in motif.finditer(ligne)):
                    trouvees.append(Trouvaille(chemin, n, nom))
    return trouvees


def scanner(chemins: list[Path]) -> list[Trouvaille]:
    trouvees = []
    for c in chemins:
        try:
            texte = Path(c).read_text()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue  # binaire ou fichier supprimé : rien à lire
        trouvees += _scanner_texte(str(c), texte)
    return trouvees


def _suivis() -> list[Path]:
    sortie = subprocess.run(["git", "ls-files"], cwd=RACINE, capture_output=True, text=True, check=True)
    return [RACINE / f for f in sortie.stdout.splitlines()]


def main(argv: list[str]) -> int:
    if "--stdin" in argv:
        trouvees = _scanner_texte("<stdin>", sys.stdin.read())
    else:
        trouvees = scanner([Path(a) for a in argv] or _suivis())
    for t in trouvees:  # jamais la valeur trouvée
        journal("scan", f"{t.chemin} ligne {t.ligne} motif {t.motif}")
    journal("scan", f"{len(trouvees)} trouvaille(s)")
    return 6 if trouvees else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
