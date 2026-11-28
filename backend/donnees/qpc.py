"""QPC : loi d'origine citée par la décision, date de saisine, articles du dispositif (jalon 2 : C1, C3b).

Reprise sans changement des règles des explorations (`explorations/c3a_lois.py` : passages ;
`c3b_lois.py` : lois citées, changement des circonstances ; `legifrance_qpc.py` : date de saisine, articles
du dispositif). Notes de méthode : `docs/sources/qpc_loi_origine.md`, `docs/sources/c3b_lois.md`.

Règles :
- **Lois citées** : la phrase de saisine et le premier paragraphe des motifs. Quand le passage dit « dans sa
  rédaction résultant de la loi … », seules ces lois sont retenues ; sinon, toutes les lois citées dans ces
  passages. Une loi citée par sa date est rattachée par la liste des lois promulguées du Sénat quand une
  seule loi a cette date, sinon par les visas de la décision quand ils ne désignent qu'une loi à cette date ;
  à défaut, elle reste « loi du … ».
- **Articles** : ceux que le dispositif déclare contraires à la Constitution, avec les mots censurés s'il
  les cite.
- **Non-conformité de date à date** (décision du porteur du 13/11/2026) : non-conformité **partielle** si le
  dispositif déclare conforme une autre disposition sans borne de date ; sinon **totale**. La déclaration de
  conformité de la même disposition pour l'autre période (« conforme … à compter du », « avant le ») ne
  compte pas.
- **Rangement d'un article sous une censure** (décision du porteur du 12/11/2026) : la censure au fond dont
  le raisonnement cite son numéro ; à défaut, la première censure au fond de la décision.
"""

import collections
import re
from dataclasses import dataclass, field

REGLES_VERSION = "qpc-2026-11-13"

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()

# ---------- passages où la décision désigne les dispositions examinées (c3a_lois.py) ----------

DEB = re.compile(r"relatives? à la conformité|portant sur la conformité")
FIN = re.compile(
    r"Au vu des textes|Vu la Constitution|enregistrée? au secrétariat|LE CONSEIL CONSTITUTIONNEL,|"
    r"Le Conseil constitutionnel,? au vu"
)
# fin de phrase : point suivi d'un numéro de paragraphe ou d'une majuscule, et non « L. 4424-9 » (10/11/2026)
PREMIER_MOTIF = re.compile(
    r"(?:Conseil constitutionnel est (?:donc )?saisi|question (?:prioritaire de constitutionnalité )?"
    r"porte (?:donc )?sur|doit être considérée comme portant sur)"
    r"(.{0,700}?)(?:\.\s+(?=\d+\.\s|[A-ZÀ-Ý][a-zà-ÿ])|;)"
)


def saisine(texte: str) -> str:
    """Phrase de saisine (« relative à la conformité … »), ou chaîne vide."""
    m = DEB.search(texte)
    if not m:
        return ""
    f = FIN.search(texte, m.end())
    return texte[m.end() : f.start() if f else m.end() + 1500]


def passages(texte: str) -> str:
    """Phrase de saisine et premier paragraphe des motifs. Trois premières occurrences : la première est
    souvent la phrase type « doit être considérée comme portant sur les dispositions applicables au litige »
    (2024-1104)."""
    motifs = [m.group(1) for _i, m in zip(range(3), PREMIER_MOTIF.finditer(texte), strict=False)]
    return saisine(texte) + " " + " ".join(motifs)


# ---------- lois citées (c3b_lois.py) ----------

LOI_NUM = re.compile(r"\bloi (?:organique )?n° ?(\d{2,4})[-–](\d+)")
LOI_DATE = re.compile(r"\bloi (?:organique )?(?:n° ?\d{2,4}[-–]\d+ )?du (\d{1,2})(?:er)? (\w+) (\d{4})")
# le passage s'arrête à l'article suivant : coupé à 160 caractères, il tronquait le numéro de la loi suivante
# (2020-868 : « loi n° 2013-12… » pour 2013-1278, 14/11/2026)
REDACTION = re.compile(
    r"rédactions? (?:résultant|issues?) de (?:l'article \S+ de )?(?:la )?((?:(?!\barticles?\s).){0,300})"
)
VISA = re.compile(r"\bloi (?:organique )?n° ?(\d{2,4})[-–](\d+) du (\d{1,2})(?:er)? (\w+) (\d{4})")
ORDONNANCE = re.compile(r"\bordonnance (?:n° ?[\d-]+ )?du \d|\bordonnance n°")
# « dans leur rédaction antérieure à l'ordonnance … » ne désigne pas l'ordonnance comme origine (2011-200)
ANTERIEURE = re.compile(r"rédactions? antérieures? à l'ordonnance n° ?[\d-]+")
# le Conseil constate le changement ; le simple rappel de la règle (« sauf changement des circonstances »)
# ne compte pas
CIRCONSTANCES = re.compile(r"changement des circonstances (?:de droit |de fait )?justifiant")


