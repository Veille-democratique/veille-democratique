"""Exploration : décisions DC du Conseil constitutionnel (fonds CONSTIT, DILA).

Usage : python3 explorations/constit_decisions_dc.py data/raw/constit/merged [--depuis 2017-06-21] [--detail]
Le répertoire attendu est le stock global DILA fusionné avec les archives incrémentales.

Script d'exploration (tâche 4 d'AVANCEMENT.md), pas du code de production.
"""
import collections
import glob
import re
import sys
import xml.etree.ElementTree as ET

CHAMPS = ["ID", "NATURE", "TITRE", "DATE_DEC", "NUMERO", "SOLUTION", "NATURE_QUALIFIEE", "ECLI", "TITRE_JO"]


def lire(f):
    racine = ET.parse(f).getroot()
    d = {c: (racine.findtext(f".//{c}") or "").strip() for c in CHAMPS}
    loi = racine.find(".//LOI_DEF")
    d["LOI_DEF"] = dict(loi.attrib, titre=(loi.text or "").strip()) if loi is not None else None
    return d


def main(base, depuis=None, detail=False):
    decisions = [lire(f) for f in glob.glob(f"{base}/**/*.xml", recursive=True)]
    print(f"{len(decisions)} décisions ; natures : {dict(collections.Counter(d['NATURE'] for d in decisions).most_common())}")
    dc = [d for d in decisions if d["NATURE"] == "DC" and (not depuis or d["DATE_DEC"] >= depuis)]
    print(f"Décisions DC{' depuis ' + depuis if depuis else ''} : {len(dc)}, "
          f"de {min(d['DATE_DEC'] for d in dc)} à {max(d['DATE_DEC'] for d in dc)}")
    print("SOLUTION :")
    for k, v in collections.Counter(d["SOLUTION"] for d in dc).most_common():
        print(f"  {v:5} {k!r}")
    print("NATURE_QUALIFIEE :")
    for k, v in collections.Counter(d["NATURE_QUALIFIEE"] for d in dc).most_common():
        ex = next(d for d in dc if d["NATURE_QUALIFIEE"] == k)
        print(f"  {v:5} {k!r}  ex. {ex['NUMERO']} {ex['TITRE'][:70]}")
    print(f"Avec LOI_DEF : {sum(1 for d in dc if d['LOI_DEF'])} ; avec ECLI : {sum(1 for d in dc if d['ECLI'])}")
    ids = collections.Counter(d["NUMERO"] for d in dc)
    print(f"Numéros en double : {[k for k, v in ids.items() if v > 1][:10]}")
    print("Par année :", dict(sorted(collections.Counter(d["DATE_DEC"][:4] for d in dc).items())))
    if detail:
        for d in sorted(dc, key=lambda x: x["DATE_DEC"]):
            print(d["DATE_DEC"], d["NUMERO"], d["NATURE_QUALIFIEE"], d["SOLUTION"], "|", d["TITRE"][:80])


if __name__ == "__main__":
    args = sys.argv[1:]
    depuis = args[args.index("--depuis") + 1] if "--depuis" in args else None
    main(args[0], depuis, "--detail" in args)
