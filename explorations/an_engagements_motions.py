"""Exploration : engagements de responsabilité (49.3) et motions de censure
dans les archives « Dossiers législatifs » de l'Assemblée nationale (JSON).

Usage : python3 explorations/an_engagements_motions.py data/raw/an/dl17 [--detail]

Script d'exploration (tâche 2 d'AVANCEMENT.md), pas du code de production.
"""
import collections
import glob
import json
import sys
from pathlib import Path


def actes(a):
    """Aplatit l'arbre des actes législatifs (dict ou liste, imbriqués)."""
    if a is None:
        return []
    if isinstance(a, dict) and "acteLegislatif" in a:
        a = a["acteLegislatif"]
    if isinstance(a, dict):
        a = [a]
    res = []
    for x in a:
        res.append(x)
        res += actes(x.get("actesLegislatifs"))
    return res


def est_engagement_493(a):
    """AN21-DGVT sert aussi aux déclarations 50-1 : filtrer sur le type."""
    return (a.get("codeActe") == "AN21-DGVT"
            and (a.get("typeDeclaration") or {}).get("fam_code") == "Art.49.3")


def main(base, detail=False):
    legislatures = collections.Counter()
    engagements, motions = [], []
    for f in glob.glob(f"{base}/**/dossierParlementaire/*.json", recursive=True):
        dp = json.loads(Path(f).read_text(encoding="utf-8"))["dossierParlementaire"]
        legislatures[dp["legislature"]] += 1
        if dp["procedureParlementaire"]["code"] != "13":
            continue
        # Motion provoquée = acte AN21-MOTION imbriqué sous un engagement AN21-DGVT.
        provoquees = {}
        for a in actes(dp["actesLegislatifs"]):
            if est_engagement_493(a):
                for m in actes(a.get("actesLegislatifs")):
                    if m.get("codeActe") == "AN21-MOTION":
                        provoquees[m["uid"]] = a.get("texteAssocie")
        for a in actes(dp["actesLegislatifs"]):
            code = a.get("codeActe")
            if est_engagement_493(a):
                engagements.append({
                    "dossier": dp["uid"],
                    "date": (a.get("dateActe") or "")[:10],
                    "declaration": a.get("texteAssocie"),
                    "type": (a.get("typeDeclaration") or {}).get("fam_code"),
                })
            elif code == "AN21-MOTION":
                votes = [v for v in actes(a.get("actesLegislatifs"))
                         if v.get("codeActe") == "AN21-MOTION-VOTE"]
                v = votes[0] if votes else {}
                motions.append({
                    "dossier": dp["uid"],
                    "date_depot": (a.get("dateActe") or "")[:10],
                    "motion": a.get("texteAssocie"),
                    "engagement": provoquees.get(a["uid"]),
                    "retrait": a.get("dateRetrait"),
                    "date_vote": (v.get("dateActe") or "")[:10] or None,
                    "scrutin": (v.get("voteRefs") or {}).get("voteRef"),
                    "issue": (v.get("decision") or {}).get("libelle"),
                })
    print(f"{base} : {sum(legislatures.values())} dossiers, législatures {dict(legislatures)}")
    print(f"  engagements (AN21-DGVT) : {len(engagements)}, types {collections.Counter(e['type'] for e in engagements)}")
    print(f"  engagements par année : {dict(sorted(collections.Counter(e['date'][:4] for e in engagements).items()))}")
    nb_prov = sum(1 for m in motions if m["engagement"])
    print(f"  motions (AN21-MOTION) : {len(motions)} dont provoquées {nb_prov}, sans identifiant de texte {sum(not m['motion'] for m in motions)}")
    print(f"  motions sans acte de vote : {[(m['motion'], m['date_depot']) for m in motions if not m['issue']]}")
    print(f"  votes sans référence de scrutin : {sum(1 for m in motions if m['issue'] and not m['scrutin'])}")
    if detail:
        for e in sorted(engagements, key=lambda x: x["date"]):
            print("  ENG", e)
        for m in sorted(motions, key=lambda x: x["date_depot"]):
            print("  MOT", m)


if __name__ == "__main__":
    main(sys.argv[1], "--detail" in sys.argv)