def date_iso(j: str, m: str, a: str) -> str | None:
    m = m.lower()
    return f"{a}-{MOIS.index(m) + 1:02d}-{int(j):02d}" if m in MOIS else None


def num(annee: str, n: str) -> str:
    """Numéro canonique : « 85-677 » avant 2000, « 2009-1437 » ensuite (forme des LOI_DEF et du Sénat)."""
    return f"{annee[-2:] if len(annee) == 4 and annee < '2000' else annee}-{int(n)}"


def visees(texte: str) -> dict[str, set[str]]:
    """{date : numéros} des lois que la décision désigne avec numéro et date (visas, motifs)."""
    res = collections.defaultdict(set)
    for m in VISA.finditer(texte):
        d = date_iso(m.group(3), m.group(4), m.group(5))
        if d:
            res[d].add(num(m.group(1), m.group(2)))
    return res


def _lois_du_passage(p: str, senat_par_date: dict, vis: dict) -> set[str]:
    res = set()
    for m in LOI_NUM.finditer(p):
        res.add(num(m.group(1), m.group(2)))
    for m in LOI_DATE.finditer(p):
        d = date_iso(m.group(1), m.group(2), m.group(3))
        if not d:
            continue
        c = senat_par_date.get(d, [])
        v = vis.get(d, set())
        res.add(c[0] if len(c) == 1 else next(iter(v)) if len(v) == 1 else f"loi du {d}")
    return res


def lois_citees(texte: str, senat_par_date: dict[str, list[str]]) -> set[str]:
    """Numéros des lois citées, ou « loi du AAAA-MM-JJ » quand la date ne désigne pas une seule loi connue."""
    p = passages(texte)
    vis = visees(texte)
    red = [m.group(1) for m in REDACTION.finditer(p) if m.group(1).startswith(("loi", "Loi"))]
    lois = set().union(*(_lois_du_passage(x, senat_par_date, vis) for x in red)) if red else set()
    if not lois:
        lois = _lois_du_passage(p, senat_par_date, vis)
    return _sans_doublon_de_date(lois)


# « l'article 362 …, dans sa rédaction résultant de la loi du 15 août 2014 …, et de l'article 365-1 …, dans
# sa rédaction issue de la loi du 10 août 2011 » (2017-694) : chaque loi va avec son article (14/11/2026)
ARTICLE = r"\d[\w-]*(?: [A-Z]{1,3}\b)*|[LRD]\.? ?\d[\w.-]*"
ARTICLE_REDACTION = re.compile(
    r"\barticles? (" + ARTICLE + r")\b((?:(?!\barticles?\s)[^;]){0,120}?),? dans "
    r"(?:(?:sa|leur) rédactions? (?:résultant|issues?) de (?:l'article \S+ de )?(?:la )?"
    r"(même loi|loi(?:(?!\barticles?\s)[^;]){0,160})|(?:la|leur) même rédaction)"
)
# « de la loi n° 2010-729 du 30 juin 2010 et de la loi du 21 décembre 2012 » : deux lois ; mais une loi citée
# dans le titre de la précédente n'en est pas une (2015-509 : « loi n° 91-1407 du 31 décembre 1991 modifiant …
# la loi n° 90-85 »)
LOI_SUIVIE = re.compile(
    r"^loi (?:organique )?(?:n° ?[\d-]+ )?(?:du \d{1,2}(?:er)? \w+ \d{4})?"
    r"(?: mentionnée ci-dessus| précitée)?\s*(?:,|\bet)\s+(?:de\s+)?(?:la\s+)?$"
)


def lois_de_la_redaction(segment: str) -> str:
    """Début du passage qui ne garde que les lois de la rédaction, sans celles citées dans leurs titres."""
    morceaux = [x for x in re.split(r"(?=\bloi\b)", segment) if x]
    garde = morceaux[0]
    dernier = morceaux[0]
    for x in morceaux[1:]:
        if not LOI_SUIVIE.match(dernier):
            break
        garde += x
        dernier = x
    return garde


AUTRES_ARTICLES = re.compile(rf"(?:,|\bet)\s+({ARTICLE})")


def _par_article(segment: str, senat_par_date: dict, vis: dict) -> dict[str, set[str]]:
    res, precedentes = collections.defaultdict(set), set()
    for m in ARTICLE_REDACTION.finditer(segment):
        # « dans sa rédaction résultant de la même loi » (2017-664) : loi de l'article précédent
        # « dans la même rédaction » (2021-905) : idem
        meme = m.group(3) in (None, "même loi")
        lois = (
            precedentes if meme else _lois_du_passage(lois_de_la_redaction(m.group(3)), senat_par_date, vis)
        )
        precedentes = lois
        # « des articles 707, 723-1 et 723-7 du code …, dans leur rédaction … » (2021-898)
        suite = re.split(r"\s(?:du|de|des)\s", m.group(2))[0]
        for a in [m.group(1), *AUTRES_ARTICLES.findall(suite)]:
            if lois:
                res[cle_article(a)] |= lois
    return {a: _sans_doublon_de_date(x) for a, x in res.items()}


