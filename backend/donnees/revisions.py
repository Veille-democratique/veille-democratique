"""Révisions de la Constitution et référendums (étude du 11/12/2026,
docs/synthese/etude-revisions-constitution.md ; décisions du porteur du même jour).

Fonctions pures, sans base, testées dans tests/test_revisions.py ; le filtre de collecte
(collecte/extraction.py, source JORF_REVISIONS) et la transformation les appliquent.
- Dossiers de l'Assemblée de la procédure 7 (« Projet ou proposition de loi constitutionnelle ») : nature du
  texte lue dans le premier dépôt (texte `PRJL…` : projet du Gouvernement ; sinon proposition), étapes lues
  dans les actes (dépôts, décisions de chaque assemblée, Congrès, promulgation, retrait).
- Journal officiel : décrets qui soumettent un texte au référendum ou au Parlement réuni en Congrès, et ceux
  qui abrogent un tel décret ; article de la Constitution invoqué lu dans les visas, quand le fonds les donne
  (vides dans les versions anciennes : l'historique depuis 1958 viendra d'une liste vérifiée à part).
- Conseil constitutionnel : décisions REF (référendums) et RIP (référendum d'initiative partagée) de CONSTIT,
  classées par leur titre.
"""

import datetime as dt
import html
import re

PROCEDURE_REVISION = "7"
PROCEDURE_RIP = "23"

# ---------- dossiers de l'Assemblée ----------

ETAPE = re.compile(r"^(?:(?:AN|SN|CMP|CG)\d*-(?:DEPOT|DEBATS-DEC)|CG\d+-CONV|PROM-PUB)$")
RETRAIT = re.compile(r"RTRINI")
CHAMBRES = {"AN": "Assemblée nationale", "SN": "Sénat", "CMP": "Commission mixte paritaire",
            "CG": "Congrès", "PROM": "Président de la République"}  # fmt: skip


def nature_texte(actes: list[dict]) -> str:
    """« projet » si le premier texte déposé est un projet du Gouvernement (`PRJL…`), sinon « proposition » ;
    vide si le dossier n'a pas de dépôt."""
    for a in actes:
        if (a.get("codeActe") or "").endswith("-DEPOT") and a.get("texteAssocie"):
            return "projet" if str(a["texteAssocie"]).startswith("PRJL") else "proposition"
    return ""


def _jour(valeur) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(valeur)[:10]) if valeur else None
    except ValueError:
        return None


def _vote(acte: dict) -> str:
    refs = (acte.get("voteRefs") or {}).get("voteRef")
    if isinstance(refs, list):
        refs = refs[0] if refs else ""
    return refs or ""


def etape_type(code: str) -> str:
    if RETRAIT.search(code):
        return "retrait"
    if code.endswith("-DEPOT"):
        return "dépôt"
    if code.endswith("-CONV"):
        return "réunion du Congrès"
    if code == "PROM-PUB":
        return "promulgation"
    return "décision"


def etapes(actes: list[dict]) -> list[dict]:
    """Étapes d'un dossier de révision, dans l'ordre des actes : chambre, date, type, issue lue dans
    `statutConclusion`, scrutin et texte associés. Les actes sans date sont écartés."""
    sortie = []
    for a in actes:
        code = a.get("codeActe") or ""
        if not (ETAPE.match(code) or RETRAIT.search(code)):
            continue
        jour = _jour(a.get("dateActe"))
        if jour is None:
            continue
        prefixe = re.match(r"[A-Z]+", code).group()
        sortie.append({
            "code": code[:30],
            "chambre": CHAMBRES.get(prefixe, prefixe),
            "date": jour,
            "type": etape_type(code),
            "issue": ((a.get("statutConclusion") or {}).get("libelle") or "")[:120],
            "scrutin": _vote(a)[:30],
            "texte": str(a.get("texteAssocie") or "")[:40],
            "url_legifrance": ((a.get("infoJO") or {}).get("urlLegifrance") or "")[:300],
        })  # fmt: skip
    return sortie


def vivant(nature: str, etapes_dossier: list[dict]) -> bool:
    """Texte « vivant » (étude, § 3) : projet du Gouvernement, ou proposition adoptée par au moins une
    assemblée."""
    if nature == "projet":
        return True
    return any(e["type"] == "décision" and e["issue"].lower().startswith(("adopt", "vot", "modifi"))
               for e in etapes_dossier)  # fmt: skip


