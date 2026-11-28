"""Mesure de la correction du repérage des censures du 11/11/2026 (docs/sources/censures_reperage.md).

Usage : python3 -I explorations/censures_reperage_mesure.py data/raw/constit/merged [--tirage GRAINE N]

Compare les règles du 10/11/2026 (lues dans Git, commit 5896734) à celles d'`axe_c_censures.py` :
- pour chaque censure lue de `docs/sources/censures_reperage_lus.csv` repérée par l'ancienne règle (rangs
  « 2026-11-10 »), dit si la nouvelle la garde et la confronte au verdict de lecture ;
- sur tout le corpus (lois ordinaires et organiques, QPC, depuis 2010), compte les censures par motif avec les deux
  règles et liste celles que la nouvelle écarte (à relire toutes) ;
- avec --tirage, tire un échantillon neuf parmi les censures de la nouvelle règle, à lire en entier.

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import importlib.util
import os
import random
import subprocess
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
LUS = os.path.join(ICI, "..", "docs", "sources", "censures_reperage_lus.csv")
COMMIT_AVANT = "5896734"


def charger(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(base, tirage=None):
    nouveau = charger("nouveau", os.path.join(ICI, "axe_c_censures.py"))
    source = subprocess.run(
        ["git", "-C", ICI, "show", f"{COMMIT_AVANT}:explorations/axe_c_censures.py"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(source)
    ancien = charger("ancien", f.name)
    os.unlink(f.name)
    decs = {}
    for fichier in glob.glob(f"{base}/**/*.xml", recursive=True):
        if d := nouveau.lire(fichier):
            k = (d["nature"], d["numero"])
            if k not in decs or len(d["texte"]) > len(decs[k]["texte"]):
                decs[k] = d

    print("== Censures lues (verdict, gardée ou écartée par la nouvelle règle)")
    tab, erreurs = collections.Counter(), []
    with open(LUS) as f:
        lus = list(csv.DictReader(f, delimiter=";"))
    for lu in lus:
        if lu["rangs_selon_regles"] != "2026-11-10":
            continue
        d = decs[(lu["nature"], lu["decision"])]
        seg = ancien.censures(d, longueur=None)[int(lu["rang"]) - 1][2]
        garde = any(c[2] == seg for c in nouveau.censures(d, longueur=None))
        tab[(lu["lot"], lu["verdict"], "gardée" if garde else "écartée")] += 1
        if garde != (lu["verdict"] == "censure"):
            erreurs.append(
                f"  erreur : {lu['lot']} {lu['nature']} {lu['decision']} rang {lu['rang']} ({lu['verdict']})"
            )
    for k in sorted(tab):
        print(f"  {' / '.join(k):40} {tab[k]}")
    print("\n".join(erreurs))

    print("\n== Corpus entier")
    cpt, ecartees, toutes = collections.Counter(), [], []
    for k in sorted(decs):
        d = decs[k]
        if d["nature"] == "DC" and d["nq"] not in ("DC03", "DC04", ""):
            continue
        a, n = ancien.censures(d, longueur=None), nouveau.censures(d, longueur=None)
        segs = {c[2] for c in n}
        cpt.update(("2026-11-10", c[0]) for c in a)
        cpt.update(("2026-11-11", c[0]) for c in n)
        ecartees += [(k, i, c) for i, c in enumerate(a, 1) if c[2] not in segs]
        toutes += [(k, i, c) for i, c in enumerate(n, 1)]
    for k in sorted(cpt):
        print(f"  règles du {k[0]}, {k[1]:24} {cpt[k]}")
    print(f"  écartées par la nouvelle règle : {len(ecartees)}")
    for k, i, c in ecartees:
        print(f"    {k[0]} {k[1]} rang {i} [{c[0]}] …{c[2][-160:]}")

    if tirage:
        graine, n = tirage
        print(f"\n== Échantillon neuf : graine {graine}, {n} censures sur {len(toutes)}")
        for j, (k, i, c) in enumerate(random.Random(graine).sample(toutes, n), 1):
            print(f"##### {j} {k[0]} {k[1]} rang {i} [{c[0]}]\n…{c[2][-480:]}\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    t = None
    if "--tirage" in a:
        i = a.index("--tirage")
        t = (int(a[i + 1]), int(a[i + 2]))
    main(a[0], t)
