"""Scan de confidentialité : aucune valeur ITS ni jeton dans les fichiers suivis par Git.

Usage : python3 outils/scan_depot.py [fichier ...] | --stdin
Sortie : 0 propre, 6 trouvaille, 7 fichier explicite illisible. Valeurs fictives : liste FACTICES.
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
# Valeurs fictives (config.exemple.toml, tests) : seules tolérées (exacte, casse ignorée, `_` lu `-`).
FACTICES = {"dbc-1a2b3c4d-5e6f.cloud.databricks.com", "00000000-1111-2222-3333-444444444444",
            "11111111-2222-3333-4444-555555555555", "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0",
            "0f1e2d3c-aaaa-bbbb-cccc-dddddddddddd", "0000000000000000"}
ITS = re.compile(r"[\w.+-]+@(?:[\w-]+\.)*itsgroup\.com", re.I)
# Hôte ITS nu (sous-domaine ou URL du domaine) ; le domaine précédé de `@` seul reste permis.
HOTE_ITS = re.compile(r"(?<![\w@.-])(?:[\w-]+\.)*itsgroup\.com\b", re.I)
# UUID nu, tirets ou soulignés (schéma d'un service principal) : compte, application, etc.
UUID = re.compile(r"(?<![0-9a-f])[0-9a-f]{8}[-_][0-9a-f]{4}[-_][0-9a-f]{4}[-_][0-9a-f]{4}[-_][0-9a-f]{12}"
                  r"(?![0-9a-f])", re.I)
HEX16 = r"(?<![0-9a-f])[0-9a-f]{16}(?![0-9a-f])"
# 16 hex à 40 caractères au plus après « warehouse », fin de ligne et ligne suivante comprises.
WAREHOUSE = re.compile(r"warehouse.{0,40}?" + HEX16, re.I | re.S)
WORKSPACE = re.compile(r"\?o=\d+")
# (catégorie, motif, exemptable) : seuls PEM/JWT/AKIA… du fichier de jeux d'essai sont exemptables.
REGLES = [("secret", PREFIXES, True), ("secret", JWT, True), ("secret", PEM_DEBUT, True),
          ("secret", DATABRICKS, False), ("its", ITS, False), ("its", HOTE_ITS, False), ("uuid", UUID, False),
          ("warehouse", WAREHOUSE, False), ("workspace", WORKSPACE, False)]
# Jeux d'essai de faux secrets (clés PEM, JWT, AKIA) : chemin exact relatif au dépôt.
FIXTURE = "tests/test_sans_secret.py"


class Trouvaille(NamedTuple):
    chemin: str
    ligne: int
    motif: str


def _relatif(chemin: str) -> str:
    try:
        return Path(chemin).resolve().relative_to(RACINE.resolve()).as_posix()
    except ValueError:
        return chemin


def _valeur(cat: str, m: re.Match) -> str:
    v = re.findall(HEX16, m.group(), re.I)[-1] if cat == "warehouse" else m.group()
    return v.lower().replace("_", "-")


def _scanner_texte(chemin: str, texte: str) -> list[Trouvaille]:
    """`chemin` = "<stdin>" : le chemin suit les en-têtes `+++ b/…` d'un `git log -p`."""
    trouvees, courant, lignes = [], chemin, texte.splitlines()
    for n, ligne in enumerate(lignes, 1):
        if chemin == "<stdin>" and ligne.startswith("+++ "):
            courant = ligne[4:].removeprefix("b/")
        fenetre = ligne + "\n" + lignes[n] if n < len(lignes) else ligne
        for cat, motif, exemptable in REGLES:
            if exemptable and _relatif(courant) == FIXTURE:
                continue
            cible = fenetre if cat == "warehouse" else ligne
            if any(_valeur(cat, m) not in FACTICES for m in motif.finditer(cible)):
                trouvees.append(Trouvaille(chemin, n, cat))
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
    illisibles = 0
    if "--stdin" in argv:
        trouvees = _scanner_texte("<stdin>", sys.stdin.read())
    elif argv:
        lisibles = []
        for a in argv:
            try:
                Path(a).read_text()
                lisibles.append(Path(a))
            except (OSError, UnicodeDecodeError):
                journal("scan", f"{a} illisible")
                illisibles += 1
        trouvees = scanner(lisibles)
    else:
        trouvees = scanner(_suivis())
    for t in trouvees:  # jamais la valeur trouvée
        journal("scan", f"{t.chemin} ligne {t.ligne} motif {t.motif}")
    journal("scan", f"{len(trouvees)} trouvaille(s)")
    return 6 if trouvees else 7 if illisibles else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
