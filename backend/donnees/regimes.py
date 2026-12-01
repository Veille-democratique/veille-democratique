"""Régimes d'exception : état d'urgence (loi n° 55-385 du 3 avril 1955) et état d'urgence sanitaire (articles
L. 3131-12 et suivants du code de la santé publique) (phase D, docs/synthese/sources.md, fiche 3 ; réponses du
porteur du 30/11/2026 : épisodes et jours par an, sanitaire à part, depuis 1990, droit commun plus tard).

Fonctions pures, sans base, testées dans tests/test_regimes.py ; la transformation les applique au brut
de la source JORF_REGIMES. Règle écrite le 30/11/2026 avant le calcul des épisodes, sur les phrases lues dans
le stock JORF du 08/11/2026 :
- une phrase compte si elle parle de l'« état d'urgence » (ou de l'« état d'urgence sanitaire ») et dit qu'il
  « est déclaré », qu'il « est prorogé » ou qu'« il est mis fin » à lui ; une prorogation peut aussi s'écrire
  comme la modification de la date de l'article 1er de la loi qui prorogeait (« la date : « … » est remplacée
  par la date : « … » ») ;
- les règles générales ne comptent pas : « lorsque l'état d'urgence est déclaré », « est déclaré par
  décret » ;
- le début est lu dans « à compter du … » (ou « de l'entrée en vigueur de la présente loi », « du lendemain de
  la publication » : lendemain de la publication ; sans date écrite, une déclaration ou une fin vaut à la
  publication), la fin dans « jusqu'au … » ou « pour une durée (période) de N mois (jours) » ;
- le territoire est le complément « sur … » de la phrase, tel quel ; les décrets et lois cités servent à
  rattacher la prorogation ou la fin à sa déclaration.
"""

import calendar
import datetime as dt
import html
import re

BALISE = re.compile(r"<[^>]+>")
APOS = "['’]"
MOIS = {
    m: i
    for i, m in enumerate(
        [
            "janvier", "février", "mars", "avril", "mai", "juin",
            "juillet", "août", "septembre", "octobre", "novembre", "décembre",
        ],
        1,
    )
}  # fmt: skip
_DATE = r"(\d{1,2})(?:er)?\s+(" + "|".join(MOIS) + r")\s+(\d{4})"
ETAT = re.compile(rf"état\s+d{APOS}urgence(\s+sanitaire)?", re.IGNORECASE)
DECLARE = re.compile(
    rf"état\s+d{APOS}urgence(?:\s+sanitaire)?\s+est\s+déclaré(?!\s+par\s+décret)", re.IGNORECASE
)
CONDITION = re.compile(r"\b(?:lorsque|quand|si|où|dès\s+que)\s+(?:l|le)\W", re.IGNORECASE)
PROROGE = re.compile(r"\best\s+prorogé\b", re.IGNORECASE)  # « sont prorogées de plein droit » : autre chose
FIN = re.compile(r"\bil\s+est\s+mis\s+fin\b", re.IGNORECASE)  # « il peut être mis fin » : règle générale
A_COMPTER_DU = re.compile(rf"à\s+compter\s+du\s+{_DATE}", re.IGNORECASE)
A_COMPTER_LOI = re.compile(
    r"à\s+compter\s+(?:de\s+l.entrée\s+en\s+vigueur\s+de\s+la\s+présente\s+loi|du\s+lendemain\s+de\s+la\s+publication)",
    re.IGNORECASE,
)
JUSQU_AU = re.compile(rf"jusqu{APOS}au\s+{_DATE}", re.IGNORECASE)
DUREE = re.compile(r"pour\s+une\s+(?:durée|période)\s+de\s+(\w+)\s+(mois|jours)", re.IGNORECASE)
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "huit": 8, "douze": 12}
TERRITOIRE = re.compile(
    rf"\bsur\s+(?:l{APOS}ensemble\s+du\s+|(?:le|les)\s+seuls?\s+|le\s+|les\s+)?territoires?\b[^;.]*",
    re.IGNORECASE,
)
# prorogation écrite comme une modification de l'article 1er de la loi qui prorogeait : « A l'article 1er
# de la loi n° 2020-1379 … autorisant la prorogation de l'état d'urgence sanitaire …, la date :
# « 16 février 2021 » est remplacée par la date : « 1er juin 2021 » » (loi n° 2021-160)
REMPLACE = re.compile(
    rf"la\s+date\s*:\s*«\s*{_DATE}\s*»\s+est\s+remplacée\s+par\s+la\s+date\s*:\s*«\s*{_DATE}\s*»",
    re.IGNORECASE,
)
ARTICLE_1ER_LOI = re.compile(r"article\s+1er\s+de\s+la\s+loi\s+n[°o]", re.IGNORECASE)
# le territoire s'arrête avant la suite de la phrase (« … par le décret n° … », « , à compter du … »)
FIN_TERRITOIRE = re.compile(
    rf"\s*,?\s+(?:par\s+(?:le|la|l{APOS}|les)\b|à\s+compter\b|est\s+|sont\s+|jusqu|pour\s+une\b|et\s+jusqu)",
    re.IGNORECASE,
)
CITE = re.compile(r"\b(?:décret|loi)\s+n[°o]\s*(\d{2,4}-\d+)", re.IGNORECASE)
# fin de phrase : un point ou un point-virgule suivi d'un espace (« L. 3131-13 » reste entier)
_PHRASE = re.compile(r"(?<=[.;])\s+(?=[-–«A-ZÉÈÀÂ0-9IV]|\w)")


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", xml)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def _iso(texte: str) -> dt.date | None:
    try:
        d = dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None
    return None if d.year == 2999 else d


