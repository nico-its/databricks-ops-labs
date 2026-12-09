"""Génère le texte d'un notebook SQL source (Databricks) depuis les étapes et le contrôle d'un lab."""
import textwrap
from pathlib import Path

from config import ErreurFormat
from lab import Lab

ENTETE = "-- Databricks notebook source"
SEPARATEUR = "\n\n-- COMMAND ----------\n\n"


def _magic(langage: str, lignes: list[str]) -> str:
    """Cellule `-- MAGIC` (ligne vide -> `-- MAGIC`)."""
    return "\n".join([f"-- MAGIC %{langage}"] + [f"-- MAGIC {l}" if l else "-- MAGIC" for l in lignes])


def _cellules(texte: str) -> list[str]:
    """Découpe une étape : bloc ```sql -> cellule SQL, le reste -> cellules %md."""
    cellules, md, sql = [], [], None

    def vider_md():
        while md and not md[-1].strip():
            md.pop()
        while md and not md[0].strip():
            md.pop(0)
        if md:
            cellules.append(_magic("md", md))
        md.clear()

    for ligne in texte.splitlines():
        if sql is None:
            if ligne.strip() == "```sql":
                vider_md()
                sql = []
            else:
                md.append(ligne)
        elif ligne.strip() == "```":
            if any(l.strip() for l in sql):  # bloc vide : pas de cellule
                cellules.append(textwrap.dedent("\n".join(sql)).strip("\n"))
            sql = None
        else:
            sql.append(ligne)
    if sql is not None:
        raise ErreurFormat("bloc ```sql non fermé")
    vider_md()
    return cellules


def _controle(lab: Lab, dossier: Path) -> list[str]:
    cellules = []
    for c in lab.controles:
        texte = c.chemin.read_text(encoding="utf-8")
        if c.sorte == "sh":
            cellules.append(_magic("md", [f"Dans votre terminal, depuis votre clone du dépôt : "
                                           f"`bash labs/{dossier.name}/controles/{c.chemin.name}`"]))
            continue
        cellules.append(_magic("md", ["Contrôle : exécutez la cellule suivante. Résultat attendu : `OK`."]))
        if c.sorte == "sql":
            cellules.append(texte)
        else:
            lignes = texte.splitlines()
            if lignes and lignes[0] == "# Databricks notebook source":
                lignes = lignes[1:]
            cellules.append(_magic("python", lignes))
    return cellules


def generer(lab: Lab, dossier: Path, slug: str) -> str:
    """Texte du notebook du lab ; `<slug>` substitué sauf dans le contrôle (recopié tel quel)."""
    cellules = []
    try:
        for etape in lab.etapes:
            texte = etape.read_text(encoding="utf-8")
            if "<votre_schéma>" in texte:
                raise ErreurFormat(f"ancien jeton <votre_schéma> dans {etape.name}")
            cellules += [c.replace("<slug>", slug) for c in _cellules(texte)]
        controle = _controle(lab, dossier)
    except (OSError, ErreurFormat) as e:
        raise ErreurFormat(f"étape illisible ({lab.id}) : {e}") from e
    return SEPARATEUR.join([ENTETE] + cellules + controle)
