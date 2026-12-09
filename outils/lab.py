"""Chargement et validation d'un lab (`lab.toml` et ses fichiers)."""
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from config import ErreurFormat

JOURS = ("J1", "J2", "J3", "plus-loin")
VARIABLES_LANE = re.compile(r"\$\{(?:schema|slug|depot_public)\}")  # `${VAR:-x}` du shell reste permis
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
    motif: str | None = None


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
    attente_ok_s: int = 0
    etapes: tuple[Path, ...] = ()


def _existant(dossier: Path, rel: str) -> Path:
    p = dossier / rel
    if not p.resolve().is_relative_to(dossier.resolve()):
        raise ErreurFormat(f"chemin hors du lab: {rel}")
    if not p.is_file():
        raise ErreurFormat(f"fichier absent: {rel}")
    return p


def _entier(valeur, nom: str) -> int:
    if not isinstance(valeur, int) or isinstance(valeur, bool):
        raise ErreurFormat(f"{nom}: entier attendu")
    return valeur


def charger_lab(dossier: Path) -> Lab:
    """Lit `dossier/lab.toml` ; lève ErreurFormat si le lab est incomplet ou incohérent."""
    dossier = Path(dossier)
    try:
        t = tomllib.loads((dossier / "lab.toml").read_text(encoding="utf-8"))
        if not re.fullmatch(r"[A-Z0-9]+", str(t["id"])):
            raise ErreurFormat(f"id invalide: {t['id']!r}")
        jour = t["jour"]
        if jour not in JOURS:
            raise ErreurFormat(f"jour invalide: {jour!r}")
        duree = _entier(t["duree_min"], "duree_min")
        droits = t["droits"]
        if not isinstance(droits, list) or not all(isinstance(d, str) for d in droits):
            raise ErreurFormat("droits: liste de chaînes attendue")
        attente = _entier(t.get("attente_ok_s", 0), "attente_ok_s")
        if attente < 0:
            raise ErreurFormat("attente_ok_s: entier positif attendu")
        etapes = tuple(_existant(dossier, e) for e in t["etapes"])
        controles = []
        corriges = {}
        for c in t["controles"]:
            n = _entier(c["numero"], "numero")
            if n in corriges:
                raise ErreurFormat(f"contrôle {n} en double")
            chemin = _existant(dossier, c["fichier"])
            if chemin.suffix not in SORTES:
                raise ErreurFormat(f"extension inconnue: {c['fichier']}")
            if VARIABLES_LANE.search(chemin.read_text(encoding="utf-8")):
                raise ErreurFormat(f"contrôle avec variable: {c['fichier']}")
            controles.append(Controle(n, chemin, SORTES[chemin.suffix]))
            candidats = [dossier / "corriges" / f"{n:02d}{ext}" for ext in SORTES]
            trouves = [p for p in candidats if p.is_file()]
            if not trouves:
                raise ErreurFormat(f"corrigé absent pour le contrôle {n}")
            if len(trouves) > 1:
                raise ErreurFormat(f"corrigé ambigu pour le contrôle {n}")
            corriges[n] = trouves[0]
        numeros = {c.numero for c in controles}
        negatifs = []
        for g in t.get("negatifs", []):
            echecs = g["echecs"]
            if not isinstance(echecs, list) or not all(
                    isinstance(x, int) and not isinstance(x, bool) for x in echecs):
                raise ErreurFormat(f"{g['script']}: echecs doit être une liste d'entiers")
            if not echecs:
                raise ErreurFormat(f"{g['script']}: echecs vide")
            inconnus = sorted(set(echecs) - numeros)
            if inconnus:
                raise ErreurFormat(f"{g['script']}: contrôles inconnus {inconnus}")
            motif = g.get("motif")
            if motif is not None and (not isinstance(motif, str) or not motif):
                raise ErreurFormat(f"{g['script']}: motif doit être une chaîne non vide")
            negatifs.append(Negatif(_existant(dossier, g["script"]), list(echecs), motif))
        return Lab(t["id"], t["titre"], jour, duree, list(droits),
                   controles, corriges, negatifs, attente, etapes)
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as e:
        raise ErreurFormat(f"lab illisible ({dossier.name}): {e!r}") from e


def rendre(texte: str, variables: dict[str, str]) -> str:
    """Remplace `${nom}` ; lève ErreurFormat sur une variable inconnue."""
    def sub(m):
        if m.group(1) not in variables:
            raise ErreurFormat(f"variable inconnue: {m.group(1)}")
        return variables[m.group(1)]
    motif = r"\$\{(\w+)\}"
    rendu = re.sub(motif, sub, texte)
    if "${" in re.sub(motif, "", texte):  # pas d'échappement : un `${` littéral est impossible
        raise ErreurFormat("'${' non fermé ou invalide")
    return rendu