def date_fr(m: re.Match) -> dt.date:
    return dt.date(int(m.group(3)), MOIS[m.group(2).lower()], int(m.group(1)))


def ajouter(debut: dt.date, n: int, unite: str) -> dt.date:
    """Dernier jour d'une durée de n mois (ou jours) qui commence le jour `debut` inclus."""
    if unite.startswith("jour"):
        return debut + dt.timedelta(days=n - 1)
    mois = debut.month - 1 + n
    annee, mois = debut.year + mois // 12, mois % 12 + 1
    jour = min(debut.day, calendar.monthrange(annee, mois)[1])
    return dt.date(annee, mois, jour) - dt.timedelta(days=1)


def lire_phrase(phrase: str, publication: dt.date | None) -> dict | None:
    """Acte lu dans une phrase : déclaration, prorogation ou fin d'un état d'urgence, avec ses dates, son
    territoire et les textes cités ; None si la phrase n'en est pas un."""
    etat = ETAT.search(phrase)
    if not etat:
        return None
    remplace = REMPLACE.search(phrase)
    if remplace and ARTICLE_1ER_LOI.search(phrase) and re.search(r"prorog", phrase, re.IGNORECASE):
        acte = "prorogation"
    elif FIN.search(phrase):
        acte = "fin"
    elif (d := DECLARE.search(phrase)) and not CONDITION.search(phrase[max(0, d.start() - 25) : d.start()]):
        acte = "declaration"
    elif PROROGE.search(phrase) and not re.search(r"\bmandats?\b", phrase, re.IGNORECASE):
        acte = "prorogation"
    else:
        return None
    debut = None
    if m := A_COMPTER_DU.search(phrase):
        debut = date_fr(m)
    elif A_COMPTER_LOI.search(phrase) and publication:
        debut = publication + dt.timedelta(days=1)
    elif acte != "prorogation" and publication:
        debut = publication  # sans date écrite : déclaration ou fin en vigueur à la publication
    fin = None
    if acte == "prorogation" and remplace:
        fin = dt.date(int(remplace.group(6)), MOIS[remplace.group(5).lower()], int(remplace.group(4)))
    elif m := JUSQU_AU.search(phrase):
        fin = date_fr(m)
    elif (m := DUREE.search(phrase)) and debut and m.group(1).lower() in NOMBRES:
        fin = ajouter(debut, NOMBRES[m.group(1).lower()], m.group(2).lower())
    territoire = TERRITOIRE.search(phrase)
    territoire = FIN_TERRITOIRE.split(territoire.group(0), maxsplit=1)[0].strip(" ,") if territoire else ""
    return {
        "acte": acte,
        "regime": "sanitaire" if etat.group(1) else "urgence",
        "debut": debut,
        "fin": fin,
        "territoire": territoire[:300],
        "cites": list(dict.fromkeys(CITE.findall(phrase))),
        "phrase": phrase[:1000],
    }


def lire_article(xml: str) -> dict:
    """Article d'une loi ou d'un décret du fonds JORF : le texte qui le porte, et les actes lus dans ses
    phrases."""
    entete = re.search(r"<TEXTE ([^>]*)>", xml)
    attributs = dict(re.findall(r'(\w+)="([^"]*)"', entete.group(1))) if entete else {}
    titre = re.search(r"<TITRE_TXT[^>]*>([^<]*)", xml)
    publication = _iso(attributs.get("date_publi", ""))
    texte = _champ(xml, "BLOC_TEXTUEL")
    actes = [a for p in _PHRASE.split(texte) if (a := lire_phrase(p, publication))]
    return {
        "texte_cid": attributs.get("cid", ""),
        "nature": attributs.get("nature", ""),
        "numero": attributs.get("num", ""),
        "date": _iso(attributs.get("date_signature", "")),
        "date_publication": publication,
        "titre": html.unescape(titre.group(1)).strip() if titre else "",
        "article": _champ(xml, "NUM"),
        "actes": actes,
    }
