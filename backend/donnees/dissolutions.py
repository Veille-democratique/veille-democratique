"""Dissolutions administratives et recours (phase D, docs/synthese/sources.md, fiche 1 ; réponses du
porteur du
29/11/2026 : unité = le groupement, depuis 1990, recours dès la première version, supporters à part).

Fonctions pures, sans base, testées dans tests/test_dissolutions.py ; la transformation
(`donnees/transformation/`) les applique au brut des sources JORF et CE_DECISIONS. Règles écrites dans la
fiche, reprises des scripts
d'exploration `explorations/jorf_dissolutions.py` et `explorations/ce_dissolutions.py`.
"""

import datetime as dt
import html
import re

BALISE = re.compile(r"<[^>]+>")
DEBUT = dt.date(1990, 1, 1)  # réponse 2 du porteur : visas lisibles depuis 1990

CSI = re.compile(r"L\.?\s*212-1\b")
LOI_1936 = re.compile(r"10\s+janvier\s+1936", re.IGNORECASE)
SPORT = re.compile(r"L\.?\s*332-18\b")
MOIS = {
    m: i + 1
    for i, m in enumerate(
        [
            "janvier",
            "février",
            "mars",
            "avril",
            "mai",
            "juin",
            "juillet",
            "août",
            "septembre",
            "octobre",
            "novembre",
            "décembre",
        ]
    )
}


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", xml)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def _date(texte: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None


# ---------- Journal officiel ----------


def fondement(visas: str) -> str:
    """« csi » (article L. 212-1 du code de la sécurité intérieure), « loi_1936 » (avant le code de 2012),
    « sport » (article L. 332-18 du code du sport, série à part) ou « » (autre dissolution, jamais
    comptée)."""
    if CSI.search(visas):
        return "csi"
    if LOI_1936.search(visas):
        return "loi_1936"
    if SPORT.search(visas):
        return "sport"
    return ""


_ALINEA = re.compile(r"\b([1-7])°")
_VISA_CSI = re.compile(
    r"Vu le code de la sécurité intérieure[^;]*?((?:\b[1-7]°[^;]*?)+)de l.article L\.\s?212-1"
)
_CITATION = re.compile(r"Considérant qu.aux termes de l.article L\.\s?212-1[^«]*«\s*Sont dissous(.*?)»")
_MENTION = re.compile(
    r"(?:au sens|sur le fondement|en application) (?:du|des) "
    r"((?:[1-7]°(?:,| et| ou)? ?)+)de l.article L\.\s?212-1"
)


def alineas(visas: str) -> list[str]:
    """Alinéas de l'article L. 212-1 que le décret invoque explicitement (motifs de la dissolution) : union
    des visas (« notamment les 6° et 7° de l'article L. 212-1 »), de la citation de l'article dans un
    considérant (« Sont dissous […] : 1° … ; 6° […] », où seuls les alinéas retenus sont cités) et des phrases
    « au sens du », « sur le fondement des », « en application du ». Règle du 29/11/2026, contrôlée sur la
    liste du ministère de l'Intérieur (avis AN n° 471) : 23 décrets sur 23."""
    trouves: set[str] = set()
    if m := _VISA_CSI.search(visas):
        trouves |= set(_ALINEA.findall(m.group(1)))
    if m := _CITATION.search(visas):
        trouves |= set(_ALINEA.findall(m.group(1)))
    for m in _MENTION.finditer(visas):
        trouves |= set(_ALINEA.findall(m.group(1)))
    return sorted(trouves)


def lire_decret(xml: str) -> dict:
    """Version d'un texte du fonds JORF : identifiant, NOR, dates, titre, fondement lu dans les visas."""
    return {
        "cid": _champ(xml, "CID") or _champ(xml, "ID"),
        "nor": _champ(xml, "NOR"),
        "date_texte": _date(_champ(xml, "DATE_TEXTE")),
        "date_publication": _date(_champ(xml, "DATE_PUBLI")),
        "titre": _champ(xml, "TITREFULL"),
        "fondement": fondement(_champ(xml, "VISAS")),
        # considérants dans les visas, ou depuis novembre 2026 dans un article sans numéro : la transformation
        # lit les motifs dans les deux (alineas(visas + articles))
        "visas": _champ(xml, "VISAS"),
    }


def lire_article(xml: str) -> dict:
    """Article d'un décret : identifiant du texte, numéro, texte brut."""
    cid = re.search(r'<TEXTE cid="([^"]+)"', xml)
    return {
        "cid": cid.group(1) if cid else "",
        "num": _champ(xml, "NUM"),
        "texte": _champ(xml, "BLOC_TEXTUEL"),
    }


_DISSOUS = re.compile(r"\b(?:est|sont)\s+dissou(?:s|t|te|tes)\b")
_NATURE = re.compile(r"(groupements?\s+de\s+fait|associations?)", re.IGNORECASE)
_NOM = re.compile(r"«\s*([^»]+?)\s*»")
_DENOMME = re.compile(
    r"(groupement de fait|association)\s+dénommée?\s+(?:les\s+|le\s+|la\s+|l')?(.+?)\s+(?:est|sont)\s+dissou",
    re.IGNORECASE,
)


