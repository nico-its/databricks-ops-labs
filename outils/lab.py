"""Chargement et validation d'un lab (`lab.toml` et ses fichiers)."""
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from config import ErreurFormat

JOURS = ("J1", "J2", "J3", "plus-loin")
SORTES = {".sql": "sql", ".py": "notebook", ".sh": "sh"}


@dataclass(frozen=True)
class Controle:
    numero: int
    chemin: Path
    sorte: Literal["sql", "notebook", "sh"]


@dataclass(frozen=True)
class Negatif:
    script: Path
    echecs: list[int]


@dataclass(frozen=True)
class Lab:
    id: str
    titre: str
    jour: Literal["J1", "J2", "J3", "plus-loin"]
    duree_min: int
    droits: list[str]
    controles: list[Controle]
    corriges: dict[int, Path]
    negatifs: list[Negatif]


def _existant(dossier: Path, rel: str) -> Path:
    p = dossier / rel
    if not p.is_file():
        raise ErreurFormat(f"fichier absent: {rel}")
    return p


def charger_lab(dossier: Path) -> Lab:
    """Lit `dossier/lab.toml` ; lève ErreurFormat si le lab est incomplet ou incohérent."""
    dossier = Path(dossier)
    try:
        t = tomllib.loads((dossier / "lab.toml").read_text())
        jour = t["jour"]
        if jour not in JOURS:
            raise ErreurFormat(f"jour invalide: {jour!r}")
        for e in t["etapes"]:
            _existant(dossier, e)
        controles = []
        corriges = {}
        for c in t["controles"]:
            chemin = _existant(dossier, c["fichier"])
            if chemin.suffix not in SORTES:
                raise ErreurFormat(f"extension inconnue: {c['fichier']}")
            n = c["numero"]
            controles.append(Controle(n, chemin, SORTES[chemin.suffix]))
            trouves = sorted((dossier / "corriges").glob(f"{n:02d}.*"))
            if not trouves:
                raise ErreurFormat(f"corrigé absent pour le contrôle {n}")
            corriges[n] = trouves[0]
        numeros = {c.numero for c in controles}
        negatifs = []
        for g in t.get("negatifs", []):
            if not g["echecs"] or not set(g["echecs"]) <= numeros:
                raise ErreurFormat(f"échecs invalides pour {g['script']}")
            negatifs.append(Negatif(_existant(dossier, g["script"]), list(g["echecs"])))
        return Lab(t["id"], t["titre"], jour, t["duree_min"], list(t["droits"]),
                   controles, corriges, negatifs)
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as e:
        raise ErreurFormat(f"lab illisible ({dossier.name}): {e!r}") from e


def rendre(texte: str, variables: dict[str, str]) -> str:
    """Remplace `${nom}` ; lève ErreurFormat sur une variable inconnue."""
    def sub(m):
        if m.group(1) not in variables:
            raise ErreurFormat(f"variable inconnue: {m.group(1)}")
        return variables[m.group(1)]
    return re.sub(r"\$\{(\w+)\}", sub, texte)
