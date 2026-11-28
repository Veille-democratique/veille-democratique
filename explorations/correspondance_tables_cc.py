"""Exploration jalon 2 (C1) : familles des censures d'après les tables analytiques et la table de correspondance.

Usage : python3 -I explorations/correspondance_tables_cc.py data/raw/tables_cc data/raw/constit/merged

Lit `backend/donnees/referentiels/correspondance_tables_cc.csv`, classe chaque censure au fond rattachée aux tables
(`tables_cc.py`), compte les rubriques non couvertes et les censures relevant de deux familles de droits
différentes, puis compare aux deux échantillons étiquetés par l'agent.

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import os
import random
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A
import tables_cc as T

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def charger(fichier):
    regles = []
    with open(fichier, encoding="utf-8") as fh:
        for ligne in csv.DictReader((x for x in fh if not x.startswith("#")), delimiter=";"):
            regles.append(([cle(s) for s in ligne["chemin"].split("›")], ligne["famille"].strip()))
    return regles


def debut(intitule, s):
    """L'intitulé des tables commence par celui du fichier, ou l'inverse quand les tables l'ont coupé."""
    return intitule.startswith(s) or (len(intitule) >= 20 and s.startswith(intitule))


def famille(chemin, regles):
    """Famille de la rubrique (« 1 » à « 6 », « article », « ignorée ») et précision, ou (None, 0)."""
    p = [cle(s) for s in chemin.split(" › ")]
    while p and p[0] in NIVEAU_1:
        p = p[1:]
    meilleure, score = None, (0, 0)
    for segs, fam in regles:
        if len(segs) <= len(p) and all(debut(p[i], s) for i, s in enumerate(segs)):
            sc = (len(segs), sum(map(len, segs)))
            if sc > score:
                meilleure, score = fam, sc
    return meilleure, score[0]


def principale(familles):
    """Famille principale parmi les familles des rubriques : un droit (1 à 5) l'emporte sur la famille 6."""
    droits = sorted({f for f in familles if f in "12345"})
    if len(droits) == 1:
        return droits[0], "un droit"
    if len(droits) > 1:
        return None, "plusieurs droits"
    if "6" in familles:
        return "6", "organisation"
    return None, "aucune famille"


def principale_departagee(familles, regle):
    """Famille principale et cas, avec les règles décidées par le porteur le 08/11/2026 :
    - deux droits de familles différentes : la famille de la règle de lecture (dernière norme nommée dans la
      conclusion) si elle est parmi celles des tables ; à défaut, la première dans l'ordre 1 à 5 (« départage
      par défaut ») ;
    - aucune famille dans les tables (rubriques toutes ignorées) : la famille de la règle de lecture."""
    p, cas = principale(familles)
    if cas == "plusieurs droits":
        if regle in familles:
            return regle, "plusieurs droits, départage par les règles"
        return min(f for f in familles if f in "12345"), "plusieurs droits, départage par défaut"
    if cas == "aucune famille":
        return regle, "aucune famille, règles de lecture"
    return p, cas


def classer(tables, constit):
    """Censures au fond de 2010-2024 rattachées aux tables, avec leur famille principale selon les tables."""
    regles = charger(os.path.join(RACINE, "backend/donnees/referentiels/correspondance_tables_cc.csv"))
    toutes = []
    for f in sorted(glob.glob(f"{tables}/*.txt")):
        toutes += T.entrees(f)
    par_dec = collections.defaultdict(list)
    for e in toutes:
        par_dec[(e[1], e[0])].append(e)
    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["date"] < "2025-01-01":
            k = (d["nature"], d["numero"])
            if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
                vus[k] = d
    res = []
    for (nature, numero), d in sorted(vus.items()):
        if nature == "DC" and d["nq"] not in ("DC03", "DC04", ""):
            continue
        for motif, _, extrait, regle in A.censures(d):
            if motif != "fond":
                continue
            tr = T.rattacher(extrait, par_dec.get((nature, numero), []))
            if not tr:
                continue
            r0 = str(regle[0] if isinstance(regle, tuple) else regle)
            fams, non_couvertes = set(), []
            for e in tr:
                fam, _ = famille(e[4], regles)
                if fam is None:
                    non_couvertes.append(e[4][:110])
                elif fam == "article":
                    fams.add(r0)
                elif fam != "ignorée":
                    fams.add(fam)
            p, cas = principale_departagee(fams, r0)
            res.append(
                {
                    "nature": nature,
                    "numero": numero,
                    "date": d["date"],
                    "extrait": extrait,
                    "tables": p,
                    "familles_tables": sorted(fams),
                    "cas": cas,
                    "rubriques": sorted({e[4][:90] for e in tr}),
                    "non_couvertes": non_couvertes,
                }
            )
    return res


