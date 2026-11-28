"""Exploration jalon 2 (C3b) : lois censurées en QPC qui n'avaient pas été déférées au Conseil avant leur promulgation.

Usage : python3 -I explorations/c3b_lois.py data/raw/constit/merged data/collecte/SENAT_PROMULGUEES/promulguees.csv
        [data/raw/legifrance/resultats.csv]

Définition (`docs/jalon2/jalon2-definitions.md`, C3b) : parmi les lois dont au moins une disposition a été déclarée contraire
à la Constitution en QPC, part de celles qui n'avaient pas été déférées au Conseil avant leur promulgation.
- QPC retenues : décisions QPC depuis 2010 avec au moins une censure au fond (`axe_c_censures.censures`).
- Loi d'origine, mode « citée » : la phrase de saisine ou le premier paragraphe des motifs cite la loi, par son numéro
  ou par sa date. Quand le passage dit « dans sa rédaction résultant de la loi … », seules ces lois sont retenues ;
  sinon, toutes les lois citées dans ces passages.
- Mode « probable » : QPC « code seul », rattachées par l'historique de l'article (API Légifrance), lues dans le
  fichier de résultats de `legifrance_qpc.py` (aucune requête nouvelle). Ordonnances : catégorie à part.
- Déférée : la loi figure dans un élément LOI_DEF d'une décision DC (par son numéro ou par sa date de promulgation),
  ou la colonne « Décision du CC » de la liste du Sénat est remplie.
- Catégories : jamais déférée ; déférée, disposition non examinée ; déférée, puis censurée après un « changement des
  circonstances » (formule de la loi organique).
- Époque de la loi, pour lire le résultat : avant le Conseil (1959), avant la saisine par 60 députés ou 60 sénateurs
  (révision du 29 octobre 1974), puis jusqu'en 2009, et depuis 2010.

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
import c3a_lois as C

LOI_NUM = re.compile(r"\bloi (?:organique )?n° ?(\d{2,4})[-–](\d+)")
LOI_DATE = re.compile(r"\bloi (?:organique )?(?:n° ?\d{2,4}[-–]\d+ )?du (\d{1,2})(?:er)? (\w+) (\d{4})")
ORDONNANCE = re.compile(r"\bordonnance (?:n° ?[\d-]+ )?du \d|\bordonnance n°")
# « dans leur rédaction antérieure à l'ordonnance … » ne désigne pas l'ordonnance comme origine (2011-200)
ANTERIEURE = re.compile(r"rédactions? antérieures? à l'ordonnance n° ?[\d-]+")
REDACTION = re.compile(r"rédactions? (?:résultant|issues?) de (?:l'article \S+ de )?(?:la )?(.{0,160})")
# le Conseil constate le changement (« constitue un changement des circonstances justifiant le réexamen ») ; le
# simple rappel de la règle (« sauf changement des circonstances ») ou son absence ne comptent pas
CIRCONSTANCES = re.compile(r"changement des circonstances (?:de droit |de fait )?justifiant")
API_NUM = re.compile(r"(\d{2,4})[-–](\d+)")
API_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b|du (\d{1,2})(?:er)? (\w+) (\d{4})")


def num(annee, n):
    """Numéro canonique : « 85-677 » avant 2000, « 2009-1437 » ensuite (forme des LOI_DEF et du Sénat)."""
    return f"{annee[-2:] if len(annee) == 4 and annee < '2000' else annee}-{int(n)}"


def annee_num(n):
    a = n.split("-")[0]
    return int(a) if len(a) == 4 else 1900 + int(a)


def deferees(constit, senat_csv):
    """Numéros et dates des lois déférées en DC depuis 1959 (CONSTIT), plus les lois du Sénat avec une décision."""
    nums, dates = set(), set()
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        r = ET.parse(f).getroot()
        if (r.findtext(".//NATURE") or "").strip() != "DC":
            continue
        for loi in r.iter("LOI_DEF"):
            if loi.get("num"):
                nums.add(loi.get("num").strip())
            if loi.get("date") and not loi.get("date").startswith("2999"):
                dates.add(loi.get("date"))
    senat = {}
    with open(senat_csv, encoding="latin-1") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            n = r["Numéro de la loi"].strip()
            j, m, a = (r["Date de promulgation"] or "//").split("/")
            if n:
                senat[n] = {"date": f"{a}-{m}-{j}", "titre": r["Titre"], "cc": r["Décision du CC"]}
                if r["Décision du CC"]:
                    nums.add(n)
    return nums, dates, senat


def qpc_censurees(constit):
    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["nature"] == "QPC":
            d["texte"] = d["texte"].replace("&nbsp;", " ")
            if d["numero"] not in vus or len(d["texte"]) > len(vus[d["numero"]]["texte"]):
                vus[d["numero"]] = d
    return [d for _k, d in sorted(vus.items()) if any(m == "fond" for m, *_ in A.censures(d))]


VISA = re.compile(r"\bloi (?:organique )?n° ?(\d{2,4})[-–](\d+) du (\d{1,2})(?:er)? (\w+) (\d{4})")


def visees(texte):
    """{date : numéros} des lois que la décision désigne avec numéro et date (visas, motifs)."""
    res = collections.defaultdict(set)
    for m in VISA.finditer(texte):
        res[C.date_iso(m.group(3), m.group(4), m.group(5))].add(num(m.group(1), m.group(2)))
    return res


def lois_du_passage(p, senat_par_date, vis=None):
    """Lois citées dans un passage : numéros, puis dates, rattachées par la liste du Sénat quand une seule loi a cette
    date, sinon par les visas de la décision quand ils ne désignent qu'une loi à cette date (10/11/2026)."""
    vis = vis or {}
    res = set()
    for m in LOI_NUM.finditer(p):
        res.add(num(m.group(1), m.group(2)))
    for m in LOI_DATE.finditer(p):
        d = C.date_iso(m.group(1), m.group(2), m.group(3))
        if not d:
            continue
        c = senat_par_date.get(d, [])
        v = vis.get(d, set())
        res.add(c[0] if len(c) == 1 else next(iter(v)) if len(v) == 1 else f"loi du {d}")
    return res


