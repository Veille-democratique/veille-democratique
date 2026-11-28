"""Contrôle de C3b (10/11/2026) : les lois classées « jamais déférées » le sont-elles aussi d'après le Journal officiel ?

Usage : python3 -I explorations/c3b_jorf.py data/raw/constit/merged data/collecte/SENAT_PROMULGUEES/promulguees.csv
        data/raw/legifrance/resultats.csv [--essai] [--hors-ligne]

Source indépendante (décision du porteur du 10/11/2026) : le texte de la loi publié au Journal officiel, lu par l'API
Légifrance (`/consult/eliAndAliasRedirectionTexte`, alias ELI « /eli/loi/AAAA/M/J/numéro/jo/texte »). Une loi
déférée y porte la mention de la décision du Conseil constitutionnel (« Vu la décision du Conseil constitutionnel
n° … DC » ou « décision n° … DC »).
- Lois contrôlées : celles que `c3b_lois.py` classe « jamais déférées », promulguées après le 29 octobre 1974 (avant,
  la question ne se pose pas), et, comme témoins, autant de lois classées « déférées » tirées au sort.
- Règles d'usage de l'API : `docs/sources/legifrance_api.md` (client de `legifrance_qpc.py` : une requête à la fois,
  1,1 s au moins entre deux, réponses gardées dans `data/raw/legifrance/`, jamais redemandées, plafond par exécution).

Script d'exploration, pas du code de production.
"""

import collections
import io
import json
import os
import random
import re
import sys
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c3b_lois as B
import legifrance_qpc as L

MENTION = re.compile(r"[Dd]écision (?:du Conseil constitutionnel )?n° ?(\d{2,4}-\d+) ?DC")


def eli(loi, date):
    a, m, j = date.split("-")
    return f"/eli/loi/{a}/{int(m)}/{int(j)}/{loi}/jo/texte"


def classement(constit, senat_csv, resultats):
    """{loi : (catégorie, date)} pour les lois du ratio principal et des rattachements probables de c3b_lois."""
    nums, dates, senat = B.deferees(constit, senat_csv)
    par_date = collections.defaultdict(list)
    for n, v in senat.items():
        par_date[v["date"]].append(n)
    probables = B.lois_probables(resultats)
    res = {}
    for d in B.qpc_censurees(constit):
        lois = B.lois_citees(d, par_date) or probables.get(d["numero"], (set(), False))[0]
        for loi in lois:
            if loi.startswith("loi du"):
                continue
            date = B.date_loi(loi, senat)
            deferee = loi in nums or (loi.startswith("loi du") and date in dates)
            res[loi] = ("déférée" if deferee else "jamais déférée", date)
    return res


def mentions(rep):
    """Numéros de décisions DC cités dans le texte JORF (visas, articles, notes)."""
    texte = json.dumps(rep, ensure_ascii=False) if rep else ""
    return sorted(set(MENTION.findall(texte)))


def par_liste(api, loi, date):
    """Repli quand l'alias ELI est refusé (HTTP 400 « L'expression à valider est fausse », surtout pour les grosses
    lois) : liste des lois signées ce jour-là (`/list/loda`), puis texte JORF par son identifiant (`/consult/jorf`)."""
    corps = {
        "natures": ["LOI"],
        "signatureDate": {"start": date, "end": date},
        "pageNumber": 1,
        "pageSize": 100,
        "sort": "PUBLICATION_DATE_ASC",
    }
    code, rep = api.post("/list/loda", corps)
    if code != 200 or not rep:
        return code, None
    motif = re.compile(rf"n° ?{re.escape(loi)}\b")
    cids = {
        r["cid"]
        for r in rep.get("results", [])
        for d in r.get("dossiersLegislatifs") or []
        if motif.search(d.get("titre") or "")
    }
    cids |= {r["cid"] for r in rep.get("results", []) if motif.search(r.get("titre") or r.get("title") or "")}
    if len(cids) != 1:
        return f"liste : {len(cids)} texte(s)", None
    return api.post("/consult/jorf", {"textCid": cids.pop()})


def main(constit, senat_csv, resultats, essai=False, hors_ligne=False):
    with redirect_stdout(io.StringIO()):
        lois = classement(constit, senat_csv, resultats)
    cibles = sorted(k for k, (c, d) in lois.items() if c == "jamais déférée" and d >= "1974-10-29" and "?" not in d)
    deferees = sorted(k for k, (c, d) in lois.items() if c == "déférée" and d >= "1974-10-29" and "?" not in d)
    temoins = random.Random(2038).sample(deferees, min(len(cibles), len(deferees)))
    if essai:
        cibles, temoins = cibles[:1], temoins[:1]
    print(f"Lois à contrôler : {len(cibles)} « jamais déférées » (après 1974), {len(temoins)} témoins « déférées »")
    api = L.Api(hors_ligne)
    bilan = collections.Counter()
    for groupe, liste in (("témoin", temoins), ("cible", cibles)):
        for loi in liste:
            date = lois[loi][1]
            code, rep = api.post("/consult/eliAndAliasRedirectionTexte", {"idEliOrAlias": eli(loi, date)})
            if code != 200 or not rep:
                code, rep = par_liste(api, loi, date)
            if code != 200 or not rep:
                bilan[(groupe, f"non lue (HTTP {code})")] += 1
                print(f"  {groupe:7} {loi:11} {date}  non lue (HTTP {code})")
                continue
            titre = (rep.get("title") or rep.get("titre") or "")[:70]
            m = mentions(rep)
            etat = "mention d'une décision DC" if m else "aucune mention"
            bilan[(groupe, etat)] += 1
            print(f"  {groupe:7} {loi:11} {date}  {etat:26} {', '.join(m):20} {titre}")
            if essai:
                print("   clés de la réponse :", sorted(rep)[:30])
    print("\nBilan :")
    for (g, e), n in sorted(bilan.items()):
        print(f"  {g:7} {e:30} {n}")
    print(f"Requêtes envoyées : {dict(api.requetes)}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(*args[:3], essai="--essai" in sys.argv, hors_ligne="--hors-ligne" in sys.argv)
