"""Exploration jalon 2 (C1) : tables analytiques du Conseil constitutionnel et rattachement aux censures.

Usage : python3 -I explorations/tables_cc.py data/raw/tables_cc data/raw/constit/merged

Les tables (PDF annuels, conseil-constitutionnel.fr, converties par `pdftotext -layout` en .txt) rangent chaque
passage d'une décision sous une rubrique du plan de classement et le terminent par sa référence :
« (2024-1108 QPC, 18 octobre 2024, paragr. 7 à 12, JORF …) ». Le script découpe les entrées, puis cherche, pour
chaque censure au fond repérée par `axe_c_censures.py`, les entrées de la même décision dont le texte contient la
fin du raisonnement (texte identique) : la ou les rubriques du Conseil pour cette censure.

Script d'exploration, pas du code de production.
"""

import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A

RUBRIQUE = re.compile(r"^\s+(\d+(?:\.\d+)+)\s+(\S.*?)\s*$")
TITRE = re.compile(r"^\s*(\d{1,2})\s{2,}([A-ZÀÂÇÉÈÊÎÔÙÛ][A-ZÀÂÇÉÈÊÎÔÙÛ0-9' ,()-]{3,})\s*$")
REFERENCE = re.compile(r"\((\d{4}-\d+(?:/\d+)*(?: et autres)?) (QPC|DC|LP|L|AN|SEN|ELEC|LOM|FNR|PDR|ORGA|REF|D|I|AR16|RIP)\b([^()]*)\)")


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
    return bool(CONFORMITE.search(fin)) and not re.search(r"\b(?:non conforme|contraires? à la Constitution|Censure)\b", fin)


def rattacher(extrait, entrees_decision):
    """Entrées des tables qui reprennent la censure : texte voisin (suites de 6 mots), hors conclusions de conformité."""
    return [
        e
        for e in entrees_decision
        if max(ressemblance(extrait, e[5]), ressemblance(e[5], extrait)) >= 0.5 and not conclut_conformite(e[5])
    ]


def intitule(t):
    """Intitulé comparable d'une année à l'autre : majuscules, sans espaces (certains PDF espacent les lettres)."""
    return re.sub(r"\s+", "", t).upper()


def entrees(fichier):
    """Liste (numéro, nature, référence, rubrique, titre, texte) des entrées d'une table annuelle."""
    res, pile, tampon = [], {}, []
    with open(fichier, encoding="utf-8", errors="replace") as fh:
        lignes = fh.readlines()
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


def main(tables, constit):
    toutes = []
    for f in sorted(glob.glob(f"{tables}/*.txt")):
        toutes += entrees(f)
    par_dec = collections.defaultdict(list)
    for e in toutes:
        par_dec[(e[1], e[0])].append(e)
    print(f"{len(toutes)} entrées, {len(par_dec)} décisions DC/QPC et autres")

    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["date"] < "2025-01-01":
            k = (d["nature"], d["numero"])
            if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
                vus[k] = d
    stats = collections.Counter()
    exemples = []
    for (nature, numero), d in sorted(vus.items()):
        if nature == "DC" and d["nq"] not in ("DC03", "DC04", ""):
            continue
        for motif, _, extrait, principale in A.censures(d):
            if motif != "fond":
                continue
            stats["censures au fond"] += 1
            es = par_dec.get((nature, numero), [])
            if es:
                stats["décision présente dans les tables"] += 1
            trouvees = rattacher(extrait, es)
            if trouvees:
                stats["texte retrouvé dans une entrée"] += 1
                rub = {e[3] for e in trouvees}
                stats[f"rubriques par censure : {min(len(rub), 4)}"] += 1
                if len(exemples) < 12:
                    exemples.append((numero, nature, principale, sorted({(e[3], e[4]) for e in trouvees})))
    for k, v in stats.items():
        print(f"  {k:40} {v}")
    for ex in exemples:
        print(ex)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