def lois_citees(d, senat_par_date):
    p = C.passages(d)
    vis = visees(d["texte"])
    red = [m.group(1) for m in REDACTION.finditer(p) if m.group(1).startswith(("loi", "Loi"))]
    lois = set().union(*(lois_du_passage(x, senat_par_date, vis) for x in red)) if red else set()
    if not lois:
        lois = lois_du_passage(p, senat_par_date, vis)
    # une loi citée par sa date et par son numéro ne compte qu'une fois
    return {x for x in lois if not (x.startswith("loi du") and any(not y.startswith("loi du") for y in lois))}


def lois_probables(chemin):
    """{décision: (lois, ordonnance seule ?)} lus dans resultats.csv de legifrance_qpc.py."""
    res = collections.defaultdict(lambda: [set(), False])
    if not chemin or not os.path.exists(chemin):
        return res
    with open(chemin, encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            if r["etape"] != "résolu":
                continue
            if r["categorie"] in ("loi", "loi de codification"):
                m = API_NUM.search(r["texte"])
                if m:
                    res[r["decision"]][0].add(num(m.group(1), m.group(2)))
                else:
                    dm = API_DATE.search(r["texte"])
                    if dm and dm.group(1):
                        res[r["decision"]][0].add(f"loi du {dm.group(1)}-{dm.group(2)}-{dm.group(3)}")
            elif r["categorie"] == "ordonnance":
                res[r["decision"]][1] = True
    return res


def date_loi(loi, senat):
    if loi.startswith("loi du "):
        return loi[7:]
    return senat.get(loi, {}).get("date") or f"{annee_num(loi)}-??-??"


def epoque(date):
    a = date[:10]
    if a < "1959-03-05":
        return "1. avant le Conseil (1959)"
    if a < "1974-10-29":
        return "2. 1959-1974 (avant la saisine par 60 parlementaires)"
    if a < "2010-01-01":
        return "3. 1974-2009"
    return "4. depuis 2010"


def main(constit, senat_csv, resultats=None):
    nums, dates, senat = deferees(constit, senat_csv)
    par_date = collections.defaultdict(list)
    for n, v in senat.items():
        par_date[v["date"]].append(n)
    probables = lois_probables(resultats)
    decs = qpc_censurees(constit)
    print(f"QPC avec une censure au fond depuis 2010 : {len(decs)}")

    lois = {}  # loi -> {mode, decisions, circonstances}
    sans, ordonnances = [], []
    for d in decs:
        citees = lois_citees(d, par_date)
        mode = "citée"
        if not citees:
            pl, ordo = probables.get(d["numero"], (set(), False))
            citees, mode = pl, "probable"
            if not citees:
                (ordonnances if ordo or ORDONNANCE.search(ANTERIEURE.sub("", C.passages(d))) else sans).append(
                    d["numero"]
                )
                continue
        circ = bool(CIRCONSTANCES.search(d["texte"]))
        for loi in citees:
            e = lois.setdefault(loi, {"mode": mode, "decisions": [], "circ": False})
            if mode == "citée":
                e["mode"] = "citée"
            e["decisions"].append(d["numero"])
            e["circ"] |= circ

    def categorie(loi, e):
        # la date ne sert qu'aux lois sans numéro : deux lois promulguées le même jour ne sont pas confondues (10/11/2026)
        deferee = loi in nums or (loi.startswith("loi du") and date_loi(loi, senat) in dates)
        if not deferee:
            return "jamais déférée"
        return "déférée, puis changement des circonstances" if e["circ"] else "déférée, disposition non examinée"

    print(f"Sans loi (ni citée ni rattachée) : {len(sans)} ; ordonnance seulement : {len(ordonnances)}")
    for titre, filtre in (
        ("Ratio principal (lois citées)", {"citée"}),
        ("Second chiffre (+ probables)", {"citée", "probable"}),
    ):
        sel = {k: v for k, v in lois.items() if v["mode"] in filtre}
        cat = collections.Counter(categorie(k, v) for k, v in sel.items())
        jam = cat["jamais déférée"]
        print(f"\n{titre} : {len(sel)} lois ; jamais déférées {jam} ({100 * jam / len(sel):.1f} %)")
        for c, n in cat.most_common():
            print(f"  {c:45} {n:4}")
        par_ep = collections.defaultdict(collections.Counter)
        for k, v in sel.items():
            par_ep[epoque(date_loi(k, senat))][categorie(k, v)] += 1
        print("  par époque de la loi : jamais déférées / total")
        for ep in sorted(par_ep):
            c = par_ep[ep]
            t = sum(c.values())
            print(f"    {ep:55} {c['jamais déférée']:4} / {t:4}  ({100 * c['jamais déférée'] / t:.0f} %)")

    print("\nDéférées puis changement des circonstances :")
    for k, v in sorted(lois.items()):
        if categorie(k, v).endswith("circonstances"):
            print(f"  {k:14} {date_loi(k, senat)}  {', '.join(v['decisions'])}")
    print("\nDates de loi non rattachées à un numéro :", sorted(k for k in lois if k.startswith("loi du")))


if __name__ == "__main__":
    main(*sys.argv[1:4])