def cle_article(numero: str) -> str:
    """« L. 2232-12 » et « L2232-12 », « 150 VI » et « 150VI » : même article."""
    return numero.replace(" ", "").replace(".", "")


def lois_par_article(texte: str, senat_par_date: dict[str, list[str]]) -> dict[str, set[str]]:
    """{article : lois de sa rédaction} quand la saisine ou le début des motifs associent un article à sa
    loi."""
    return _par_article(passages(texte), senat_par_date, visees(texte))


def lois_du_dispositif(texte: str, senat_par_date: dict[str, list[str]]) -> dict[str, set[str]]:
    """{article : lois de sa rédaction} lues dans le dispositif (« l'article 148-5 …, dans sa rédaction
    résultant de la loi n° 93-2 …, est contraire à la Constitution », 2019-791). Prioritaire sur la
    saisine : c'est la disposition censurée elle-même (14/11/2026). Les mots censurés, entre guillemets, sont
    ignorés."""
    m = DISPOSITIF.search(texte)
    if not m:
        return {}
    disp = re.split(r"Délibéré par le Conseil|La présente décision sera publiée", texte[m.end() :])[0]
    res = {}
    for p in ARTICLE_DISP.split(re.sub(r"«[^»]*»", "« »", disp)):
        if CONTRAIRE.search(p) and not NON_CONTRAIRE.search(p):
            p = re.split(r"\bconformes? à la Constitution|Le surplus|Sous (?:la|les) réserves?", p)[0]
            for a, lois in _par_article(p, senat_par_date, visees(texte)).items():
                res.setdefault(a, set()).update(lois)
    return res


def _sans_doublon_de_date(lois: set[str]) -> set[str]:
    """Une loi citée par sa date et par son numéro ne compte qu'une fois."""
    return {x for x in lois if not (x.startswith("loi du") and any(not y.startswith("loi du") for y in lois))}


def lois_des_passages(texte: str, senat_par_date: dict[str, list[str]]) -> set[str]:
    """Toutes les lois que désignent la phrase de saisine et le début des motifs, sans la restriction
    « dans sa rédaction résultant de » de `lois_citees` : loi examinée en QPC (C3a, c3a_lois.py)."""
    return _sans_doublon_de_date(_lois_du_passage(passages(texte), senat_par_date, visees(texte)))


def cite_numero(texte: str, loi: str) -> bool:
    """La loi est-elle citée par son numéro dans les passages (sinon : par sa date seulement) ?"""
    return any(num(m.group(1), m.group(2)) == loi for m in LOI_NUM.finditer(passages(texte)))


def ordonnance_citee(texte: str) -> bool:
    return bool(ORDONNANCE.search(ANTERIEURE.sub("", passages(texte))))


def changement_circonstances(texte: str) -> bool:
    return bool(CIRCONSTANCES.search(texte))


# ---------- date de saisine (legifrance_qpc.py) ----------

SAISINE = re.compile(r"saisi (?:par [^,(]{0,40} )?(?:le )?(\d{1,2})(?:er)? (\w+) (\d{4})", re.IGNORECASE)


def date_saisine(texte: str) -> str | None:
    """Date à laquelle le Conseil d'État ou la Cour de cassation a saisi le Conseil (AAAA-MM-JJ), ou None."""
    m = SAISINE.search(texte)
    return date_iso(m.group(1), m.group(2), m.group(3)) if m else None


# ---------- articles du dispositif (legifrance_qpc.py) ----------

DISPOSITIF = re.compile(
    r"D\s*É\s*C\s*I\s*D\s*E\b|LE CONSEIL CONSTITUTIONNEL DÉCIDE|Le Conseil constitutionnel décide"
)
ARTICLE_DISP = re.compile(r"Article (?:\d+|1er)\s*\.?\s*[-–—]")
CONTRAIRE = re.compile(r"contraires? à la Constitution")
NON_CONTRAIRE = re.compile(r"\bnon contraire|ne sont pas contraires|n'est pas contraire")
MOTS = re.compile(r"«\s*(.+?)\s*»")
NUM = (
    r"(?:[LRDAO]\.? ?\*?)?\d+(?:[-–. ]\d+)*"
    # « 150 VI », « 150 UA », « 1649 AE » du code général des impôts : lettres groupées (14/11/2026 ;
    # « 150 V » était lu pour « 150 VI » dans 2020-868)
    r"(?: (?:bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies|[A-Z]{1,3}\b))*"
)
REF = re.compile(
    rf"articles? ((?:{NUM})(?:(?:, | et | ainsi que ){NUM})*)"
    rf"(?: du (code [^,;.«»]+?|livre des procédures fiscales|même code)"
    rf"(?= est| sont| ainsi| était| étaient| figurant| issu| modifié| tel| en tant qu"
    rf"|,|;|\.|:| dans| à | en | et |$))?"
)


