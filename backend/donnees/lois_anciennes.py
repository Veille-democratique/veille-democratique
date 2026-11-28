"""Lois d'avant 1959 citées en QPC par leur seule date (C3b, décision du porteur du 14/11/2026).

Fichier versionné `referentiels/lois_anciennes.csv` : date, identifiant Légifrance quand il existe, titre.
"""

import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

FICHIER = Path(__file__).resolve().parent / "referentiels" / "lois_anciennes.csv"


def par_date(fichier=FICHIER) -> dict[str, list[dict]]:
    res = defaultdict(list)
    with open(fichier, encoding="utf-8") as fh:
        for ligne in csv.DictReader((x for x in fh if not x.startswith("#")), delimiter=";"):
            res[ligne["date"]].append(ligne)
    return dict(res)


def cle(t: str) -> str:
    """Texte comparable : sans accents ni ponctuation, en minuscules."""
    t = unicodedata.normalize("NFD", t.replace("’", "'").replace("œ", "oe"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)).lower())


def objet(titre: str) -> str:
    """« Loi du 29 juillet 1881 sur la liberté de la presse » → « sur la liberté de la presse »."""
    return re.sub(r"^.*?\b\d{4}\s*", "", titre)
