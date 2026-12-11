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


# ---------- texte déposé : articles de la Constitution modifiés (PR 2, 11/12/2026) ----------

AN_DOCS = "https://www.assemblee-nationale.fr/dyn/docs/{}.raw"
SENAT_LEG = "https://www.senat.fr/leg/{}.html"


def texte_initial(dossier: dict) -> tuple[str, str] | None:
    """Premier texte déposé d'un dossier de l'Assemblée et adresse de sa page : site de l'Assemblée pour un
    texte déposé à l'Assemblée, site du Sénat (adresse tirée de `senatChemin`) pour un texte déposé au
    Sénat ; None si le dossier ne permet pas de la construire."""
    from . import an  # import local : revisions reste utilisable sans Django

    for a in an.actes(dossier.get("actesLegislatifs")):
        texte = str(a.get("texteAssocie") or "")
        if not ((a.get("codeActe") or "").endswith("-DEPOT") and texte):
            continue
        if texte.startswith(("PIONAN", "PRJLAN")):
            return texte, AN_DOCS.format(texte)
        chemin = (dossier.get("titreDossier") or {}).get("senatChemin") or ""
        m = re.search(r"senat\.fr/dossier-legislatif/([a-z]+\d\d-\d+)\.html", chemin)
        return (texte, SENAT_LEG.format(m.group(1))) if m else None
    return None


def texte_page(page: str) -> str:
    """Texte lisible d'une page HTML (scripts, styles et balises retirés, espaces réduits)."""
    page = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


INTITULE = re.compile(r"(?:PROPOSITION|PROJET) DE LOI CONSTITUTIONNELLE")
# Intitulé mal saisi (« proposition de loi ORGANIQUE » au-dessus du dispositif d'une loi constitutionnelle,
# texte n° 377 de la 16e législature) : repli sur toute mention, en majuscules ou non
INTITULE_LARGE = re.compile(r"(?:proposition|projet) de loi", re.IGNORECASE)
# Majuscule exigée : l'exposé des motifs parle de « cet article unique »
PREMIER_ARTICLE = re.compile(r"\bArticle\s+(?:1\s*er|[Pp]remier|unique)\b")
# Fin du dispositif : notes de bas de page de l'Assemblée (« ( [1] ) Sources… »), pied de page du Sénat
FIN_DISPOSITIF = re.compile(r"\(\s*\[\d+\]\s*\)|Les thèmes associés à ce texte")


def dispositif(texte: str) -> str:
    """Dispositif du texte (ses articles, sans l'exposé des motifs) : à partir du premier article qui suit le
    dernier intitulé « PROPOSITION (ou PROJET) DE LOI CONSTITUTIONNELLE », à défaut la dernière mention
    d'une proposition ou d'un projet de loi suivie d'un article ; vide s'il n'est pas trouvé (page publiée
    sans le texte)."""
    for motif in (INTITULE, INTITULE_LARGE):
        for intitule in reversed(list(motif.finditer(texte))):
            m = PREMIER_ARTICLE.search(texte, intitule.end())
            if m:
                return FIN_DISPOSITIF.split(texte[m.start() :], maxsplit=1)[0].strip()
    return ""


