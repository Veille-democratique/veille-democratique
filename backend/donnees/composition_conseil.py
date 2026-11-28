"""Composition du Conseil constitutionnel, facteur confondant de H (définitions du jalon 2 v0.6, § 1).

Reprise en code testé de `explorations/conseil_composition.py` (`docs/sources/conseil_composition.md`).
Chaque décision se termine par « Délibéré par le Conseil constitutionnel dans sa séance du …, où siégeaient :
M. X, Président, … » : membres qui ont siégé et président de la séance (président en titre ou membre
« exerçant les fonctions de Président »). Dates officielles : fichier versionné
`donnees/referentiels/membres_conseil.csv` (décision du porteur du 14/11/2026).
"""

import csv
import re
import unicodedata
from pathlib import Path

FICHIER = Path(__file__).resolve().parent / "referentiels" / "membres_conseil.csv"

SIEGE = re.compile(
    r"où siégeaient\s*:?\s*(.{0,900}?)(?:\.\s*(?:Rendu|Publié|Jugé)|\.\s*$|$)",
    re.DOTALL,
)
FONCTIONS = re.compile(r",?\s*exerçant les fonctions de [Pp]résident(?: de séance)?")
# titre parfois absent devant le président (2011-222 QPC, 2018-776 DC)
PRESIDENT = re.compile(r"^\s*(?:(?:MM?\.|Mmes?)\s+)?([^,]+),\s*Président\b")
FAISANT_FONCTION = re.compile(r"(?:MM?\.|Mmes?)\s+([^,]+?)\s*,?\s*exerçant les fonctions de [Pp]résident")
TITRE = re.compile(r"^(?:et\s+)?(?:MM?\.|Mmes?\.?)?\s*")


def cle(nom: str) -> str:
    """Forme comparable d'un nom : sans accents, tirets ni apostrophes, en majuscules."""
    n = unicodedata.normalize("NFD", nom)
    n = "".join(c for c in n if unicodedata.category(c) != "Mn")
    return re.sub(r"[\s\-'’]+", " ", n).strip().upper()


def lire_seance(texte: str):
    """(président de séance ou None, faisant fonction, membres) ; None si le passage manque."""
    texte = re.sub(r"\s+", " ", texte.replace("&nbsp;", " ").replace("\u00a0", " "))
    m = SIEGE.search(texte)
    if not m:
        return None
    s = m.group(1)
    p = PRESIDENT.match(s)
    ff = FAISANT_FONCTION.search(s)
    president = p.group(1) if p else (TITRE.sub("", ff.group(1)) if ff else None)
    s = FONCTIONS.sub("", s)
    s = re.sub(r",\s*[Pp]résident\b", "", s)
    s = re.split(r"\s*Rendu public", s)[0]
    membres = []
    for part in re.split(r",\s*|\s+et\s+|\s+(?=(?:MM?\.|Mmes?)\s)", s):
        n = TITRE.sub("", part.strip()).strip(" .")
        if n and n != "et":
            membres.append(n)
    return (president.strip() if president else None), bool(ff and not p), membres


def membres_officiels(fichier=FICHIER) -> list[dict]:
    with open(fichier, encoding="utf-8") as fh:
        return list(csv.DictReader((x for x in fh if not x.startswith("#")), delimiter=";"))
