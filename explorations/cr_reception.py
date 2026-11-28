"""Jalon 5 : réception en séance (docs/jalon5/reception-en-seance.md, règle fixée le 26/11/2026).

Usage :
  python3 -I explorations/cr_reception.py base <dossier data/raw/an> <reception.json>
      Taux de base de chaque législature de l'Assemblée : 20 000 mots tirés au sort parmi tous les mots de
      tous les paragraphes des comptes rendus (graine 2026112602), puis la règle d'attribution appliquée après
      chaque mot tiré. Écrit le nombre de mots tirés et le nombre suivi d'applaudissements, puis de
      protestations ou exclamations. Le fichier part avec l'envoi hebdomadaire ; le VPS calcule les indices
      (backend/listes/reception.py, même règle).

La règle est recopiée dans backend/listes/reception.py (le VPS n'a pas le dossier explorations) : toute
modification se fait dans les deux fichiers et se date dans reception-en-seance.md.
"""

import glob
import json
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cr_listes  # noqa: E402

MOTS = (
    "Applaudissements", "Protestations", "Exclamations", "Huées", "Murmures",
    "Vives", "Mouvements", "Rires", "Sourires", "Brouhaha",
)  # fmt: skip
PAR = re.compile(r"\(([^()]{3,200})\)")
FIN = re.compile(r"[.!?…]")
MOT = re.compile(r"\S+")
GRAINE = 2026112602
TIRES = 20000
PROTESTATIONS = ("protestations", "exclamations", "huées", "murmures", "mouvements")


def zone(texte, fin_expr):
    """Texte qui suit l'expression, jusqu'à la fin de la deuxième phrase, 300 caractères au plus."""
    suite = texte[fin_expr : fin_expr + 300]
    n = 0
    for m in FIN.finditer(suite):
        if suite[: m.start()].count("(") > suite[: m.start()].count(")"):
            continue  # fin de phrase à l'intérieur d'une parenthèse
        n += 1
        if n == 2:
            return suite[: m.end()]
    return suite


def reaction(texte, fin_expr):
    """(applaudissements, protestations ou exclamations) d'après la première didascalie de réaction."""
    for m in PAR.finditer(zone(texte, fin_expr)):
        if m.group(1).startswith(MOTS):
            t = m.group(1).lower()
            return "applaudi" in t, any(k in t for k in PROTESTATIONS)
    return False, False


def base(raw, sortie):
    rnd = random.Random(GRAINE)
    res = {}
    for leg in ("15", "16", "17"):
        paras = []
        for f in sorted(glob.glob(f"{raw}/cr{leg}/x/xml/compteRendu/*.xml")):
            r = ET.parse(f).getroot()
            d = r.find(cr_listes.NS + "metadonnees").findtext(cr_listes.NS + "dateSeance")
            jour = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
            if not cr_listes.BORNES[leg][0] <= jour <= cr_listes.BORNES[leg][1]:
                continue
            for p in r.iter(cr_listes.NS + "paragraphe"):
                s = cr_listes.texte(p)
                if s:
                    paras.append(s)
        poids = [len(s.split()) for s in paras]
        cible = sorted(rnd.randrange(sum(poids)) for _ in range(TIRES))
        a = p = n = cum = i = 0
        for s, w in zip(paras, poids, strict=True):
            while i < len(cible) and cible[i] < cum + w:
                m = list(MOT.finditer(s))[cible[i] - cum]
                x = reaction(s, m.end())
                a += x[0]
                p += x[1]
                n += 1
                i += 1
            cum += w
        res[leg] = {"mots_tires": n, "applaudissements": a, "protestations": p}
        print(f"{leg} : {n} mots tirés, {a} suivis d'applaudissements, {p} de protestations ou exclamations")
    Path(sortie).write_text(
        json.dumps(
            {"regle": "docs/jalon5/reception-en-seance.md", "graine": GRAINE, "par_legislature": res},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "base":
        sys.exit(__doc__)
    base(sys.argv[2], sys.argv[3])
