"""Jalon 3 : toutes les occurrences des listes et des familles validées le 17/11/2026, et l'échantillon de référence.

Usage :
  python3 -I explorations/cr_listes.py extraire <dossier data/raw/an> <occurrences.jsonl>
      Lit les comptes rendus des 15e, 16e et 17e législatures (<dossier>/cr1N/x/xml/compteRendu) et écrit
      une ligne JSON par occurrence. Une même occurrence peut relever de deux listes (« khmers verts » : I8 a
      et militants écologistes) : elle n'est écrite qu'une fois, avec ses deux listes.
      Deux expressions qui commencent au même endroit (« dictature », « dictature des juges ») font une seule
      occurrence, sous la plus longue, avec les deux listes ; « expression_par_liste » donne l'expression de
      chaque liste. Les séances datées hors de leur législature sont écartées (BORNES).
  python3 -I explorations/cr_listes.py echantillon <occurrences.jsonl> <echantillon.jsonl> [graine] [<échantillon précédent à exclure>]
      Tire l'échantillon de référence (jalon3-definitions.md, § 7) : 17 occurrences par liste ou famille
      (9 groupes, soit 153), au plus 10 par expression, graine publiée (20261117 par défaut). Le tirage par
      liste évite que les termes les plus fréquents (« délinquance », « insécurité ») occupent tout
      l'échantillon.

Listes et variantes : jalon3-definitions.md, § 5 et 6 (validées par le porteur le 17/11/2026). Elles sont
fixées ici avant le classement ; toute modification se date dans ce document.
Orateurs (§ 3) : membre du Gouvernement d'après la qualité lue dans le compte rendu ; député si un mandat de
groupe couvre la date de la séance ; autre orateur sinon.
"""

import collections
import glob
import json
import os
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schemas.assemblee-nationale.fr/referentiel}"
CONTEXTE = 400  # caractères gardés de part et d'autre de l'occurrence (§ 7)
# Dates des législatures (début et fin des pouvoirs de l'Assemblée). Une séance hors de ces dates est écartée :
# l'archive cr16 contient une copie de la séance du 01/02/2021 (15e législature) marquée « 16 » (revue n° 16).
BORNES = {
    "15": ("2017-06-21", "2022-06-21"),
    "16": ("2022-06-22", "2024-06-09"),
    "17": ("2024-07-18", "9999-12-31"),
}

# {liste : {expression : motif}}, lu dans le registre public (docs/jalon3/registre.json, § 8) : une seule source
# pour les listes. Les expressions retirées restent extraites (leur classement est conservé) ; celles qui sont
# « hors liste » (jeu d'essai non retenu) ne le sont pas, ni celles retirées avant tout classement. Le motif est précédé de \b et lu sans tenir compte de la casse.
REGISTRE = Path(__file__).resolve().parent.parent / "docs/jalon3/registre.json"
LISTES = {}
for _f in json.loads(REGISTRE.read_text(encoding="utf-8"))["fiches"]:
    # une expression retirée avant tout classement (« extraction » : false dans son retrait, liste I9, 26/11/2026)
    # n'a rien à conserver : elle n'est plus extraite, comme le hors liste
    if not _f["liste"].startswith("hors liste") and _f.get("retrait", {}).get("extraction", True):
        LISTES.setdefault(_f["liste"], {})[_f["expression"]] = _f["motif"]

MOTIFS = [
    (liste, expr, re.compile(r"\b" + m, re.IGNORECASE))
    for liste, exprs in LISTES.items()
    for expr, m in exprs.items()
]
FILTRE = re.compile(
    "|".join(r"\b(?:" + m + ")" for exprs in LISTES.values() for m in exprs.values()),
    re.IGNORECASE,
)


