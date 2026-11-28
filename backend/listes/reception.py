"""Jalon 5 : réception en séance (docs/jalon5/reception-en-seance.md, règle fixée le 26/11/2026).

Copie de la règle d'explorations/cr_reception.py (le poste calcule le taux de base, le VPS lit les extraits) :
toute modification se fait dans les deux fichiers et se date dans reception-en-seance.md. Un test vérifie que
les deux donnent le même résultat.
"""

import re

MOTS = (
    "Applaudissements", "Protestations", "Exclamations", "Huées", "Murmures",
    "Vives", "Mouvements", "Rires", "Sourires", "Brouhaha",
)  # fmt: skip
PAR = re.compile(r"\(([^()]{3,200})\)")
FIN = re.compile(r"[.!?…]")
PROTESTATIONS = ("protestations", "exclamations", "huées", "murmures", "mouvements")


def zone(texte, fin_expr):
    """Texte qui suit l'expression, jusqu'à la fin de la deuxième phrase, 300 caractères au plus."""
    suite = texte[fin_expr : fin_expr + 300]
    n = 0
    for m in FIN.finditer(suite):
        if suite[: m.start()].count("(") > suite[: m.start()].count(")"):
            continue  # fin de phrase à l'intérieur d'une parenthèse
        n += 1
        if n == 2:
            return suite[: m.end()]
    return suite


def didascalie(texte, fin_expr):
    """(début, fin) dans `texte` de la première didascalie de réaction de la zone, parenthèses comprises,
    ou None (affichage des extraits : la note lue est mise en évidence)."""
    for m in PAR.finditer(zone(texte, fin_expr)):
        if m.group(1).startswith(MOTS):
            return fin_expr + m.start(), fin_expr + m.end()
    return None


def reaction(texte, fin_expr):
    """(applaudissements, protestations ou exclamations) d'après la première didascalie de réaction."""
    d = didascalie(texte, fin_expr)
    if d is None:
        return False, False
    t = texte[d[0] + 1 : d[1] - 1].lower()
    return "applaudi" in t, any(k in t for k in PROTESTATIONS)