TIRETS = str.maketrans({"‐": "-", "‑": "-", "–": "-", " ": " ", " ": " "})
NUMERO = r"(?:\d+(?:\s*er)?|premier)(?:\s*-\s*\d+)*"
# « article 8 », « articles 73 et 74 », « articles 11, 34 et 89 » : en minuscules, pour ne pas lire les
# intitulés des articles du texte lui-même (« Article 2 »)
MENTION = re.compile(rf"\barticles?\s+({NUMERO}(?:\s*(?:,|et|à)\s*{NUMERO})*)")
# Article d'un autre texte que la Constitution : écarté
AUTRE_TEXTE = re.compile(
    r"[\s,]*(?:(?:\w+\s+)?alinéas?\s+\S+\s+)?(?:de\s+la\s+(?:présente\s+)?loi|du\s+code|de\s+l[’']ordonnance|"
    r"de\s+la\s+Charte|du\s+[Rr]èglement|de\s+la\s+Déclaration|du\s+traité|de\s+la\s+convention|"
    r"de\s+l[’']accord|du\s+décret|de\s+la\s+même\s+loi|du\s+même\s+code|de\s+celle-ci|de\s+celui-ci)",
    re.IGNORECASE,
)
# « … la loi organique mentionnée aux articles 1, 2 et 3. », « tel que défini à l’article 2. »,
# « dans les conditions prévues à l’article 1er » : renvoi aux
# articles du texte lui-même
RENVOI_INTERNE = re.compile(r"(?:mentionnée?s?|définie?s?|prévue?s?)\s+(?:aux|à\s+l[’'])\s*$")
# Phrases du dispositif : fin de phrase, deux-points, point-virgule, intitulé d'un article du texte
PHRASE = re.compile(r"(?<=[.;:])\s+|\bArticle\s+(?:\d+|1\s*er|premier|unique)\b")
TEXTE_ANNEXE = re.compile(r"Charte\s+de\s+l[’']environnement|Déclaration\s+des\s+droits")
TITRE = re.compile(r"\b(?:[Ll]e|du|au)\s+titre\s+([IVXL]+(?:\s+bis)?)\b")
AUTRES_PARTIES = {
    "Préambule": re.compile(r"\b[Pp]réambule\b"),
    "Charte de l'environnement": re.compile(r"Charte\s+de\s+l[’']environnement"),
    "Déclaration des droits de l'homme et du citoyen": re.compile(r"Déclaration\s+des\s+droits"),
}


def _sans_citations(texte: str) -> str:
    """Retire le texte cité entre « » (rédaction nouvelle, qui peut renvoyer à d'autres articles)."""
    return re.sub(r"«[^»]*»", " ", texte)


def articles_modifies(dispositif_texte: str) -> dict:
    """Articles de la Constitution nommés par le dispositif, dans l'ordre de la Constitution, hors texte
    cité (« L'article 73 est ainsi rédigé », « Après l'article 72-4 de la Constitution, il est inséré un
    article 72-5 ») ; les articles d'un autre texte (loi, code, présente loi, Charte…) et les renvois du texte
    à ses propres articles sont écartés. Autres parties nommées : titres (« Le titre XI de la Constitution
    est abrogé »), Préambule, Charte de l'environnement, Déclaration de 1789."""
    t = _sans_citations(dispositif_texte.translate(TIRETS))
    articles = []
    for phrase in PHRASE.split(t):
        # « Après l'article 2 de la Charte de l'environnement, il est inséré un article 2-1 » : la phrase
        # ne parle que de la Charte (ou de la Déclaration), l'article créé n'est pas de la Constitution
        if TEXTE_ANNEXE.search(phrase) and not re.search(r"\bConstitution\b", phrase):
            continue
        for m in MENTION.finditer(phrase):
            if AUTRE_TEXTE.match(phrase, m.end()):
                continue
            debut = max(0, m.start() - 30)
            # « prévues à l'article 11 et aux deux premiers alinéas de l'article 89 de la Constitution » :
            # la Constitution est nommée plus loin, ce n'est pas un renvoi interne
            suite = phrase[m.end() : m.end() + 120]
            if RENVOI_INTERNE.search(phrase, debut, m.start()) and not re.search(r"\bConstitution\b", suite):
                continue
            for n in re.findall(NUMERO, m.group(1)):
                articles.append(re.sub(r"\s+", "", n).replace("premier", "1er"))
    autres = [f"titre {n}" for n in dict.fromkeys(TITRE.findall(t))]
    autres += [nom for nom, motif in AUTRES_PARTIES.items() if motif.search(t)]
    return {"articles": sorted(set(articles), key=ordre_article), "autres": autres}


def ordre_article(numero: str) -> tuple[int, ...]:
    """Ordre de la Constitution : « 1er » < « 2 » < « 2-1 » < « 11 » < « 72-4 »."""
    return tuple(int(p) for p in re.findall(r"\d+", numero))