def tirage(classees, graine=2028, n=100):
    """Troisième échantillon (08/11/2026) : n censures tirées hors de celles déjà vues par l'agent
    (`docs/sources/axe_c_censures_deja_vues.csv` : deux premiers échantillons et échantillons de travail)."""
    with open(os.path.join(RACINE, "docs/sources/axe_c_censures_deja_vues.csv"), encoding="utf-8") as fh:
        deja = {(r["nature"], r["numero"], r["fin_de_l_extrait_150"]) for r in csv.DictReader(fh)}
    candidates = [c for c in classees if (c["nature"], c["numero"], c["extrait"][-150:]) not in deja]
    random.seed(graine)
    return random.sample(candidates, n)


def main(tables, constit):
    classees = classer(tables, constit)
    stats = collections.Counter(c["cas"] for c in classees)
    print(f"  {'censures rattachées':45} {len(classees)}")
    for k, v in stats.most_common():
        print(f"  {k:45} {v}")
    non_couvertes = collections.Counter(x for c in classees for x in c["non_couvertes"])
    print("\nRubriques non couvertes :")
    for k, v in non_couvertes.most_common():
        print(f"  {v} {k}")
    print("\nCensures relevant de plusieurs familles de droits :")
    for c in classees:
        if c["cas"].startswith("plusieurs droits"):
            print(" ", c["nature"], c["numero"], c["familles_tables"], "→", c["tables"], f"({c['cas']})")
    comparer(
        {
            (c["nature"], c["numero"], c["extrait"]): (c["tables"], set(c["familles_tables"]), c["cas"])
            for c in classees
        }
    )
    mesurer_v3(classees)


def mesurer_v3(classees):
    """Refait le tirage du troisième échantillon et la mesure (famille principale des tables / étiquette de l'agent)."""
    ech = tirage(classees)
    with open(os.path.join(RACINE, "docs/sources/axe_c_echantillon_c1_v3.csv"), encoding="utf-8") as fh:
        lignes = list(csv.DictReader(fh))
    identique = [(o["nature"], o["numero"], o["extrait"][-300:]) for o in ech] == [
        (r["nature"], r["numero"], r["fin_de_l_extrait"]) for r in lignes
    ]
    # le tirage dépend de la liste des censures : quand le repérage est corrigé (10/11/2026), les censures du fichier
    # sont retrouvées par leur décision et la fin de leur extrait, pour garder la mesure reproductible
    index = {(o["nature"], o["numero"], o["extrait"][-300:]): o for o in classees}
    c = collections.Counter()
    for r in lignes:
        o = index.get((r["nature"], r["numero"], r["fin_de_l_extrait"]))
        if o is None:
            c["censure du fichier plus retrouvée"] += 1
            continue
        etiq = r["etiquette_agent"].split()
        if etiq in (["X"], ["?"]):
            c[f"agent : {etiq[0]}"] += 1
            continue
        c["évaluables"] += 1
        c["principale identique"] += o["tables"] == etiq[0]
        c["appartenance à H identique"] += (o["tables"] in "1235") == (etiq[0] in "1235")
    print(
        f"\naxe_c_echantillon_c1_v3.csv (graine 2028) : tirage refait identique au fichier : {identique}"
    )
    for k, v in c.items():
        print(f"  {k:50} {v}")


def comparer(res):
    """Accord entre la famille principale des tables et l'étiquette de l'agent sur les deux échantillons."""
    for f in ("axe_c_echantillon_c1.csv", "axe_c_echantillon_c1_v2.csv"):
        c, desaccords = collections.Counter(), []
        with open(os.path.join(RACINE, "docs/sources", f), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                etiq = r["etiquette_agent"].split()
                trouve = [
                    v
                    for (n, num, ex), v in res.items()
                    if n == r["nature"] and num == r["numero"] and ex.endswith(r["fin_de_l_extrait"][-200:])
                ]
                if not trouve:
                    c["hors tables (2025-2026 ou non rattachée)"] += 1
                    continue
                p, fams, cas = trouve[0]
                if etiq in (["X"], ["?"]):
                    c[f"agent : {etiq[0]}"] += 1
                elif p is None:
                    c[f"tables : {cas}"] += 1
                    desaccords.append((r["n"], r["nature"], r["numero"], etiq, sorted(fams), cas))
                elif p in etiq:
                    c["accord (principale des tables dans l'étiquette)"] += 1
                    if p != etiq[0]:
                        c["  dont principale différente de la 1re étiquette"] += 1
                else:
                    c["désaccord"] += 1
                    desaccords.append((r["n"], r["nature"], r["numero"], etiq, sorted(fams), cas))
        print(f"\n{f}")
        for k, v in c.items():
            print(f"  {k:50} {v}")
        for x in desaccords:
            print("   ", x)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
