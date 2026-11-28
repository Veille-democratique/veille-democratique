# ruff: noqa: E501  (expressions copiées à l'identique de l'exploration, pour pouvoir les comparer ligne à ligne)
"""Tables analytiques du Conseil constitutionnel : entrées (passage d'une décision rangé sous une rubrique).

Reprise en code testé de `explorations/tables_cc.py` (règles du 08/11/2026, `docs/sources/tables_cc.md`). Les
expressions sont copiées à l'identique ; toute modification se fait d'abord dans l'exploration, avec une mesure.
Texte des PDF extrait par `pdftotext -layout` (paquet poppler-utils), comme dans l'exploration.
"""

import re
import unicodedata

RUBRIQUE = re.compile(r"^\s+(\d+(?:\.\d+)+)\s+(\S.*?)\s*$")
TITRE = re.compile(r"^\s*(\d{1,2})\s{2,}([A-ZÀÂÇÉÈÊÎÔÙÛ][A-ZÀÂÇÉÈÊÎÔÙÛ0-9' ,()-]{3,})\s*$")
REFERENCE = re.compile(
    r"\((\d{4}-\d+(?:/\d+)*(?: et autres)?) (QPC|DC|LP|L|AN|SEN|ELEC|LOM|FNR|PDR|ORGA|REF|D|I|AR16|RIP)\b([^()]*)\)"
)


def norm(t):
    t = t.replace("’", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", t).strip()


def mots(t):
    """Mots en minuscules, sans numéros de paragraphe, « considérant que », ponctuation ni entités HTML."""
    t = norm(t.replace("&nbsp;", " ")).lower()
    t = re.sub(r"\b\d+\. |considérant (?:qu'|que )|", "", t)
    return re.findall(r"[a-zà-ÿœ0-9]+", t)


def ressemblance(segment, texte, n=6):
    """Part des suites de n mots de la fin du raisonnement présentes dans le texte de l'entrée."""
    a = mots(segment)[-60:]
    b = mots(texte)
    sa = {tuple(a[i : i + n]) for i in range(len(a) - n + 1)}
    sb = {tuple(b[i : i + n]) for i in range(len(b) - n + 1)}
    return len(sa & sb) / len(sa) if sa else 0


# Dernière phrase d'une entrée qui conclut à l'absence de méconnaissance (règle du 08/11/2026, figée avant la mesure) :
# un tel passage, voisin d'une censure « il résulte de tout ce qui précède », ne désigne pas la norme méconnue.
CONFORMITE = re.compile(
    r"\b(?:ne (?:méconna\w+|porte\w* (?:pas|aucune)|sont pas contraires?|est pas contraire)|n'(?:a|ont) pas (?:méconnu|porté)"
    r"|n'(?:est|sont) pas contraires?|doit être écarté|doivent être écartés|n'en résulte pas|conformes? à la Constitution)",
    re.IGNORECASE,
)


def conclut_conformite(texte):
    """Vrai si la dernière phrase de l'entrée conclut à l'absence de méconnaissance (et non à une censure)."""
    phrases = [p for p in re.split(r"(?<=[.;])\s+", texte.strip()) if p]
    fin = phrases[-1] if phrases else ""
    return bool(CONFORMITE.search(fin)) and not re.search(
        r"\b(?:non conforme|contraires? à la Constitution|Censure)\b", fin
    )


def rattacher(extrait, entrees_decision):
    """Entrées des tables qui reprennent la censure : texte voisin (suites de 6 mots), hors conclusions de conformité."""
    return [
        e
        for e in entrees_decision
        if max(ressemblance(extrait, e[5]), ressemblance(e[5], extrait)) >= 0.5
        and not conclut_conformite(e[5])
    ]


def intitule(t):
    """Intitulé comparable d'une année à l'autre : majuscules, sans espaces (certains PDF espacent les lettres)."""
    return re.sub(r"\s+", "", t).upper()


def entrees(texte):
    """Liste (numéro, nature, référence, rubrique, titre, texte) des entrées d'une table annuelle (texte de
    `pdftotext -layout`)."""
    res, pile, tampon = [], {}, []
    lignes = texte.splitlines(keepends=True)
    for ligne in lignes:
        if "....." in ligne or re.fullmatch(r"\s*\d+ / \d+\s*", ligne):
            continue  # sommaire, numéros de page
        m = RUBRIQUE.match(ligne) or TITRE.match(ligne)
        if m and len(m.group(2)) < 160 and not REFERENCE.search(ligne):
            num = m.group(1)
            pile = {k: v for k, v in pile.items() if num.startswith(k + ".")} if "." in num else {}
            pile[num] = m.group(2)
            tampon = []
            continue
        tampon.append(ligne)
        bloc = norm(" ".join(tampon))
        r = REFERENCE.search(bloc)
        if r and pile:
            num = max(pile, key=len)
            chemin = " › ".join(norm(pile[k]) for k in sorted(pile, key=len))
            res.append((r.group(1), r.group(2), r.group(3), num, chemin, norm(bloc[: r.start()])))
            tampon = [bloc[r.end() :]]
    return res


def paragraphes(reference):
    """« , 18 octobre 2024, paragr. 7 à 12, JORF … » → « 7-12 » ; vide si la référence n'en donne pas."""
    m = re.search(r"(?:paragr\.|cons\.) ?(\d+)(?: (?:à|et) (\d+))?", reference)
    if not m:
        return ""
    return f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)


# Identité d'une rubrique d'une année à l'autre (explorations/correspondance_tables_cc.py) : intitulés sans accents,
# espaces ni ponctuation (certains PDF espacent les lettres), sans le titre de premier niveau, lu de façon irrégulière
TITRES_1 = (
    "NORMES CONSTITUTIONNELLES",
    "NORMES ORGANIQUES",
    "NORMES LÉGISLATIVES ET RÉGLEMENTAIRES",
    "DROITS ET LIBERTÉS",
    "ÉGALITÉ",
    "FINANCES PUBLIQUES",
    "DROIT INTERNATIONAL ET DROIT COMMUNAUTAIRE",
    "DROIT INTERNATIONAL ET DROIT DE L'UNION EUROPÉENNE",
    "ÉLECTIONS",
    "PRÉSIDENT DE LA RÉPUBLIQUE ET GOUVERNEMENT",
    "PARLEMENT",
    "CONSEIL CONSTITUTIONNEL ET CONTENTIEUX DES NORMES",
    "JURIDICTIONS ET AUTORITÉ JUDICIAIRE",
    "ORGANISATION DÉCENTRALISÉE DE LA RÉPUBLIQUE",
    "AUTORITÉS INDÉPENDANTES",
    "RÉSERVES D'INTERPRÉTATION",
)


def cle(t):
    """Intitulé comparable : sans accents, espaces ni ponctuation, en majuscules."""
    t = unicodedata.normalize("NFD", t)
    return re.sub(r"[^A-Z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)).upper())


NIVEAU_1 = {cle(t) for t in TITRES_1}


def niveaux(chemin):
    """Intitulés du chemin, sans le titre de premier niveau."""
    p = chemin.split(" › ")
    while p and cle(p[0]) in NIVEAU_1:
        p = p[1:]
    return p


def cle_rubrique(intitules):
    return " › ".join(cle(t) for t in intitules)
