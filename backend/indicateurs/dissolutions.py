"""DS (code public G4) : dissolutions administratives d'associations et de groupements de fait,
par année civile du décret, depuis 2000 (réponses du porteur du 29/11/2026 ; docs/synthese/sources.md,
fiche 1 ; faits : donnees/dissolutions.py).

Ventilations par année :
- `groupements` (unité principale) et `decrets`, sur le code de la sécurité intérieure ou la loi de 1936 ;
  `groupements/association` et `groupements/groupement de fait` ;
- `groupements_sport`, `decrets_sport` : supporters (code du sport), série à part, jamais additionnée ;
- recours (décrets de l'année, décisions du Conseil d'État en données ouvertes depuis le 30/09/2021, donc
  seulement depuis 2021, année marquée incomplète) : `decrets_attaques`, `decrets_suspendus` (référé
  satisfait), `decrets_annules` (fond satisfait en tout ou partie), `decrets_confirmes` (fond rejeté). Une
  décision dont le décret attaqué est ambigu n'est comptée nulle part.
"""

import datetime as dt
from collections import Counter

from donnees.models import DecretDissolution, RecoursDissolution

DEBUT = 2000  # réponse du porteur du 29/11/2026 : repérage complet vérifié depuis 2000
DEBUT_RECOURS = 2021  # données ouvertes du Conseil d'État depuis le 30/09/2021
ALINEAS = ["1", "2", "3", "4", "5", "6", "7"]  # article L. 212-1 du code de la sécurité intérieure
PERIODE = "annee"


def charger() -> tuple[list, list]:
    decrets = list(DecretDissolution.objects.filter(date__year__gte=DEBUT).prefetch_related("groupements"))
    recours = list(
        RecoursDissolution.objects.exclude(
            rattachement=RecoursDissolution.Rattachement.AMBIGU
        ).prefetch_related("decrets")
    )
    return decrets, recours


def _satisfait(solution: str) -> bool:
    return solution.lower().startswith("satisfaction")


def resultats(decrets, recours, aujourdhui: dt.date) -> list[dict]:
    comptes: dict[int, Counter] = {a: Counter() for a in range(DEBUT, aujourdhui.year + 1)}
    for d in decrets:
        c = comptes.get(d.date.year)
        if c is None:
            continue
        groupements = list(d.groupements.all())
        if d.fondement == DecretDissolution.Fondement.SPORT:
            c["decrets_sport"] += 1
            c["groupements_sport"] += len(groupements)
            continue
        c["decrets"] += 1
        c["groupements"] += len(groupements)
        for a in filter(None, d.alineas.split(",")):
            c[f"decrets/alinea_{a}"] += 1
        for g in groupements:
            if g.nature:
                c[f"groupements/{g.nature}"] += 1
    issues: dict[int, set] = {}
    for r in recours:
        for d in r.decrets.all():
            s = issues.setdefault(d.pk, set())
            s.add("attaque")
            if _satisfait(r.solution):
                s.add("suspendu" if r.refere else "annule")
            elif r.solution and not r.refere:
                s.add("confirme")
    for d in decrets:
        if d.fondement == DecretDissolution.Fondement.SPORT or d.date.year < DEBUT_RECOURS:
            continue
        c = comptes.get(d.date.year)
        if c is None:
            continue
        for issue in issues.get(d.pk, ()):
            c[f"decrets_{issue}s"] += 1
    lignes = []
    ventilations = ["groupements", "decrets", "groupements/association", "groupements/groupement de fait"]
    ventilations += ["groupements_sport", "decrets_sport"]
    ventilations += [f"decrets/alinea_{a}" for a in ALINEAS]
    recours_v = ["decrets_attaques", "decrets_suspendus", "decrets_annules", "decrets_confirmes"]
    for annee, c in comptes.items():
        en_cours = annee == aujourdhui.year
        for v in ventilations:
            lignes.append(_ligne(annee, v, c[v], en_cours))
        if annee >= DEBUT_RECOURS:
            for v in recours_v:
                lignes.append(_ligne(annee, v, c[v], en_cours or annee == DEBUT_RECOURS))
    return lignes


def _ligne(annee, ventilation, n, incomplet):
    return {
        "periode_type": PERIODE,
        "periode": str(annee),
        "ventilation": ventilation,
        "serie": "",
        "numerateur": n,
        "incomplet": incomplet,
    }


def detail(decrets) -> list[dict]:
    """Décrets de la série (depuis 2000), avec leurs groupements et les décisions du Conseil d'État qui les
    jugent, pour la page et l'export."""
    res = []
    for d in sorted(decrets, key=lambda d: (d.date, d.identifiant_source), reverse=True):
        res.append(
            {
                "cid": d.identifiant_source,
                "date": d.date,
                "date_publication": d.date_publication,
                "nor": d.nor,
                "titre": d.titre,
                "url": d.url_source,
                "fondement": d.fondement,
                "alineas": [a for a in d.alineas.split(",") if a],
                "noms_lus": d.noms_lus,
                "groupements": [{"nom": g.nom, "nature": g.nature} for g in d.groupements.all()],
                "recours": [
                    {
                        "numero": r.numero,
                        "date": r.date_lecture,
                        "refere": r.refere,
                        "formation": r.formation,
                        "solution": r.solution,
                        "rattachement": r.rattachement,
                        "ecli": r.ecli,
                        "url": r.url_source,
                    }
                    for r in sorted(d.recours.all(), key=lambda r: (r.date_lecture, r.numero))
                ],
            }
        )
    return res
