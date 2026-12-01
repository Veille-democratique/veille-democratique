"""Dispositions censurées puis adoptées de nouveau (phase D, docs/synthese/sources.md, fiche 4 ; réponses du
porteur du 30/11/2026 : liste dans la page C1, cavaliers plus tard).

Fonctions pures, testées dans tests/test_reprises.py. Règle écrite le 30/11/2026, contrôlée sur les 28
décisions DC du fonds CONSTIT qui emploient « autorité qui s'attache » ou « autorité de chose jugée »
(6 reprises lues à la main : 2 jugées, 4 invoquées et écartées) :
- une phrase compte si elle invoque l'autorité d'une décision **antérieure et datée** du Conseil
  constitutionnel (« l'autorité qui s'attache … à la décision du Conseil constitutionnel du 29 décembre
  2012 »), ou dit qu'une disposition veut « contourner » ses précédentes décisions ;
- la reprise est **jugée** quand le Conseil écrit lui-même que la disposition « méconnaît » (ou que le
  législateur « a méconnu ») cette autorité, hors d'une phrase qui rapporte un grief (« selon les
  requérants », « soutiennent », « font grief ») ; sinon elle est **invoquée** (grief des requérants,
  écarté par la décision).
"""

import html
import re

BALISE = re.compile(r"<[^>]+>")
_MOIS = r"(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)"
_DATE = rf"\d{{1,2}}(?:er)?\s+{_MOIS}\s+\d{{4}}"
# « autorité qui s'attache (, en vertu de l'article 62 de la Constitution,) à la décision du Conseil
# constitutionnel du 29 décembre 2012 », « autorité de chose jugée attachée à la décision du Conseil
# constitutionnel du 22 octobre 1982 », « aux décisions … du 29 décembre 2012 et du 29 décembre 2013 »
AUTORITE = re.compile(
    rf"autorité\s+(?:qui\s+s.attache|de\s+(?:la\s+)?chose\s+jugée\s+attachée)[^.;]{{0,90}}?"
    rf"décisions?\s+du\s+Conseil\s+constitutionnel[^.;]{{0,40}}?\bdu\s+({_DATE})",
    re.IGNORECASE,
)
CONTOURNER = re.compile(r"contourner\s+les\s+précédentes\s+décisions\s+du\s+Conseil\s+constitutionnel", re.I)
MECONNAIT = re.compile(r"\b(?:méconnaît|a\s+méconnu)\s+l.autorité\s+qui\s+s.attache", re.IGNORECASE)
GRIEF = re.compile(
    r"\bselon\b|soutiennent|font\s+grief|font\s+valoir|requérants|auteurs\s+de\s+la\s+saisine", re.IGNORECASE
)
_PHRASE = re.compile(r"(?<=[.;])\s+")
DATE_CITEE = re.compile(_DATE, re.IGNORECASE)


def texte(xml: str) -> str:
    """Texte d'une décision du fonds CONSTIT, sans balises."""
    corps = re.search(r"<CONTENU>([\s\S]*)</CONTENU>", xml)
    return " ".join(html.unescape(BALISE.sub(" ", corps.group(1) if corps else xml)).split())


def lire(texte_decision: str) -> dict | None:
    """Reprise d'une disposition déjà censurée, lue dans le texte d'une décision : statut (« jugee » ou
    « invoquee »), phrase retenue (celle qui juge, sinon la première qui invoque) et dates des décisions
    citées ; None si la décision n'en parle pas."""
    retenues, jugee = [], None
    for phrase in _PHRASE.split(texte_decision):
        m = AUTORITE.search(phrase)
        if not (m or CONTOURNER.search(phrase)):
            continue
        retenues.append(phrase)
        if jugee is None and MECONNAIT.search(phrase) and not GRIEF.search(phrase):
            jugee = phrase
    if not retenues:
        return None
    phrase = jugee or retenues[0]
    citees = list(dict.fromkeys(d for p in retenues for d in DATE_CITEE.findall(p) if AUTORITE.search(p)))
    return {"statut": "jugee" if jugee else "invoquee", "phrase": couper(phrase), "decisions_citees": citees}


def couper(phrase: str, longueur: int = 900) -> str:
    """Phrase entière si elle est courte, sinon coupée au dernier mot entier, avec « […] »."""
    if len(phrase) <= longueur:
        return phrase
    return phrase[:longueur].rsplit(" ", 1)[0] + " […]"


def decision(xml: str) -> dict:
    """Numéro, date et titre d'une décision du fonds CONSTIT."""

    def champ(nom):
        m = re.search(rf"<{nom}>([^<]*)</{nom}>", xml)
        return " ".join(html.unescape(m.group(1)).split()) if m else ""

    return {"numero": champ("NUMERO"), "date": champ("DATE_DEC"), "titre": champ("TITRE")}
