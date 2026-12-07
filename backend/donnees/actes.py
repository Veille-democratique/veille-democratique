"""Registre des actes structurants (étude du 05/12/2026, docs/synthese/etude-registre-actes.md ; réponses du
porteur du 05/12 : critère « texte modifié » strict, liste de 12 textes, décrets hors registre, depuis 1990).

Fonctions pures, sans base, testées dans tests/test_actes.py ; le filtre de collecte (collecte/extraction.py,
source JORF_ACTES) et la transformation les appliquent. Règle écrite avant les comptes (étude, § 4 et § 9) :
est inscrit tout texte publié au Journal officiel depuis le 1er janvier 1990 qui est
1. une loi constitutionnelle ;
2. une loi organique ;
3. une loi ou une ordonnance dont un article modifie l'un des textes de CIBLES : le texte de la liste figure
   dans la proposition qui précède le verbe de modification (« Le code électoral est ainsi modifié »,
   « L'article 3 de la loi n° 55-385 … est complété »), et pas seulement ailleurs dans l'article.
Limite écrite sur la page : une règle posée par un texte à part, qui ne modifie aucun texte de la liste, n'est
pas inscrite. Toute modification de la liste est datée et s'applique à toute la période.
"""

import datetime as dt
import html
import re

BALISE = re.compile(r"<[^>]+>")
DEBUT = "1990-01-01"
NATURES_PAR_NATURE = {"LOI_CONSTIT", "LOI_ORGANIQUE"}  # inscrites quel que soit leur contenu
NATURES = NATURES_PAR_NATURE | {"LOI", "ORDONNANCE"}

# clé (gardée en base), libellé, motif cherché dans la proposition ; liste fixée le 05/12/2026
CIBLES = {
    "58-1067": ("ordonnance n° 58-1067 (Conseil constitutionnel)", r"58-1067"),
    "2011-333": ("loi organique n° 2011-333 (Défenseur des droits)", r"2011-333"),
    "2017-55": ("loi n° 2017-55 (autorités administratives et publiques indépendantes)", r"2017-55"),
    "code-electoral": ("code électoral", r"code électoral"),
    "88-227": ("loi n° 88-227 (transparence financière de la vie politique)", r"88-227"),
    "csi": ("code de la sécurité intérieure", r"code de la sécurité intérieure"),
    "55-385": ("loi n° 55-385 (état d'urgence)", r"55-385"),
    "1901": ("loi du 1er juillet 1901 (contrat d'association)", r"1er juillet 1901"),
    "1881-reunions": ("loi du 30 juin 1881 (liberté de réunion)", r"30 juin 1881"),
    "1881-presse": ("loi du 29 juillet 1881 (liberté de la presse)", r"29 juillet 1881"),
    "86-1067": ("loi n° 86-1067 (liberté de communication)", r"86-1067"),
    "78-17": ("loi n° 78-17 (informatique, fichiers et libertés)", r"78-17"),
}
_MOTIFS = {cle: re.compile(motif) for cle, (_, motif) in CIBLES.items()}
MODIFIE = re.compile(
    r"(?:est|sont) (?:ainsi )?(?:modifiée?s?|complétée?s?|abrogée?s?|insérée?s?|remplacée?s?|"
    r"rédigée?s?|rétablie?s?)",
    re.IGNORECASE,
)
# début de la proposition : « : », « ; » ou fin de phrase (un point suivi d'une majuscule, sauf « L. 52-1 »),
# guillemet fermant compris : la fin d'un texte inséré (« … à cet effet. » III. - Le livre II … ») n'est pas
# le début de la proposition (loi n° 2026-798, art. 7, épreuve du 06/12/2026)
_COUPURE = re.compile(r"(?:[:;]|(?<![A-Z])\.)\s*»\s*|[:;]|(?<![A-Z])\.\s+(?=[A-ZÉÈÀÂ«])")
# fin : comme le début, un point après une majuscule seule (« article L. 742-11 ») ne finit pas la phrase
_FIN = re.compile(r"[:;]|(?<![^\w][A-Z])\.(?:\s|$)")
# un rectificatif est publié au Journal officiel comme un texte à part (JORFTEXT propre) : pas un acte
# (10 lois organiques sur le stock du 08/11/2026, écartées par l'étude)
RECTIFICATIF = re.compile(r"\brectificatif\b", re.IGNORECASE)
AVANT = 300  # caractères lus avant le verbe, au plus
LONGUEUR_PHRASE = 500


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", xml)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def _date(texte: str) -> dt.date | None:
    try:
        d = dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None
    return None if d.year == 2999 else d  # 2999-01-01 : date non renseignée dans les fonds de la DILA


