"""Nom de schéma d'un apprenant, calculé pareil en Python et en SQL."""
import re

# Même calcul côté workspace (comparé à `slug` en réel, tâche 4).
SLUG_SQL = "regexp_replace(lower(split(current_user(), '@')[0]), '[^a-z0-9]', '_')"


def slug(email: str) -> str:
    """Partie locale en minuscules, tout caractère hors [a-z0-9] devient `_`.

    Marche aussi sur un UUID (identifiant d'un service principal, sans `@`).
    """
    return re.sub(r"[^a-z0-9]", "_", email.split("@")[0].lower())