_SANS_GUILLEMETS = re.compile(
    r"^(?:L'|Le\s+|La\s+)?(groupement de fait|association)\s+([^«»]+?)\s+est\s+dissou", re.IGNORECASE
)


def _nature(mot: str) -> str:
    return "groupement de fait" if mot.lower().startswith("groupement") else "association"


def groupements(texte_article: str) -> list[dict]:
    """Groupements dissous par l'article qui dit « … est (sont) dissous » : nom entre guillemets et nature
    (association ou groupement de fait), lue dans le mot qui précède le nom, ou dans le nom lui-même
    (« L'« Association … » est dissoute »). Liste vide si l'article ne dissout rien."""
    phrase = next((p for p in re.split(r"(?<=\.)\s+", texte_article) if _DISSOUS.search(p)), "")
    if not phrase:
        return []
    res = []
    for m in _NOM.finditer(phrase):
        avant = list(_NATURE.finditer(phrase[: m.start()]))
        nom = m.group(1)
        if avant:
            nature = _nature(avant[-1].group(1))
        elif nom.lower().startswith("association"):
            nature = "association"
        else:
            nature = ""
        res.append({"nom": nom, "nature": nature})
    if not res and (
        d := _DENOMME.search(phrase)
    ):  # « Le groupement de fait dénommé les Zouaves Paris est dissous »
        res.append({"nom": d.group(2).strip(), "nature": _nature(d.group(1))})
    if not res and (
        d := _SANS_GUILLEMETS.search(phrase)
    ):  # « L'association Siratouna est dissoute » (25/11/2026)
        res.append({"nom": d.group(2).strip(), "nature": _nature(d.group(1))})
    return res


# ---------- Conseil d'État ----------

_DECRET_ATTAQUE = re.compile(
    r"(?:annuler|annulation|suspendre|suspension)[^.;]{0,300}?"
    r"décret(?: n° [\d-]+)? du (\d{1,2})(?:er)? (\w+) (\d{4})"
    r" (?:portant|prononçant|ayant prononcé) (?:la |sa |leur )?dissolution",
    re.IGNORECASE,
)


def lire_decision(xml: str) -> dict | None:
    """Décision du Conseil d'État qui demande d'annuler ou de suspendre un décret de dissolution pris sur
    l'article L. 212-1 (règle de la fiche 1, § 6) ; None sinon. La solution est lue dans les métadonnées,
    jamais déduite du texte."""
    texte = _champ(xml, "Texte_Integral")
    if not CSI.search(texte):
        return None
    dates = sorted(
        {
            dt.date(int(a), MOIS[m.lower()], int(j))
            for j, m, a in _DECRET_ATTAQUE.findall(texte)
            if m.lower() in MOIS
        }
    )
    if not dates:
        return None
    formation = _champ(xml, "Formation_Jugement")
    return {
        "numero": _champ(xml, "Numero_Dossier"),
        "date_lecture": _date(_champ(xml, "Date_Lecture")),
        "formation": formation,
        "refere": "référés" in formation.lower(),
        "type_recours": _champ(xml, "Type_Recours"),
        "solution": _champ(xml, "Solution"),
        "ecli": _champ(xml, "Numero_ECLI"),
        "dates_decrets": dates,
        # conclusions des requérants : de 300 caractères avant chaque mention du décret attaqué à sa fin
        # (le nom du
        # groupement y figure, parfois pseudonymisé par la juridiction : « La Jeune B F »)
        "conclusions": " ".join(
            texte[max(0, m.start() - 300) : m.end() + 100] for m in _DECRET_ATTAQUE.finditer(texte)
        ),
    }


MOTS_VIDES = {
    "association",
    "associations",
    "groupement",
    "groupements",
    "collectif",
    "comité",
    "centre",
    "france",
}


def _mots(nom: str) -> set[str]:
    """Mots distinctifs d'un nom (4 lettres au moins, hors mots génériques)."""
    return {w for w in re.findall(r"\w+", nom.lower()) if len(w) >= 4 and w not in MOTS_VIDES}


def rattacher(decision: dict, decrets: list[dict]) -> tuple[list[str], str]:
    """Décrets (cid) jugés par une décision : ceux de la date citée ; s'il y en a plusieurs le même jour,
    celui
    dont le nom d'un groupement partage le plus de mots distinctifs avec les conclusions des requérants
    (les noms y sont parfois pseudonymisés : on compte les mots, pas le nom entier). Renvoie (cids, mode) :
    « date », « nom », « ambigu » (égalité, signalée, jamais tranchée au hasard) ou « aucun »."""
    candidats = [d for d in decrets if d["date_texte"] in decision["dates_decrets"]]
    if not candidats:
        return [], "aucun"
    if len(candidats) == 1:
        return [candidats[0]["cid"]], "date"
    mots = set(re.findall(r"\w+", decision["conclusions"].lower()))
    scores = [max((len(_mots(g["nom"]) & mots) for g in d["groupements"]), default=0) for d in candidats]
    meilleur = max(scores)
    if meilleur and scores.count(meilleur) == 1:
        return [candidats[scores.index(meilleur)]["cid"]], "nom"
    return [d["cid"] for d in candidats], "ambigu"
