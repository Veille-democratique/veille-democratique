"""Exploration : rapprochement des motions de censure (dossiers législatifs)
avec les scrutins de l'Assemblée nationale (type MOC).

Usage : python3 explorations/an_motions_scrutins.py data/raw/an <législature> [--detail]
Attend data/raw/an/dl<lég>/ (dossiers législatifs) et data/raw/an/sc<lég>/ (scrutins), décompressés.

Script d'exploration (tâche 3 d'AVANCEMENT.md), pas du code de production.
"""
import datetime as dt
import glob
import json
import sys
from pathlib import Path

from an_engagements_motions import actes, est_engagement_493

FENETRE_JOURS = (1, 10)  # écart admis entre engagement et vote des motions provoquées


def charger_scrutins_moc(base, leg):
    res = []
    for f in glob.glob(f"{base}/sc{leg}/**/*.json", recursive=True):
        s = json.loads(Path(f).read_text(encoding="utf-8"))["scrutin"]
        if s["typeVote"]["codeTypeVote"] == "MOC":
            res.append(s)
    return sorted(res, key=lambda s: int(s["numero"]))


def charger_engagements(base, leg):
    """Engagements 49.3 de la législature, avec leurs motions (imbriquées ; en 15e, celles du dossier)."""
    res = []
    for f in glob.glob(f"{base}/dl{leg}/**/dossierParlementaire/*.json", recursive=True):
        dp = json.loads(Path(f).read_text(encoding="utf-8"))["dossierParlementaire"]
        if dp["procedureParlementaire"]["code"] != "13" or dp["legislature"] != str(leg):
            continue
        for a in actes(dp["actesLegislatifs"]):
            if not est_engagement_493(a):
                continue
            imbriquees = [m for m in actes(a.get("actesLegislatifs")) if m.get("codeActe") == "AN21-MOTION"]
            # 15e : motions non imbriquées sous l'engagement -> motions du même dossier (décision du 01/11/2026)
            motions = imbriquees or [m for m in actes(dp["actesLegislatifs"]) if m.get("codeActe") == "AN21-MOTION"]
            refs = set()
            for m in motions:
                for v in actes(m.get("actesLegislatifs")):
                    if v.get("codeActe") == "AN21-MOTION-VOTE" and v.get("voteRefs"):
                        refs.add(v["voteRefs"]["voteRef"])
            res.append({"uid": a["uid"], "dossier": dp["uid"], "date": a["dateActe"][:10],
                        "declaration": a.get("texteAssocie"), "motions": len(motions),
                        "rattachement_structurel": bool(imbriquees), "voteRefs": refs})
    return sorted(res, key=lambda e: e["date"])


def rapprocher(engagements, scrutins):
    """Rattache chaque scrutin de motion provoquée (titre « alinéa 3 ») à un engagement.

    1. par référence de scrutin (voteRef) quand le dossier la fournit ;
    2. sinon, dans l'ordre des scrutins, à l'engagement le plus ancien qui précède le scrutin
       (dans la fenêtre FENETRE_JOURS) et dont toutes les motions ne sont pas encore rattachées.
    """
    restant = {e["uid"]: e["motions"] for e in engagements}
    res = {}
    al3 = [s for s in scrutins if "alinéa 3" in s["titre"]]
    for s in al3:  # passe 1 : voteRef
        for e in engagements:
            if s["uid"] in e["voteRefs"]:
                res[s["uid"]] = (e["uid"], "voteRef")
                restant[e["uid"]] -= 1
    for s in al3:  # passe 2 : séquentiel
        if s["uid"] in res:
            continue
        d = dt.date.fromisoformat(s["dateScrutin"])
        for e in engagements:
            ecart = (d - dt.date.fromisoformat(e["date"])).days
            if FENETRE_JOURS[0] <= ecart <= FENETRE_JOURS[1] and restant[e["uid"]] > 0:
                res[s["uid"]] = (e["uid"], "séquentiel")
                restant[e["uid"]] -= 1
                break
        else:
            res[s["uid"]] = (None, "non rattaché")
    return res


def main(base, leg, detail=False):
    scrutins = charger_scrutins_moc(base, leg)
    engagements = charger_engagements(base, leg)
    r = rapprocher(engagements, scrutins)
    al2 = [s for s in scrutins if "alinéa 2" in s["titre"]]
    print(f"{leg}e : scrutins MOC {len(scrutins)} (al. 2 : {len(al2)}, al. 3 : {len(r)}, "
          f"autres : {len(scrutins) - len(al2) - len(r)}), engagements {len(engagements)}")
    seuils = sorted({s['syntheseVote'].get('nbrSuffragesRequis') for s in scrutins})
    print(f"  seuils relevés (nbrSuffragesRequis) : {seuils} ; sessions : {sorted({s['sessionRef'] for s in scrutins})}")
    modes = {}
    for _, how in r.values():
        modes[how] = modes.get(how, 0) + 1
    print(f"  rattachement scrutins al. 3 -> engagement : {modes}")
    par_eng = {e["uid"]: 0 for e in engagements}
    for eu, _ in r.values():
        if eu:
            par_eng[eu] += 1
    print(f"  engagements dont le nb de motions diffère du nb de scrutins rattachés : "
          f"{[(e['declaration'], e['date'], e['motions'], par_eng[e['uid']]) for e in engagements if e['motions'] != par_eng[e['uid']]]}")
    if detail:
        eng = {e["uid"]: e for e in engagements}
        for s in scrutins:
            sv = s["syntheseVote"]
            eu, how = r.get(s["uid"], (None, "al. 2"))
            print(f"  {s['dateScrutin']} {s['uid']} {s['sessionRef']} {s['sort']['code']:8} pour={sv['decompte']['pour']:>3} "
                  f"seuil={sv.get('nbrSuffragesRequis')} -> {eng[eu]['declaration'] + ' du ' + eng[eu]['date'] if eu else '-'} ({how})")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), "--detail" in sys.argv)
