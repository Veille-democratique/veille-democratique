"""Exploration : décompte des lois promulguées (15e–17e législatures), trois sources comparées.

- AN : actes PROM-PUB des dossiers législatifs (data/raw/an/dl15..17)
- DOLE (DILA) : dossiers de type LOI_PUBLIEE (data/raw/dole/merged)
- CONSTIT : lois déférées (LOI_DEF) des décisions DC03/DC04 (data/raw/constit/merged)

Usage : python3 explorations/lois_promulguees.py data/raw [--detail]
Script d'exploration (tâche 9 d'AVANCEMENT.md), pas du code de production.
"""
import collections
import glob
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from an_engagements_motions import actes

DEBUT_15E = "2017-06-21"


def lois_an(base):
    res = {}
    for leg in (15, 16, 17):
        for f in glob.glob(f"{base}/an/dl{leg}/**/dossierParlementaire/*.json", recursive=True):
            dp = json.loads(Path(f).read_text(encoding="utf-8"))["dossierParlementaire"]
            for a in actes(dp["actesLegislatifs"]):
                if a.get("codeActe") == "PROM-PUB" and a.get("codeLoi"):
                    res[a["codeLoi"]] = {"date": (a.get("dateActe") or "")[:10],
                                         "procedure": dp["procedureParlementaire"]["libelle"],
                                         "titre": a.get("titreLoi", ""), "dossier": dp["uid"]}
    return res


def lois_dole(base):
    res = {}
    for f in glob.glob(f"{base}/dole/merged/**/*.xml", recursive=True):
        r = ET.parse(f).getroot()
        titre = r.findtext(".//TITRE") or ""
        m = re.match(r"\s*LOI\s+(?:organique\s+|constitutionnelle\s+)?n°\s*(\d{4}-\d+)", titre, re.IGNORECASE)
        if r.findtext(".//TYPE") in ("LOI_PUBLIEE", "") and m:
            res[m.group(1)] = {"legislature": r.findtext(".//LEGISLATURE/NUMERO"), "titre": titre, "id": r.findtext(".//ID")}
    return res


def lois_constit(base):
    res = {}
    for f in glob.glob(f"{base}/constit/merged/**/*.xml", recursive=True):
        r = ET.parse(f).getroot()
        if r.findtext(".//NATURE_QUALIFIEE") in ("DC03", "DC04") and (r.findtext(".//DATE_DEC") or "") >= DEBUT_15E:
            loi = r.find(".//LOI_DEF")
            if loi is not None and loi.get("num"):
                res[loi.get("num").strip()] = {"decision": r.findtext(".//NUMERO"), "solution": r.findtext(".//SOLUTION")}
    return res


def main(base, detail=False):
    an, dole, cc = lois_an(base), lois_dole(base), lois_constit(base)
    an_p = {k: v for k, v in an.items() if v["date"] >= DEBUT_15E}
    dole_p = {k: v for k, v in dole.items() if v["legislature"] in ("15", "16", "17")}
    print(f"AN : {len(an)} lois (dont {len(an_p)} promulguées depuis le {DEBUT_15E})")
    print(f"DOLE : {len(dole)} lois publiées identifiées par leur numéro (dont {len(dole_p)} des 15e-17e)")
    print(f"CONSTIT : {len(cc)} lois déférées (DC03/DC04) depuis le {DEBUT_15E}")
    seul_an, seul_dole = set(an_p) - set(dole), set(dole_p) - set(an)
    print(f"AN sans DOLE : {len(seul_an)}, par procédure : {collections.Counter(an_p[k]['procedure'] for k in seul_an).most_common()}")
    print(f"DOLE sans AN : {len(seul_dole)}")
    print(f"Lois déférées absentes de l'AN : {sorted(set(cc) - set(an))} ; de DOLE : {sorted(set(cc) - set(dole))}")
    hors_traites = {k for k, v in an_p.items() if "ratification des traités" not in v["procedure"]}
    print(f"AN hors lois de ratification de traités : {len(hors_traites)} ; "
          f"par année : {dict(sorted(collections.Counter(an_p[k]['date'][:4] for k in hors_traites).items()))}")
    if detail:
        for k in sorted(seul_dole):
            print("  DOLE seul", k, dole_p[k]["legislature"], dole_p[k]["titre"][:90])
        for k in sorted(seul_an - {k for k in seul_an if 'ratification des traités' in an_p[k]['procedure']}):
            print("  AN seul", k, an_p[k]["date"], an_p[k]["procedure"], an_p[k]["titre"][:70])


if __name__ == "__main__":
    main(sys.argv[1], "--detail" in sys.argv)