def lire_json(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def texte(p):
    t = p.find(NS + "texte")
    return " ".join("".join(t.itertext()).split()) if t is not None else ""


def membre_gouvernement(qualite):
    q = qualite.lower().replace("’", "'")
    return "ministre" in q or "secrétaire d'état" in q


def groupes(base):
    """{acteur : [(debut, fin, sigle)]} depuis AMO30 (mandats de groupe, sauf la qualité « Président »)."""
    sigles = {}
    for f in glob.glob(f"{base}/amo30/json/organe/*.json"):
        o = lire_json(f)["organe"]
        if o.get("codeType") == "GP":
            uid = o["uid"]["#text"] if isinstance(o["uid"], dict) else o["uid"]
            sigles[uid] = o.get("libelleAbrev") or o.get("libelle")
    mandats = collections.defaultdict(list)
    for f in glob.glob(f"{base}/amo30/json/acteur/*.json"):
        a = lire_json(f)["acteur"]
        uid = a["uid"]["#text"] if isinstance(a["uid"], dict) else a["uid"]
        ms = a["mandats"]["mandat"]
        for m in ms if isinstance(ms, list) else [ms]:
            qualite = (m.get("infosQualite") or {}).get("codeQualite")
            if m.get("typeOrgane") == "GP" and qualite != "Président":
                org = m["organes"]["organeRef"]
                mandats[uid].append(
                    (
                        m.get("dateDebut") or "",
                        m.get("dateFin") or "9999",
                        sigles.get(org, org),
                    )
                )
    return mandats


def groupe_a(mandats, acteur, jour):
    for debut, fin, sigle in mandats.get(acteur, ()):
        if debut <= jour <= fin:
            return sigle
    return None


def extraire(base, sortie):
    mandats = groupes(base)
    n = 0
    with open(sortie, "w", encoding="utf-8") as out:
        for leg in ("15", "16", "17"):
            for f in sorted(glob.glob(f"{base}/cr{leg}/x/xml/compteRendu/*.xml")):
                r = ET.parse(f).getroot()
                d = r.find(NS + "metadonnees").findtext(NS + "dateSeance")
                jour = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
                seance = r.findtext(NS + "uid")
                if not BORNES[leg][0] <= jour <= BORNES[leg][1]:
                    print(
                        f"séance écartée, hors de la {leg}e législature : {seance} ({jour})"
                    )
                    continue
                for i, p in enumerate(r.iter(NS + "paragraphe")):
                    s = texte(p)
                    if not s or not FILTRE.search(s):
                        continue
                    o = p.find(NS + "orateurs/" + NS + "orateur")
                    nom = (o.findtext(NS + "nom") or "") if o is not None else ""
                    qualite = (
                        (o.findtext(NS + "qualite") or "") if o is not None else ""
                    )
                    if membre_gouvernement(qualite):
                        categorie, groupe = "Gouvernement", None
                    else:
                        groupe = groupe_a(mandats, p.get("id_acteur", ""), jour)
                        categorie = "député" if groupe else "autre orateur"
                    # uid AN du député (lien vers sa fiche sur le site de l'Assemblée, 27/11/2026)
                    acteur = p.get("id_acteur", "") if categorie == "député" else ""
                    # début -> occurrence ; une seule ligne par passage du texte. Deux expressions qui commencent au
                    # même endroit (« dictature » et « dictature des juges ») font une seule occurrence : la plus
                    # longue, avec les listes des deux (l'identifiant dépend du début).
                    trouvees = {}
                    for liste, expr, rx in MOTIFS:
                        for x in rx.finditer(s):
                            occ = trouvees.setdefault(
                                x.start(),
                                {
                                    "fin": x.end(),
                                    "listes": [],
                                    "expressions": [],
                                    "par_liste": {},
                                },
                            )
                            # expression retenue pour chaque liste : la plus longue de cette liste
                            if x.end() > occ["par_liste"].get(liste, (0, ""))[0]:
                                occ["par_liste"][liste] = (x.end(), expr)
                            if x.end() > occ["fin"]:  # la plus longue passe en tête
                                occ["fin"] = x.end()
                                # une liste ne figure qu'une fois, même si sa plus longue expression commence au même endroit
                                # qu'une autre de la même liste (« vidéoprotection » et « vidéoprotection algorithmique », 26/11/2026)
                                if liste in occ["listes"]:
                                    occ["listes"].remove(liste)
                                occ["listes"].insert(0, liste)
                                occ["expressions"].insert(0, expr)
                                continue
                            if liste not in occ["listes"]:
                                occ["listes"].append(liste)
                            if expr not in occ["expressions"]:
                                occ["expressions"].append(expr)
                    for a, occ in sorted(trouvees.items()):
                        b = occ["fin"]
                        debut = max(0, a - CONTEXTE)
                        out.write(json.dumps({
                            "id": f"{seance}-{i}-{a}", "legislature": leg, "jour": jour, "seance": seance,
                            "listes": occ["listes"], "expressions": occ["expressions"],
                            "expression_par_liste": {k: e for k, (_, e) in occ["par_liste"].items()}, "forme": s[a:b],
                            "orateur": nom, "qualite": qualite, "categorie": categorie, "groupe": groupe,
                            "acteur": acteur, "interruption": p.get("code_grammaire", "").startswith("INTERRUPTION"),
                            "extrait": s[debut : b + CONTEXTE], "position": [a - debut, b - debut],
                        }, ensure_ascii=False) + "\n")  # fmt: skip
                        n += 1
    print(f"{n} occurrences écrites dans {sortie}")


def echantillon(
    entree, sortie, graine="20261117", exclure=None, par_liste=17, par_expression=10
):
    with open(entree, encoding="utf-8") as f:
        occs = [json.loads(ligne) for ligne in f]
    if exclure:  # échantillon neuf : aucune occurrence d'un échantillon précédent
        with open(exclure, encoding="utf-8") as f:
            deja = {json.loads(ligne)["id"] for ligne in f}
        occs = [o for o in occs if o["id"] not in deja]
    hasard = random.Random(int(graine))
    choisies, par_expr = {}, collections.Counter()
    for liste in LISTES:
        candidates = sorted(
            (o for o in occs if liste in o["listes"] and o["id"] not in choisies),
            key=lambda o: o["id"],
        )
        hasard.shuffle(candidates)
        prises = 0
        for o in candidates:
            if prises == par_liste:
                break
            if any(par_expr[e] >= par_expression for e in o["expressions"]):
                continue
            choisies[o["id"]] = o
            par_expr.update(o["expressions"])
            prises += 1
    with open(sortie, "w", encoding="utf-8") as out:
        for o in sorted(choisies.values(), key=lambda o: o["id"]):
            out.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(f"{len(choisies)} occurrences tirées (graine {graine}) dans {sortie}")
    print(
        "par législature :",
        dict(collections.Counter(o["legislature"] for o in choisies.values())),
    )
    print(
        "par liste :",
        dict(
            collections.Counter(
                liste for o in choisies.values() for liste in o["listes"]
            )
        ),
    )


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    {"extraire": extraire, "echantillon": echantillon}[action](*args)
    if action == "extraire":
        print("taille :", os.path.getsize(args[1]) // 1_000_000, "Mo")