def _entete(xml: str) -> dict:
    m = re.search(r"<TEXTE ([^>]*)>", xml)
    return dict(re.findall(r'(\w+)="([^"]*)"', m.group(1))) if m else {}


def modifications(texte: str) -> dict[str, str]:
    """Textes de la liste que modifie un article (critère strict), avec la première proposition qui le fait :
    du début de la proposition jusqu'au « : », au « ; » ou à la fin de phrase qui suit le verbe."""
    trouves = {}
    for m in MODIFIE.finditer(texte):
        debut = max(0, m.start() - AVANT)
        morceaux = _COUPURE.split(texte[debut : m.start()])
        avant = morceaux[-1]
        if len(morceaux) == 1 and debut > 0:
            # fenêtre ouverte au milieu de la proposition : on part du mot entier suivant, coupure marquée
            avant = "… " + avant.split(" ", 1)[-1].lstrip()
        cles = [c for c, rx in _MOTIFS.items() if c not in trouves and rx.search(avant)]
        if not cles:
            continue
        fin = _FIN.search(texte, m.end())
        phrase = (avant + texte[m.start() : fin.start() if fin else len(texte)]).strip()
        if len(phrase) > LONGUEUR_PHRASE:
            phrase = phrase[: LONGUEUR_PHRASE - 1].rstrip() + "…"
        for c in cles:
            trouves[c] = phrase
    return trouves


def garder_version(xml: str) -> bool:
    """Filtre de collecte, versions de textes : lois constitutionnelles et organiques publiées depuis 1990
    (inscrites par nature), hors rectificatifs."""
    nature = re.search(r"<NATURE>([A-Z_]+)</NATURE>", xml)
    publi = re.search(r"<DATE_PUBLI>(\d{4}-\d\d-\d\d)</DATE_PUBLI>", xml)
    if not (nature and nature.group(1) in NATURES_PAR_NATURE and publi and publi.group(1) >= DEBUT):
        return False
    return not RECTIFICATIF.search(_champ(xml, "TITREFULL"))


def garder_article(xml: str) -> bool:
    """Filtre de collecte, articles : article d'une loi (de toute nature) ou d'une ordonnance publiée depuis
    1990, qui modifie un texte de la liste (critère strict)."""
    e = _entete(xml)
    if e.get("nature") not in NATURES or e.get("date_publi", "")[:10] < DEBUT:
        return False
    if not MODIFIE.search(xml):
        return False
    titre = re.search(r"<TITRE_TXT[^>]*>([^<]*)", xml)
    if titre and RECTIFICATIF.search(titre.group(1)):
        return False
    return bool(modifications(_champ(xml, "BLOC_TEXTUEL")))


def lire_version(xml: str) -> dict:
    """Version d'un texte (loi constitutionnelle ou organique) : ce que la notice affiche."""
    return {
        "nature": _champ(xml, "NATURE"),
        "numero": _champ(xml, "NUM"),
        "date": _date(_champ(xml, "DATE_TEXTE")),
        "date_publication": _date(_champ(xml, "DATE_PUBLI")),
        "titre": _champ(xml, "TITREFULL"),
    }


def lire_article(xml: str) -> dict:
    """Article d'une loi ou d'une ordonnance : le texte qui le porte, et les textes de la liste qu'il
    modifie."""
    e = _entete(xml)
    titre = re.search(r"<TITRE_TXT[^>]*>([^<]*)", xml)
    return {
        "texte_cid": e.get("cid", ""),
        "nature": e.get("nature", ""),
        "numero": e.get("num", ""),
        "date": _date(e.get("date_signature", "")),
        "date_publication": _date(e.get("date_publi", "")),
        "titre": " ".join(html.unescape(titre.group(1)).split()) if titre else "",
        "article": _champ(xml, "NUM"),
        "modifications": modifications(_champ(xml, "BLOC_TEXTUEL")),
    }
