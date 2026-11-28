"""Liste I9, cadres de la guerre et de l'exception : règle du domaine (jalon3-definitions.md § 5.3,
26/11/2026).

Sans modèle, reproductible au caractère près : pour les cadres à case libre, le domaine est le dernier mot
de la forme comptée, en minuscules, sans l'article élidé ; un adjectif est ramené au masculin singulier par sa
terminaison, un nom est gardé tel qu'il est écrit. Les trois autres cadres n'ont pas de domaine.
Module sans Django : il sert aussi à la mesure de la règle (explorations)."""

import re

LISTE = "I9 cadres de la guerre et de l'exception"
AVEC_DOMAINE = ("état d'urgence + domaine", "réarmement + domaine", "guerre contre une cible")

# terminaison du féminin ou du pluriel -> masculin singulier (la plus longue d'abord)
TERMINAISONS = (
    ("iennes", "ien"), ("ienne", "ien"), ("iens", "ien"),
    ("ières", "ier"), ("ière", "ier"), ("iers", "ier"),
    ("elles", "el"), ("elle", "el"), ("els", "el"),
    ("ales", "al"), ("ale", "al"), ("aux", "al"),
    ("ives", "if"), ("ive", "if"), ("ifs", "if"),
    ("iques", "ique"), ("aires", "aire"),
)  # fmt: skip
# un adjectif de domaine (même liste de terminaisons que les motifs du registre)
ADJECTIF = re.compile(r"(?:iques?|aires?|ales?|al|aux|elles?|els?|iennes?|iens?|ières?|iers?|ives?|ifs?)$")


def domaine(expression: str, forme: str) -> str | None:
    """Domaine d'une occurrence de la liste I9, ou None pour un cadre sans domaine."""
    if expression not in AVEC_DOMAINE:
        return None
    mots = forme.split()
    dernier = re.sub(r"^l['’]", "", mots[-1].lower()) if mots else ""
    # adjectif seulement quand il suit directement le cadre (« état d'urgence sociale », « réarmement
    # civique ») : après « de », « contre » ou un article, c'est un nom, gardé tel quel
    # (« la guerre aux pauvres »)
    # « d'urgence » -> « urgence »
    precedent = re.sub(r"^.*['’]", "", mots[-2].lower()) if len(mots) >= 2 else ""
    adjectif = expression != "guerre contre une cible" and precedent in (
        "urgence", "urgences", "réarmement", "réarmements", "rearmement", "rearmements",
    )  # fmt: skip
    if adjectif and ADJECTIF.search(dernier):
        for fin, masc in TERMINAISONS:
            if dernier.endswith(fin):
                return dernier[: -len(fin)] + masc
    return dernier