def num_api(n: str) -> str:
    """« L. 134-6 » → « L134-6 », « 253 bis » → « 253 bis »."""
    n = n.replace("–", "-").replace("*", "")
    return re.sub(r"^([LRDAO])\.? ?", r"\1", n.strip())


@dataclass
class ArticleCensure:
    code: str | None  # « code de la santé publique », ou None (article d'une loi, ou code non lu)
    numero: str  # forme de l'API Légifrance : « L3213-2 »
    mots: list[str] = field(default_factory=list)

    @property
    def libelle(self) -> str:
        return f"article {self.numero}" + (f" du {self.code}" if self.code else "")


def articles_dispositif(texte: str) -> list[ArticleCensure]:
    """Articles déclarés contraires dans le dispositif, avec les mots censurés s'il les cite."""
    m = DISPOSITIF.search(texte)
    disp = texte[m.end() :] if m else ""
    disp = re.split(r"Délibéré par le Conseil|La présente décision sera publiée", disp)[0]
    code_saisine = re.search(
        r"du (code [^,;.]+?)(?= relatifs?| aux droits| en tant qu|[,;.]|$)", saisine(texte)
    )
    dernier_code = code_saisine.group(1) if code_saisine else None
    res = []
    for p in ARTICLE_DISP.split(disp):
        if not CONTRAIRE.search(p) or NON_CONTRAIRE.search(p):
            continue
        # ne pas lire la partie déclarée conforme ni les mots qui servent seulement de repère
        p = re.split(r"\bconformes? à la Constitution|Le surplus|Sous (?:la|les) réserves?", p)[0]
        p = re.sub(r"(?:après|avant) les mots :? ?«[^»]*»", "", p)
        mots = [x for x in MOTS.findall(p) if len(x) >= 3]
        # un article cité dans les mots censurés n'est pas censuré (2020-885 : « … au sens de l'article
        # L. 3123-1 du code du travail … », 14/11/2026)
        for r in REF.finditer(re.sub(r"«[^»]*»", "« »", p)):
            code = r.group(2)
            if code and code != "même code":
                dernier_code = code
            code = dernier_code if (not code or code == "même code") else code
            for n in re.split(r", | et | ainsi que ", r.group(1)):
                res.append((code, num_api(n), mots))
    # un même article cité deux fois : fusionner les mots
    fusion: dict = collections.OrderedDict()
    for code, n, mots in res:
        fusion.setdefault((code, n), []).extend(mots)
    return [ArticleCensure(c, n, m) for (c, n), m in fusion.items()]


CONFORME = re.compile(r"\bconformes? à la Constitution")
BORNE_DATE = re.compile(r"conformes? à la Constitution (?:à compter|avant|jusqu)")


def date_a_date_partielle(texte: str) -> bool:
    """Non-conformité de date à date : vrai si le dispositif déclare conforme une autre disposition, sans
    borne de date (2026-1190, article 3) ; la même disposition déclarée conforme pour l'autre période ne
    compte pas."""
    m = DISPOSITIF.search(texte)
    disp = texte[m.end() :] if m else ""
    disp = re.split(
        r"Délibéré par le Conseil|La présente décision sera publiée|Cette décision sera publiée", disp
    )[0]
    return any(CONFORME.search(p) and not BORNE_DATE.search(p) for p in ARTICLE_DISP.split(disp))


def motif_numero(numero: str) -> re.Pattern:
    """Numéro d'article tel que les motifs l'écrivent (« L. 3213-2 », « L 3213–2 », « 253 bis »)."""
    m = re.match(r"([LRDAO])(.*)", numero)
    lettre, reste = (m.group(1), m.group(2)) if m else ("", numero)
    corps = r"[-–]".join(re.escape(x) for x in reste.split("-"))
    prefixe = rf"{lettre}\.?\s?" if lettre else ""
    return re.compile(rf"(?<![\w.-]){prefixe}{corps}(?![\w-]|[-–]\d)")


def rang_censure(article: ArticleCensure, segments: list[tuple[int, str]]) -> int | None:
    """Rang de la censure au fond qui cite l'article (première trouvée), sinon de la première censure au fond.
    `segments` : (rang, raisonnement) des censures au fond, dans l'ordre."""
    if not segments:
        return None
    motif = motif_numero(article.numero)
    for rang, segment in segments:
        if motif.search(segment):
            return rang
    return segments[0][0]
