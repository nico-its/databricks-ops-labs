"""Chargement de la configuration des labs (fichier TOML local, hors dépôt)."""
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

CODE_FORMAT = 7


class ErreurFormat(Exception):
    """Configuration illisible ou incomplète (code de sortie 7)."""
    code = CODE_FORMAT


@dataclass(frozen=True)
class Config:
    """Réglages d'un poste formateur.

    `email_wu` vaut le `current_user()` du profil WU : pour un service principal, c'est son
    application id (un UUID), pas une adresse e-mail.
    """
    profil_formateur: str
    profil_wu: str
    email_wu: str
    warehouse_id: str
    apprenants: list[str]
    depot_public: str


def charger_config(chemin: Path) -> Config:
    """Lit `chemin` ; lève ErreurFormat si le TOML est invalide ou si une clé manque."""
    try:
        brut = tomllib.loads(Path(chemin).read_text())
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ErreurFormat(f"config illisible : {e}") from e
    if not isinstance(brut, dict):
        raise ErreurFormat("config: table TOML attendue")
    manque = [f.name for f in fields(Config) if f.name not in brut]
    if manque:
        raise ErreurFormat(f"clés manquantes: {', '.join(manque)}")
    a = brut["apprenants"]
    if not isinstance(a, list) or not all(isinstance(x, str) for x in a):
        raise ErreurFormat("config: 'apprenants' doit être une liste de chaînes")
    for f in fields(Config):
        v = brut[f.name]
        if f.name != "apprenants" and not (isinstance(v, str) and v.strip()):
            raise ErreurFormat(f"config: '{f.name}' doit être une chaîne non vide")
    return Config(**{f.name: brut[f.name] for f in fields(Config)})
