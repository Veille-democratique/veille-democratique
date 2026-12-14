"""HI : 49.3 et motions de censure depuis 1958, affichés dans les pages G1 et G2 (section « Depuis 1958 » ;
phase E, docs/synthese/sources.md, fiche 5 ; faits : donnees/historique49.py).

Règle écrite le 30/11/2026, avant le premier calcul (réponses du porteur du même jour) :
- **faits** : législatures 1 à 14, pages « depuis 1958 » de l'Assemblée (EngagementHistorique,
  MotionHistorique, corrections datées appliquées) ; à partir de la 15e, les faits de G1 et G2 (Engagement493,
  MotionCensure, données ouvertes). Jamais les deux pour une même législature ;
- **périodes** : année parlementaire (octobre à septembre) de la date de l'engagement ou du dépôt de la
  motion, et législature ;
- **ventilations** : `engagements`, `engagements_budgetaires`, `engagements_autres` (intitulé avant 2017,
  procédure du dossier ensuite) ; `motions_alinea_2`, `motions_alinea_3` (motions déposées) ;
  `motions_adoptees` ;
- année parlementaire en cours, et législature en cours, marquées incomplètes.
"""

import datetime as dt
from collections import Counter, defaultdict

from donnees.models import (
    Engagement493,
    EngagementHistorique,
    Legislature,
    MotionCensure,
    MotionHistorique,
)
from donnees.sessions import annee_parlementaire

PREMIERE_OUVERTE = 15  # première législature lue dans les données ouvertes
VENTILATIONS = (
    "engagements",
    "engagements_budgetaires",
    "engagements_autres",
    "motions_alinea_2",
    "motions_alinea_3",
    "motions_adoptees",
)


def _legislature(debuts, jour):
    avant = [n for d, n in debuts if d <= jour]
    return avant[-1] if avant else None


def charger() -> tuple[list[dict], list[dict]]:
    """Engagements et motions, sous une même forme : (date, législature, ventilations)."""
    debuts = sorted((lg.date_debut, lg.numero) for lg in Legislature.objects.all())
    engagements = [
        {"date": e.date, "legislature": e.legislature, "budgetaire": e.budgetaire}
        for e in EngagementHistorique.objects.filter(legislature__lt=PREMIERE_OUVERTE)
    ]
    motions = [
        {"date": m.date_depot, "legislature": m.legislature, "alinea": m.alinea, "adoptee": m.adoptee}
        for m in MotionHistorique.objects.filter(legislature__lt=PREMIERE_OUVERTE)
    ]
    for e in Engagement493.objects.all():
        leg = _legislature(debuts, e.date)
        if leg and leg >= PREMIERE_OUVERTE:
            engagements.append({"date": e.date, "legislature": leg, "budgetaire": e.budgetaire})
    for m in MotionCensure.objects.select_related("scrutin"):
        leg = _legislature(debuts, m.date_depot)
        if leg and leg >= PREMIERE_OUVERTE:
            adoptee = bool(m.scrutin and m.scrutin.sort == "adopté")
            motions.append({"date": m.date_depot, "legislature": leg, "alinea": m.alinea, "adoptee": adoptee})
    return engagements, motions


def resultats(engagements, motions, aujourdhui: dt.date) -> list[dict]:
    comptes: defaultdict = defaultdict(Counter)
    for e in engagements:
        cles = ["engagements", "engagements_budgetaires" if e["budgetaire"] else "engagements_autres"]
        for p in _periodes(e):
            comptes[p].update(cles)
    for m in motions:
        cles = [f"motions_alinea_{m['alinea']}"] + (["motions_adoptees"] if m["adoptee"] else [])
        for p in _periodes(m):
            comptes[p].update(cles)
    en_cours = annee_parlementaire(aujourdhui)
    derniere = max((x["legislature"] for x in engagements + motions), default=None)
    lignes = []
    for (ptype, periode), c in sorted(comptes.items()):
        incomplet = periode == en_cours if ptype == "annee_parlementaire" else periode == str(derniere)
        for v in VENTILATIONS:
            lignes.append(
                {
                    "periode_type": ptype,
                    "periode": periode,
                    "ventilation": v,
                    "serie": "",
                    "numerateur": c[v],
                    "denominateur": None,
                    "incomplet": incomplet,
                }
            )
    return lignes


def _periodes(fait):
    annee = annee_parlementaire(fait["date"])
    return [("annee_parlementaire", annee), ("legislature", str(fait["legislature"]))]
