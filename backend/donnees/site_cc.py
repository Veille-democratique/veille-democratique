"""Lecture d'une page de décision du site du Conseil constitutionnel (`/decision/AAAA/….htm`).

Sert aux décisions de la liste du Conseil absentes du fonds CONSTIT de la DILA (décision du porteur du
12/11/2026 ; `docs/sources/censures_reperage.md`, § 5). Les champs lus sont ceux que la transformation lit
dans
CONSTIT : numéro, nature, date, solution, titre, ECLI et texte de la décision ; la page n'est lue que dans son
bloc principal (les décisions voisines affichées en marge ont leur propre solution).
"""

import html
import re
from dataclasses import dataclass

MOIS = {
    "janvier": 1,
    "février": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
}
# espaces insécables dans les titres récents (« du 22\u00a0octobre\u00a02026 », 12/11/2026)
TITRE = re.compile(
    r'<h1 class="title">\s*Décision\s+n°\s*(.+?)\s+(QPC|DC)\s+du\s+(1er|\d{1,2})\s+(\w+)\s+(\d{4})\s*</h1>'
)
CHAMP = r'<div class="[^"]*field--name-field-{nom}\b[^"]*">(.*?)</div>'
ECLI = re.compile(r"ECLI(?:&nbsp;|\s)*:((?:(?:&nbsp;|\s)*[^<:\s&]+(?:&nbsp;|\s)*:){3}(?:&nbsp;|\s)*[\w.]+)")


@dataclass
class PageDecision:
    numero: str
    nature: str
    date: str  # AAAA-MM-JJ
    solution: str
    titre: str
    ecli: str
    contenu: str  # HTML du texte de la décision (bloc « contenu original »)


def _texte(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _champ(page: str, nom: str) -> str | None:
    m = re.search(CHAMP.format(nom=nom), page, re.S)
    return m.group(1) if m else None


def lire(page: str) -> PageDecision | None:
    """Champs de la décision, ou None si la page n'est pas une page de décision DC ou QPC lisible."""
    t = TITRE.search(page)
    contenu = re.search(
        r'<div class="[^"]*field--name-field-contenu-original\b[^"]*">(.*?)</div>'
        r'\s*(?:<div class="wrapper-abstrats"|</div>)',
        page,
        re.S,
    )
    if t:
        page = page[t.start() :]  # bloc principal : les décisions affichées en marge ont leur propre solution
    if not t or not contenu:
        return None
    jour, mois = (1 if t.group(3) == "1er" else int(t.group(3))), MOIS.get(t.group(4).lower())
    if mois is None:
        return None
    e = ECLI.search(contenu.group(1))
    ecli = "ECLI:" + re.sub(r"(?:&nbsp;|\s)+", "", e.group(1)) if e else ""
    return PageDecision(
        numero=t.group(1).strip(),
        nature=t.group(2),
        date=f"{t.group(5)}-{mois:02d}-{jour:02d}",
        solution=_texte(_champ(page, "solution-normalisee") or ""),
        titre=_texte(_champ(page, "titre-complet") or ""),
        ecli=ecli,
        contenu=contenu.group(1),
    )


def nature_qualifiee(titre: str) -> str:
    """Nature qualifiée d'une décision DC, comme dans CONSTIT, d'après le titre du texte examiné : DC03 (loi
    organique), DC04 (loi), DC02 (résolution), DC01 (traité ou accord)."""
    t = titre.lower()
    if t.startswith("loi organique"):
        return "DC03"
    if t.startswith("loi"):
        return "DC04"
    if t.startswith("résolution"):
        return "DC02"
    return "DC01"


def vers_constit(p: PageDecision, url: str):
    """Élément XML aux balises de CONSTIT lues par la transformation (représentation interne, jamais gardée :
    le brut est la page du site). Sans LOI_DEF : la loi déférée d'une DC est cherchée par son titre."""
    import xml.etree.ElementTree as ET

    r = ET.Element("DECISION_SITE_CC")
    for balise, valeur in (
        ("ID", url),
        ("NATURE", p.nature),
        ("NUMERO", p.numero),
        ("DATE_DEC", p.date),
        ("SOLUTION", p.solution),
        ("TITRE", p.titre),
        ("ECLI", p.ecli),
        ("URL_CC", url),
        ("NATURE_QUALIFIEE", nature_qualifiee(p.titre) if p.nature == "DC" else ""),
    ):
        ET.SubElement(r, balise).text = valeur
    contenu = ET.SubElement(r, "CONTENU")
    contenu.text = p.contenu  # HTML en texte : la transformation en retire les balises (`normaliser`)
    return r
