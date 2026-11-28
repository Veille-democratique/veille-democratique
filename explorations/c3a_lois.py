"""Exploration jalon 2 (C3a) : lois promulguées depuis 2010 jamais examinées par le Conseil constitutionnel.

Usage : python3 -I explorations/c3a_lois.py data/raw/constit/merged data/collecte/SENAT_PROMULGUEES/promulguees.csv

Définition (`docs/jalon2/jalon2-definitions.md`, C3a) : part des lois ordinaires promulguées dont aucune disposition n'a été
examinée par le Conseil, ni en DC ni en QPC, à la date du calcul.
- Dénominateur : liste des lois promulguées du Sénat, depuis le 01/01/2010, hors lois organiques, lois
  constitutionnelles et lois autorisant un traité (repérées par le titre).
- Examinée en DC : la loi est déférée (élément LOI_DEF des décisions DC de CONSTIT), contrôle croisé avec la colonne
  « Décision du CC » du Sénat.
- Examinée en QPC : la phrase de saisine ou le premier paragraphe des motifs cite la loi, par son numéro (« loi n° … »)
  ou par sa date (« loi du … », rattachée à la liste du Sénat par la date de promulgation, puis par le titre quand
  plusieurs lois ont été promulguées le même jour).
- Les QPC qui ne citent qu'un article de code, sans la loi qui lui a donné sa rédaction, ne désignent aucune loi :
  elles sont comptées à part (borne d'incertitude), sans appel à l'API Légifrance.

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A

DEBUT = "2010-01-01"
MOIS = [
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
# Traités : « autorisant la ratification… », et titres abrégés du Sénat (« Accord France-Allemagne… », « approbation de
# l'avenant… », « autorisant l'accession… ») repérés au contrôle par échantillon du 10/11/2026 ; une loi qui ratifie
# une ordonnance n'est pas un traité
TRAITE = re.compile(
    r"autorisant (?:la |l')?(?:ratification|approbation|adhésion|adhesion|accession)"
    r"|^projet de loi (?:portant )?(?:approbation (?:de |du |d')|accords? |convention |protocole |avenant |traité )",
    re.IGNORECASE,
)
# Saisine (mêmes bornes que legifrance_qpc.py)
DEB = re.compile(r"relatives? à la conformité|portant sur la conformité")
FIN = re.compile(
    r"Au vu des textes|Vu la Constitution|enregistrée? au secrétariat|LE CONSEIL CONSTITUTIONNEL,|"
    r"Le Conseil constitutionnel,? au vu"
)
PREMIER_MOTIF = re.compile(
    r"(?:Conseil constitutionnel est (?:donc )?saisi|question (?:prioritaire de constitutionnalité )?porte (?:donc )?"
    r"sur|doit être considérée comme portant sur)(.{0,700}?)(?:\.\s+(?=\d+\.\s|[A-ZÀ-Ý][a-zà-ÿ])|;)"
)  # fin de phrase : point suivi d'un numéro de paragraphe ou d'une majuscule, et non « L. 4424-9 » (10/11/2026)
LOI_NUM = re.compile(r"\bloi n° ?(\d{4}[-–]\d+)")
LOI_DATE = re.compile(r"\bloi (?!organique)(?:n° ?\d{2,4}[-–]\d+ )?du (\d{1,2})(?:er)? (\w+) (\d{4})((?:\s+\S+){0,8})")
CODE = re.compile(r"\bdu code\b|\bcode (?:de|du|des|général)\b|\blivre des procédures fiscales\b")
VIDES = {
    "de",
    "la",
    "le",
    "les",
    "des",
    "du",
    "d",
    "l",
    "et",
    "à",
    "au",
    "aux",
    "en",
    "pour",
    "relative",
    "relatif",
    "portant",
    "loi",
}


def date_iso(j, m, a):
    m = m.lower()
    return f"{a}-{MOIS.index(m) + 1:02d}-{int(j):02d}" if m in MOIS else None


def lois_senat(chemin):
    """Lois promulguées depuis 2010 : {numéro: {date, titre, type, cc, perimetre}}."""
    res = {}
    with open(chemin, encoding="latin-1") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            j, m, a = (r["Date de promulgation"] or "//").split("/")
            date = f"{a}-{m}-{j}"
            if date < DEBUT or not r["Numéro de la loi"]:
                continue
            t = r["Type de dossier"]
            hors = (
                "organique"
                if "organique" in t
                else "constitutionnelle"
                if "constitutionnelle" in t
                else "traité"
                if TRAITE.search(r["Titre"])
                else ""
            )
            res[r["Numéro de la loi"].strip()] = {
                "date": date,
                "titre": r["Titre"],
                "type": t,
                "cc": r["Décision du CC"],
                "hors": hors,
            }
    return res


def mots(t):
    return {w for w in re.findall(r"[a-zà-ÿ]{3,}", t.lower()) if w not in VIDES}


def decisions(constit):
    """DC : numéros des lois déférées ; QPC : décisions (texte le plus long par numéro)."""
    deferees, qpc = {}, {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        r = ET.parse(f).getroot()
        nature, date = ((r.findtext(".//NATURE") or "").strip(), (r.findtext(".//DATE_DEC") or "").strip())
        if date < DEBUT:
            continue
        if nature == "DC":
            for loi in r.iter("LOI_DEF"):
                if loi.get("num"):
                    deferees.setdefault(loi.get("num").strip(), (r.findtext(".//NUMERO") or "").strip())
        elif nature == "QPC":
            d = A.lire(f)
            if d:
                d["texte"] = d["texte"].replace("&nbsp;", " ")
                if d["numero"] not in qpc or len(d["texte"]) > len(qpc[d["numero"]]["texte"]):
                    qpc[d["numero"]] = d
    return deferees, qpc


def passages(d):
    """Phrase de saisine et premier paragraphe des motifs, où la décision désigne les dispositions examinées."""
    t = d["texte"]
    m = DEB.search(t)
    s = ""
    if m:
        f = FIN.search(t, m.end())
        s = t[m.end() : f.start() if f else m.end() + 1500]
    # trois premières occurrences : la première est souvent la phrase type « doit être considérée comme portant sur
    # les dispositions applicables au litige », suivie de « Dès lors, le Conseil constitutionnel est saisi de … »
    # (correction du 10/11/2026, cas 2024-1104)
    motifs = [m.group(1) for _i, m in zip(range(3), PREMIER_MOTIF.finditer(t))]
    return s + " " + " ".join(motifs)


def lois_citees(texte, senat, par_date, entier=""):
    """(numéros rattachés, nombre de dates ambiguës ou hors liste) ; seules les lois depuis 2010 comptent.
    `entier` : texte complet de la décision ; quand plusieurs lois ont la même date, celle que les visas désignent
    (« la loi n° … du <date> ») est retenue si elle est seule (correction du 10/11/2026, cas 2016-597)."""
    res, ambigues = set(), 0
    visees = collections.defaultdict(set)
    for m in re.finditer(r"\bloi n° ?(\d{4}[-–]\d+) du (\d{1,2})(?:er)? (\w+) (\d{4})", entier):
        visees[date_iso(m.group(2), m.group(3), m.group(4))].add(m.group(1).replace("–", "-"))
    for m in LOI_NUM.finditer(texte):
        res.add(m.group(1).replace("–", "-"))
    for m in LOI_DATE.finditer(texte):
        d = date_iso(m.group(1), m.group(2), m.group(3))
        if not d or d < DEBUT:
            continue
        candidats = par_date.get(d, [])
        if len(candidats) == 1:
            res.add(candidats[0])
        elif len(candidats) > 1:
            suite = mots(m.group(4))
            score = sorted(((len(suite & mots(senat[n]["titre"])), n) for n in candidats), reverse=True)
            if score[0][0] >= 2 and score[0][0] > score[1][0]:
                res.add(score[0][1])
            elif len(visees.get(d, ())) == 1 and next(iter(visees[d])) in candidats:
                res.add(next(iter(visees[d])))
            else:
                ambigues += 1
        else:
            ambigues += 1
    return res, ambigues


def main(constit, chemin_senat):
    senat = lois_senat(chemin_senat)
    par_date = collections.defaultdict(list)
    for n, v in senat.items():
        par_date[v["date"]].append(n)
    deferees, qpc = decisions(constit)

    print(f"Lois promulguées depuis 2010 (Sénat) : {len(senat)}")
    print("  hors périmètre :", dict(collections.Counter(v["hors"] for v in senat.values() if v["hors"])))
    perimetre = {n: v for n, v in senat.items() if not v["hors"]}
    print(f"  dans le périmètre (lois ordinaires) : {len(perimetre)}")

    # Contrôle croisé DC : CONSTIT et colonne « Décision du CC » du Sénat
    dc_cc = {n for n in perimetre if n in deferees}
    dc_sen = {n for n, v in perimetre.items() if v["cc"]}
    print(f"\nDéférées (DC) : CONSTIT {len(dc_cc)}, Sénat {len(dc_sen)}, les deux {len(dc_cc & dc_sen)}")
    print("  CONSTIT seul :", sorted(dc_cc - dc_sen)[:15], "| Sénat seul :", sorted(dc_sen - dc_cc)[:15])

    # QPC
    examinees_qpc = collections.defaultdict(set)
    sans_loi, ambigues_total = [], 0
    for k, d in sorted(qpc.items()):
        p = passages(d)
        lois, amb = lois_citees(p, senat, par_date, d["texte"])
        ambigues_total += amb
        for n in lois:
            examinees_qpc[n].add(k)
        if not lois and not LOI_DATE.search(p) and not re.search(r"\bloi n°", p) and CODE.search(p):
            sans_loi.append(k)
    print(f"\nQPC depuis 2010 : {len(qpc)}")
    print(
        f"  citant au moins une loi du périmètre : {sum(1 for k in qpc if any(k in v for n, v in examinees_qpc.items() if n in perimetre))}"
    )
    print(f"  ne citant qu'un article de code (aucune loi désignée) : {len(sans_loi)}")
    print(f"  dates de loi non rattachées (ambiguës ou hors liste, depuis 2010) : {ambigues_total}")
    qpc_seul = {n for n in perimetre if n in examinees_qpc and n not in dc_cc and n not in dc_sen}
    print(f"  lois du périmètre examinées en QPC sans avoir été déférées : {len(qpc_seul)}")

    # C3a par année de promulgation
    examinee = {n for n in perimetre if n in dc_cc or n in dc_sen or n in examinees_qpc}
    print("\nC3a provisoire par année de promulgation (jamais examinées / lois du périmètre)")
    print(f"  {'année':6} {'lois':>5} {'DC':>4} {'QPC seule':>9} {'jamais':>7} {'part':>6}")
    par_an = collections.defaultdict(list)
    for n, v in perimetre.items():
        par_an[v["date"][:4]].append(n)
    tot = collections.Counter()
    for a in sorted(par_an):
        ns = par_an[a]
        dc = sum(1 for n in ns if n in dc_cc or n in dc_sen)
        q = sum(1 for n in ns if n in qpc_seul)
        j = sum(1 for n in ns if n not in examinee)
        tot.update(lois=len(ns), dc=dc, q=q, j=j)
        print(f"  {a:6} {len(ns):5} {dc:4} {q:9} {j:7} {100 * j / len(ns):5.1f} %")
    print(
        f"  {'total':6} {tot['lois']:5} {tot['dc']:4} {tot['q']:9} {tot['j']:7} {100 * tot['j'] / tot['lois']:5.1f} %"
    )
    print("\nPar type de dossier (jamais examinées / lois) :")
    for t, c in collections.Counter(v["type"] for v in perimetre.values()).most_common():
        j = sum(1 for n, v in perimetre.items() if v["type"] == t and n not in examinee)
        print(f"  {t:60} {j:4} / {c}")
    return perimetre, examinee, sans_loi, qpc


def date_texte(iso):
    a, m, j = iso.split("-")
    return f"{'1er' if j == '01' else int(j)} {MOIS[int(m) - 1]} {a}"


def echantillon(constit, chemin_senat, n=20, graine=2035):
    """Contrôle (10/11/2026) : n lois « jamais examinées » tirées au sort, cherchées dans le texte intégral de toutes
    les décisions DC et QPC depuis 2010 (numéro, ou date de promulgation après « loi »)."""
    import random

    perimetre, examinee, _sans, qpc = main(constit, chemin_senat)
    textes = dict(qpc)
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["nature"] == "DC":
            textes.setdefault(d["numero"] + " DC", d)
    jamais = sorted(k for k in perimetre if k not in examinee)
    tirage = random.Random(graine).sample(jamais, n)
    print(f"\nÉchantillon (graine {graine}) : {n} lois sur {len(jamais)} « jamais examinées »")
    for loi in sorted(tirage):
        v = perimetre[loi]
        motifs = [rf"n° ?{re.escape(loi)}\b(?! QPC| DC)"]  # pas le numéro d'enregistrement d'une décision
        # la date seule ne désigne la loi que si aucune autre loi n'a été promulguée le même jour
        if sum(1 for w in perimetre.values() if w["date"] == v["date"]) == 1:
            motifs.append(rf"\bloi du {re.escape(date_texte(v['date']))}")
        hits = []
        for k, d in sorted(textes.items()):
            t = d["texte"].replace("&nbsp;", " ")
            for rx in motifs:
                m = re.search(rx, t)
                if m:
                    hits.append((k, t[max(0, m.start() - 140) : m.end() + 60]))
                    break
        print(f"\n{loi} ({v['date']}, {v['type']}) {v['titre'][:100]}")
        for k, ctx in hits[:6]:
            print(f"   - {k}: …{ctx}…")
        if len(hits) > 6:
            print(f"   (+ {len(hits) - 6} autres)")


if __name__ == "__main__":
    if "--echantillon" in sys.argv:
        g = sys.argv[sys.argv.index("--graine") + 1] if "--graine" in sys.argv else 2035
        echantillon(sys.argv[1], sys.argv[2], graine=int(g))
    else:
        main(sys.argv[1], sys.argv[2])
