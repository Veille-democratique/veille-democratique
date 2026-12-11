"""Exploration : règle de session par la date (art. 28 de la Constitution) et
composition de l'Assemblée par les mandats AMO30, contrôlées par les scrutins.

Usage : python3 explorations/sessions_composition.py data/raw/an
Attend data/raw/an/sc15..17 (scrutins) et data/raw/an/amo30 (AMO30 décompressé).
Script d'exploration (tâches 7 et 8 d'AVANCEMENT.md), pas du code de production.
"""
import collections
import datetime as dt
import glob
import json
import sys
from pathlib import Path


def _premier_ouvrable(annee, mois):
    d = dt.date(annee, mois, 1)
    while d.weekday() >= 5:
        d += dt.timedelta(1)
    return d


def _dernier_ouvrable(annee, mois):
    d = dt.date(annee, mois, 30)
    while d.weekday() >= 5:
        d -= dt.timedelta(1)
    return d


def type_session(date_iso):
    """Session ordinaire : du premier jour ouvrable d'octobre au dernier jour ouvrable de juin
    (art. 28 C) ; toute séance hors de cette période relève d'une session extraordinaire."""
    d = dt.date.fromisoformat(date_iso)
    debut = d.year if d.month >= 10 else d.year - 1
    ordinaire = _premier_ouvrable(debut, 10) <= d <= _dernier_ouvrable(debut + 1, 6)
    return ("ordinaire" if ordinaire else "extraordinaire"), f"{debut}-{debut + 1}"


def scrutins(base):
    for leg in (15, 16, 17):
        for f in glob.glob(f"{base}/sc{leg}/**/VTAN*.json", recursive=True):  # VTCG = Congrès, exclu
            yield json.loads(Path(f).read_text(encoding="utf-8"))["scrutin"]


def mandats_gp(base):
    res = []
    for f in glob.glob(f"{base}/amo30/json/acteur/*.json"):
        a = json.loads(Path(f).read_text(encoding="utf-8"))["acteur"]
        uid = a["uid"]["#text"] if isinstance(a["uid"], dict) else a["uid"]
        ms = a["mandats"]["mandat"]
        for m in ms if isinstance(ms, list) else [ms]:
            qualite = (m.get("infosQualite") or {}).get("codeQualite")
            # la présidence de groupe est un mandat distinct, en doublon de l'appartenance
            if m.get("typeOrgane") == "GP" and qualite != "Président":
                res.append((m["organes"]["organeRef"], m.get("dateDebut"), m.get("dateFin"), uid))
    return res


def composition(mandats, date_iso):
    c = collections.defaultdict(set)
    for organe, debut, fin, uid in mandats:
        if debut and debut <= date_iso and (not fin or fin >= date_iso):
            c[organe].add(uid)
    return {k: len(v) for k, v in c.items()}


def main(base):
    tous = list(scrutins(base))
    croise = collections.Counter((s["sessionRef"][9], type_session(s["dateScrutin"])[0]) for s in tous)
    print(f"Session : code sessionRef x règle par la date, sur {len(tous)} scrutins : {dict(croise)}")
    mandats = mandats_gp(base)
    ok = ko = 0
    ecarts = collections.Counter()
    cache = {}
    for s in tous:
        groupes = s["ventilationVotes"]["organe"]["groupes"]["groupe"]
        groupes = groupes if isinstance(groupes, list) else [groupes]
        if all(g["organeRef"] == "PO0" for g in groupes):
            ecarts["scrutin sans référence de groupe (PO0)"] += 1
            continue
        c = cache.setdefault(s["dateScrutin"], composition(mandats, s["dateScrutin"]))
        for g in groupes:
            if int(g["nombreMembresGroupe"]) == c.get(g["organeRef"], 0):
                ok += 1
            else:
                ko += 1
                ecarts[g["organeRef"]] += 1
    print(f"Composition AMO30 vs scrutins : {ok} effectifs de groupe concordants, {ko} discordants "
          f"({100 * ok / (ok + ko):.1f} %) ; principaux écarts : {ecarts.most_common(6)}")


if __name__ == "__main__":
    main(sys.argv[1])