# ---------- Journal officiel ----------

DECRET = re.compile(r"soumettre\b.*\b(?:r[ée]f[ée]rendum|congr[eè]s)", re.IGNORECASE)
RECTIFICATIF = re.compile(r"\brectificatif\b", re.IGNORECASE)
ABROGATION = re.compile(r"^\W*d[ée]cret\b.{0,60}\babrogeant\b", re.IGNORECASE)
CONSTITUTIONNEL = re.compile(r"loi[s]? constitutionnelle|r[ée]vision de la constitution", re.IGNORECASE)
VISA_ARTICLES = re.compile(r"articles?\s+((?:\d+(?:-\d+)?(?:\s*,\s*|\s+et\s+)?)+)", re.IGNORECASE)


def _champ(xml: str, nom: str) -> str:
    m = re.search(rf"<{nom}[^>]*>(.*?)</{nom}>", xml, re.DOTALL)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split()) if m else ""


def _date(texte: str) -> dt.date | None:
    d = _jour(texte)
    return None if d is None or d.year == 2999 else d  # 2999-01-01 : date non renseignée par la DILA


def garder_decret(xml: str) -> bool:
    """Filtre de collecte : version d'un décret (JORFTEXT) qui soumet un texte au référendum ou au Congrès,
    ou qui abroge un tel décret ; rectificatifs exclus ; toutes dates."""
    if not _champ(xml, "ID").startswith("JORFTEXT") or _champ(xml, "NATURE") != "DECRET":
        return False
    titre = _champ(xml, "TITREFULL")
    return bool(DECRET.search(titre)) and not RECTIFICATIF.search(titre)


def type_decret(titre: str) -> str:
    if ABROGATION.search(titre):
        return "abrogation"
    if re.search(r"congr[eè]s", titre, re.IGNORECASE):
        return "congrès"
    return "référendum (révision)" if CONSTITUTIONNEL.search(titre) else "référendum (loi)"


def articles_vises(visas: str) -> list[str]:
    """Articles de la Constitution cités par les visas (« Vu la Constitution, notamment ses articles 3, 60
    et 89 » ; « Vu l'article 89 de la Constitution ») ; ceux d'autres textes (ordonnance n° 58-1067…) ne sont
    pas lus."""
    trouves = []
    for phrase in re.split(r";", visas):
        if not re.search(r"\bconstitution\b", phrase, re.IGNORECASE):  # pas « Conseil constitutionnel »
            continue
        phrase = re.split(r"ordonnance|loi organique|d[ée]cision", phrase, flags=re.IGNORECASE)[0]
        for m in VISA_ARTICLES.finditer(phrase):
            trouves += re.findall(r"\d+(?:-\d+)?", m.group(1))
    return list(dict.fromkeys(trouves))


def fondement(articles: list[str]) -> str:
    """Voie de la Constitution lue dans les visas : « 89 », « 11 », ou vide si les visas ne le disent pas."""
    if "89" in articles:
        return "89"
    if "11" in articles:
        return "11"
    return ""


def lire_decret(xml: str) -> dict:
    titre = _champ(xml, "TITREFULL")
    articles = articles_vises(_champ(xml, "VISAS"))
    return {
        "numero": _champ(xml, "NUM")[:30],
        "date": _date(_champ(xml, "DATE_TEXTE")),
        "date_publication": _date(_champ(xml, "DATE_PUBLI")),
        "titre": titre,
        "type": type_decret(titre),
        "articles_visas": articles,
        "fondement": fondement(articles),
    }


# ---------- décisions REF et RIP du Conseil constitutionnel ----------


def type_decision(nature: str, titre: str) -> str:
    """Classement d'une décision REF ou RIP par son titre."""
    t = titre.lower()
    if "proclamation des résultats" in t:
        return "proclamation des résultats"
    if "délégués" in t:
        return "désignation des délégués"
    if t.startswith("observations"):
        return "observations"
    if nature == "RIP":
        return "contrôle d'une proposition (RIP)" if t.startswith("proposition de loi") else "autre"
    if "requête" in t or "demande" in t:
        return "requête"
    return "autre"
