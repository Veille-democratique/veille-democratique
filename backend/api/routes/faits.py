"""Faits du premier jalon (engagements 49.3, motions de censure, décisions DC, traités) et leur historique
depuis 1958."""

import datetime as dt

from ninja import Router, Schema

from api.commun import (
    _decision,
    _decisions,
    _engagement,
    _engagements,
    _motion,
    _motions,
)
from api.schemas import (
    DecisionSortie,
    EngagementSortie,
    MotionSortie,
)
from donnees.contexte import Contexte
from donnees.models import (
    Correction,
)

router = Router()


class MotionHistoriqueSortie(Schema):
    date_depot: dt.date
    date_vote: dt.date | None
    majorite_requise: int | None
    voix_pour: int | None
    adoptee: bool


class FaitHistoriqueSortie(Schema):
    alinea: int
    legislature: int
    annee_parlementaire: str
    date: dt.date
    gouvernement: str
    texte: str
    auteurs: str
    budgetaire: bool | None
    motions: list[MotionHistoriqueSortie]
    corrige: bool
    url: str


def _detail_historique() -> list[dict]:
    """Engagements (avec leurs motions) et motions spontanées des législatures 1 à 14, lus dans les pages de
    l'Assemblée, du plus récent au plus ancien ; `corrige` : une correction datée s'applique."""
    from donnees.models import EngagementHistorique, MotionHistorique
    from donnees.sessions import annee_parlementaire

    corriges = set(
        Correction.objects.filter(entite__in=["EngagementHistorique", "MotionHistorique"]).values_list(
            "identifiant", flat=True
        )
    )

    def motion(m):
        champs = ("date_depot", "date_vote", "majorite_requise", "voix_pour", "adoptee")
        return {k: getattr(m, k) for k in champs}

    res = [
        {
            "alinea": 3, "legislature": e.legislature, "annee_parlementaire": annee_parlementaire(e.date),
            "date": e.date, "gouvernement": e.gouvernement, "texte": e.texte, "auteurs": "",
            "budgetaire": e.budgetaire, "motions": [motion(m) for m in e.motions.all()],
            "corrige": e.identifiant_source in corriges, "url": e.url_source,
        }
        for e in EngagementHistorique.objects.prefetch_related("motions")
    ] + [
        {
            "alinea": 2, "legislature": m.legislature,
            "annee_parlementaire": annee_parlementaire(m.date_depot), "date": m.date_depot,
            "gouvernement": m.premier_ministre, "texte": m.objet, "auteurs": m.auteurs,
            "budgetaire": None, "motions": [motion(m)], "corrige": m.identifiant_source in corriges,
            "url": m.url_source,
        }
        for m in MotionHistorique.objects.filter(alinea=2)
    ]  # fmt: skip
    return sorted(res, key=lambda x: x["date"], reverse=True)


@router.get("/historique-49", response=list[FaitHistoriqueSortie], tags=["détail"])
def historique_49(
    request, alinea: int | None = None, legislature: int | None = None, annee: str | None = None
):
    """Engagements de responsabilité (article 49, alinéa 3, avec leurs motions) et motions de censure
    spontanées (alinéa 2) de la 1re à la 14e législature (HI, pages G1 et G2, section « Depuis 1958 »), lus
    dans les pages de l'Assemblée nationale, du plus récent au plus ancien. Filtres : `alinea` (2, 3),
    `legislature`, `annee` parlementaire (« 1988-1989 »)."""
    return [
        x
        for x in _detail_historique()
        if (alinea is None or x["alinea"] == alinea)
        and (legislature is None or x["legislature"] == legislature)
        and (annee is None or x["annee_parlementaire"] == annee)
    ]


@router.get("/engagements", response=list[EngagementSortie], tags=["détail"])
def engagements(
    request, legislature: int | None = None, annee: str | None = None, session: str | None = None
):
    """Engagements 49.3 (indicateur I1), filtrables par législature, année parlementaire, session."""
    ctx = Contexte()
    return [_engagement(e, ctx) for e in _engagements(legislature, annee, session)]


@router.get("/motions", response=list[MotionSortie], tags=["détail"])
def motions(request, legislature: int | None = None, alinea: int | None = None):
    """Motions de censure (indicateur I2), avec scrutin, seuil et mode de rattachement."""
    ctx = Contexte()
    return [_motion(m, ctx) for m in _motions(legislature, alinea)]


@router.get("/decisions", response=list[DecisionSortie], tags=["détail"])
def decisions(
    request,
    legislature: int | None = None,
    nature: str | None = None,
    issue: str | None = None,
    annexes: bool = False,
):
    """Décisions DC du Conseil constitutionnel (indicateur I3). `nature` : DC03, DC04 ; DC01 = traités ;
    DC02 = règlements des assemblées."""
    return [_decision(d) for d in _decisions(legislature, nature, issue, annexes)]


@router.get("/traites", response=list[DecisionSortie], tags=["détail"])
def traites(request):
    """Décisions sur des traités (article 54), présentées à part, hors taux de censure."""
    return [_decision(d) for d in _decisions(None, "DC01", None, True)]
