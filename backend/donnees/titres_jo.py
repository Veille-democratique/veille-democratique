"""Textes du Journal officiel dont le titre porte un mot du registre public des listes (étude du
06/12/2026, docs/jalon3/titres-journal-officiel.md ; décision du porteur : liste sans courbe, publiée
seulement après relecture).

Fonctions pures, sans base, testées dans tests/test_titres_jo.py ; le filtre de collecte
(collecte/extraction.py, source JORF_TITRES) et la transformation les appliquent.
- Mots cherchés : les motifs du registre (docs/jalon3/registre.json), avec les règles des débats (motif
  précédé de \\b, casse ignorée ; fiches « hors liste » et retirées avant tout classement exclues).
- Textes gardés à la collecte : tout texte publié depuis le 1er janvier 1990 dont le titre porte un mot.
- Publication : seuls les titres relus et classés « emploi » dans docs/jalon3/titres-jo-relecture.csv,
  pour une expression encore active au registre. Un titre pas encore relu reste caché (« à relire »).
"""

import csv
import datetime as dt
import html
import json
import re
from pathlib import Path

DEBUT = "1990-01-01"
RECTIFICATIF = re.compile(r"\brectificatif\b", re.IGNORECASE)
CLASSES = ("emploi", "hors sujet", "indécis")


def motifs(registre: Path) -> list[tuple[str, str, re.Pattern]]:
    """(liste, expression, motif compilé) de chaque fiche extraite du registre, comme pour les débats."""
    sortie = []
    for f in json.loads(Path(registre).read_text(encoding="utf-8"))["fiches"]:
        if f["liste"].startswith("hors liste") or not f.get("retrait", {}).get("extraction", True):
            continue
        sortie.append((f["liste"], f["expression"], re.compile(r"\b" + f["motif"], re.IGNORECASE)))
    return sortie


def actives(registre: Path) -> set[str]:
    """Expressions actives du registre : seules elles font entrer un titre dans la liste publiée."""
    fiches = json.loads(Path(registre).read_text(encoding="utf-8"))["fiches"]
    return {
        f["expression"] for f in fiches if f.get("statut") == "active" and not f["liste"].startswith("hors")
    }


def mots(titre: str, liste_motifs) -> list[dict]:
    """Mots du registre présents dans un titre, dans l'ordre du registre."""
    return [{"liste": li, "expression": ex} for li, ex, rx in liste_motifs if rx.search(titre)]


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}[^>]*>([^<]*)</{nom}>", xml)
    return " ".join(html.unescape(m.group(1)).split()) if m else ""


def _date(texte: str) -> dt.date | None:
    try:
        d = dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None
    return None if d.year == 2999 else d  # 2999-01-01 : date non renseignée dans les fonds de la DILA


def garder_version(xml: str, liste_motifs) -> bool:
    """Filtre de collecte : version d'un texte (JORFTEXT) publiée depuis 1990 dont le titre porte un mot."""
    if not _champ(xml, "ID").startswith("JORFTEXT"):
        return False
    publi = _champ(xml, "DATE_PUBLI")
    if not publi or publi < DEBUT or publi.startswith("2999"):
        return False
    return bool(mots(_champ(xml, "TITREFULL"), liste_motifs))


def lire_version(xml: str) -> dict:
    """Ce que la liste affiche d'un texte."""
    return {
        "nature": _champ(xml, "NATURE"),
        "numero": _champ(xml, "NUM"),
        "date": _date(_champ(xml, "DATE_TEXTE")),
        "date_publication": _date(_champ(xml, "DATE_PUBLI")),
        "titre": _champ(xml, "TITREFULL"),
    }


def lire_relecture(chemin: Path) -> dict[str, tuple[str, str]]:
    """Classement relu de chaque titre : {identifiant : (classe, raison)}. Une classe inconnue est une
    erreur : le fichier est écrit à la main ou par la revue de nuit, et doit rester propre."""
    sortie = {}
    with open(chemin, newline="", encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            if ligne["classe"] not in CLASSES:
                raise ValueError(f"classe inconnue pour {ligne['id']} : {ligne['classe']!r}")
            sortie[ligne["id"]] = (ligne["classe"], ligne["raison"])
    return sortie


def classe(identifiant: str, titre: str, relecture: dict) -> tuple[str, str]:
    """Classe publiée d'un titre : celle de la relecture ; un rectificatif est hors sujet d'office (comme au
    registre des actes) ; un titre pas encore relu est « à relire »."""
    if identifiant in relecture:
        return relecture[identifiant]
    if RECTIFICATIF.search(titre):
        return ("hors sujet", "rectificatif")
    return ("à relire", "")
