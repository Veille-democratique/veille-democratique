"""Ordonnances de l'article 38 de la Constitution, ratifications et habilitations (phase D,
docs/synthese/sources.md, fiche 2 ; réponses du porteur du 29/11/2026 : par an depuis 2000, ratification dans
les 3 ans, habilitations dès la première version, article 74-1 en série à part).

Fonctions pures, sans base, testées dans tests/test_ordonnances.py ; la transformation
(`donnees/transformation/`) les applique au brut de la source JORF_ORDONNANCES. Règles reprises de
`explorations/jorf_ordonnances.py`.
"""

import datetime as dt
import html
import re

BALISE = re.compile(r"<[^>]+>")
CONSTITUTION_1958 = dt.date(1958, 10, 4)
# fondement lu dans le visa « Vu la Constitution, notamment son article 38 » (ou « ses articles 38 et 74-1 »)
_CONSTITUTION = re.compile(r"Vu la Constitution[^;]*", re.IGNORECASE)
_ARTICLE_CONSTITUTION = re.compile(r"\b(\d{1,2}(?:-\d)?)\b")
_NUM_TITRE = re.compile(r"ordonnance\s+n[°o]\s*(\d{2,4}-\d+)", re.IGNORECASE)
RATIFIEE = re.compile(r"\b(?:est|sont)\s+ratifiée?s?\b", re.IGNORECASE)
HABILITATION = re.compile(r"(?:prendre|légiférer)\s*,?\s+par\s+(?:voie\s+d.)?ordonnances?", re.IGNORECASE)
# numéro d'un texte cité (« n° 2005-389 », « nos 2005-389 ») et nature du texte qui le précède
# (« nos 2000-372 et 2000-373 » : la suite de numéros sans « n° » est lue aussi)
_NUMERO = re.compile(r"\bn(?:°|os|o)\s*s?\s*(\d{2,4}-\d+(?:\s*(?:,|et)\s*\d{2,4}-\d+)*)", re.IGNORECASE)
_NATURE_CITEE = re.compile(r"(ordonnance|loi|décret|décision|arrêté|règlement|directive)s?\b", re.IGNORECASE)
# fin de phrase : un point suivi d'une majuscule (« L. 142-1 » et « I.-L'ordonnance » restent entiers, une
# liste « Sont ratifiées : 1° … ; 2° … . » est une seule phrase)
_PHRASE = re.compile(r"(?<=\.)\s+(?=[A-ZÉÈÀÂ«])")


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", xml)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def _date(texte: str) -> dt.date | None:
    try:
        d = dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None
    return None if d.year == 2999 else d  # 2999-01-01 : date non renseignée dans les fonds de la DILA


def fondement(visas: str) -> str:
    """« 38 » si le visa de la Constitution cite l'article 38 (même avec l'article 74-1 : l'ordonnance est
    prise sur une loi d'habilitation, ex. n° 2020-1733), « 74-1 » s'il ne cite que l'article 74-1 (outre-mer,
    série à part), « » sinon (ordonnances de 1958 prises sur l'article 92, de l'article 47…, jamais
    comptées)."""
    m = _CONSTITUTION.search(visas)
    articles = set(_ARTICLE_CONSTITUTION.findall(m.group(0))) if m else set()
    if "38" in articles:
        return "38"
    return "74-1" if "74-1" in articles else ""


def lire_ordonnance(xml: str) -> dict:
    """Version d'une ordonnance du fonds JORF : identifiant, numéro, NOR, dates, titre, fondement."""
    titre = _champ(xml, "TITREFULL")
    numero = _champ(xml, "NUM")
    if not re.fullmatch(r"\d{2,4}-\d+", numero):
        m = _NUM_TITRE.search(titre)
        numero = m.group(1) if m else ""
    return {
        "cid": _champ(xml, "CID") or _champ(xml, "ID"),
        "numero": numero,
        "nor": _champ(xml, "NOR"),
        "date_texte": _date(_champ(xml, "DATE_TEXTE")),
        "date_publication": _date(_champ(xml, "DATE_PUBLI")),
        "titre": titre,
        "fondement": fondement(_champ(xml, "VISAS")),
    }


def ordonnances_citees(texte: str) -> list[str]:
    """Numéros des ordonnances citées dans un texte, dans l'ordre, sans doublon. La nature d'un numéro est le
    dernier mot « ordonnance », « loi », « décret »… qui le précède ; « n° X et n° Y » garde la même
    nature."""
    trouves, nature, debut = [], "", 0
    for m in _NUMERO.finditer(texte):
        avant = list(_NATURE_CITEE.finditer(texte, debut, m.start()))
        if avant:
            nature = avant[-1].group(1).lower()
        debut = m.end()
        if nature == "ordonnance":
            trouves += [n for n in re.findall(r"\d{2,4}-\d+", m.group(1)) if n not in trouves]
    return trouves


def ratifiees(texte: str) -> list[str]:
    """Ordonnances ratifiées par un article de loi : numéros cités dans une phrase qui dit « est ratifiée » ou
    « sont ratifiées » (une liste « Sont ratifiées : 1° … ; 2° … » compte en entier)."""
    trouves: list[str] = []
    for phrase in _PHRASE.split(texte):
        if RATIFIEE.search(phrase):
            trouves += [n for n in ordonnances_citees(phrase) if n not in trouves]
    return trouves


def lire_article(xml: str) -> dict:
    """Article d'une loi : texte, numéro d'article, et la loi qui le porte (identifiant, numéro, date,
    titre)."""
    loi = re.search(r"<TEXTE ([^>]*)>", xml)
    attributs = dict(re.findall(r'(\w+)="([^"]*)"', loi.group(1))) if loi else {}
    titre = re.search(r"<TITRE_TXT[^>]*>([^<]*)", xml)
    texte = _champ(xml, "BLOC_TEXTUEL")
    return {
        "loi_cid": attributs.get("cid", ""),
        "loi_numero": attributs.get("num", ""),
        "loi_date": _date(attributs.get("date_signature", "")),
        "loi_titre": html.unescape(titre.group(1)).strip() if titre else "",
        "article": _champ(xml, "NUM"),
        "texte": texte,
        "ratifiees": ratifiees(texte),
        "habilite": bool(HABILITATION.search(texte)),
    }
