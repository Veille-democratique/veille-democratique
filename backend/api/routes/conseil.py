"""Conseil constitutionnel : membres et nominations, reprises de dispositions censurées, décisions depuis
1959, cavaliers législatifs (C5)."""

import datetime as dt

from django.db.models import Count, Max, Min, Q
from django.db.models.fields.json import KT
from django.http import Http404
from ninja import Router, Schema

from api.commun import (
    _charger_detail_c5,
    _detail_lois,
)
from donnees.models import (
    DecisionCC,
    MembreConseil,
    NominationConseil,
    VoteCommissionNomination,
)
from donnees.sessions import annee_parlementaire

router = Router()


class MembreConseilSortie(Schema):
    nom: str
    qualite: str
    autorite_nomination: str
    date_debut_officielle: dt.date | None
    date_fin_officielle: dt.date | None
    source_officielle: str
    premiere_seance: dt.date | None
    derniere_seance: dt.date | None
    decisions: int
    presidences: int


@router.get("/conseil/membres", response=list[MembreConseilSortie], tags=["contexte"])
def membres_conseil(request):
    """Membres du Conseil constitutionnel qui ont siégé depuis 2010 (facteur confondant de H).

    Décisions où ils ont siégé, lues dans la formule « où siégeaient », et dates officielles du Conseil.
    """
    qs = MembreConseil.objects.annotate(
        premiere_seance=Min("presences__decision__date"),
        derniere_seance=Max("presences__decision__date"),
        decisions=Count("presences"),
        presidences=Count("presences", filter=~Q(presences__role="")),
    ).filter(decisions__gt=0)
    return list(qs.order_by("premiere_seance", "nom"))


class VoteCommissionSortie(Schema):
    chambre: str
    votants: int | None
    blancs_nuls: int | None
    exprimes: int | None
    pour: int | None
    contre: int | None
    url_source: str
    remarque: str


class NominationVotesSortie(Schema):
    nom: str
    autorite: str
    date: dt.date
    commissions: list[VoteCommissionSortie]
    exprimes: int | None
    pour: int | None
    contre: int | None
    seuil: int | None
    url_nomination: str


@router.get("/conseil/nominations/votes", response=list[NominationVotesSortie], tags=["contexte"])
def votes_nominations_conseil(request):
    """Votes des commissions des lois sur les nominations au Conseil constitutionnel depuis 2010.

    Une entrée par nomination : vote de chaque commission (une pour les nominations des présidents des
    assemblées, deux pour celles du Président de la République), puis leur addition. `seuil` : nombre de
    votes contre (trois cinquièmes des suffrages exprimés, arrondi à l'unité supérieure) à partir duquel la
    nomination n'aurait pas pu avoir lieu. Nombres vides : audition sans vote (février 2010). Relevé à la
    main dans les comptes rendus (`url_source`).
    """
    groupes: dict[tuple, dict] = {}
    for v in VoteCommissionNomination.objects.select_related("nomination"):
        g = groupes.setdefault(
            (v.nom, v.date),
            {
                "nom": v.nom,
                "autorite": v.autorite,
                "date": v.date,
                "commissions": [],
                "url_nomination": v.nomination.url_source if v.nomination else "",
            },
        )
        g["commissions"].append(v)
    res = []
    for g in groupes.values():
        avec_vote = [c for c in g["commissions"] if c.exprimes is not None]
        e = sum(c.exprimes for c in avec_vote) if avec_vote else None
        g["exprimes"] = e
        g["pour"] = sum(c.pour for c in avec_vote) if avec_vote else None
        g["contre"] = sum(c.contre for c in avec_vote) if avec_vote else None
        g["seuil"] = (3 * e + 4) // 5 if e is not None else None
        res.append(g)
    return res


class RubriqueFiche(Schema):
    rubrique: str
    sous_rubrique: str
    lignes: list[str]


class NominationSortie(Schema):
    nom: str
    qualite: str
    autorite: str
    titulaire: str
    date_nomination: dt.date | None
    date_debut: dt.date | None
    date_fin: dt.date | None
    texte_fonction: str
    texte_nomination: str
    observation: str
    url_source: str
    rubriques: int
    votes: list[NominationVotesSortie]


@router.get("/conseil/nominations", response=list[NominationSortie], tags=["contexte"])
def nominations_conseil(request):
    """Membres du Conseil constitutionnel depuis 1959, tels que le Conseil les publie.

    Nomination, autorité et personne qui l'exerçait à la date, fonctions, nombre de rubriques de la fiche
    (parcours : `/conseil/nominations/fiche`), et votes des commissions des lois depuis 2010 (même forme que
    `/conseil/nominations/votes`)."""
    votes: dict[int, list] = {}
    for g in votes_nominations_conseil(request):
        lien = next((c.nomination_id for c in g["commissions"] if c.nomination_id), None)
        if lien:
            votes.setdefault(lien, []).append(g)
    res = []
    for n in NominationConseil.objects.order_by("date_debut", "nom"):
        n.votes = votes.get(n.pk, [])
        n.rubriques = len(n.fiche)
        res.append(n)
    return res


class FicheSortie(Schema):
    nom: str
    url_source: str
    fiche: list[RubriqueFiche]


@router.get("/conseil/nominations/fiche", response=FicheSortie, tags=["contexte"])
def fiche_membre_conseil(request, membre: str):
    """Parcours d'un membre du Conseil constitutionnel, tel que sa fiche l'écrit.

    Rubriques dans l'ordre et avec les titres du Conseil. `membre` : chemin de la fiche, par exemple
    `/membres/jacques-mezard`."""
    n = NominationConseil.objects.filter(identifiant_source=membre).first()
    if n is None:
        raise Http404("Membre inconnu")
    return n


class DecisionC5Sortie(Schema):
    annee: str
    decision: str
    date: dt.date
    url: str
    loi: str
    loi_url: str
    legislature: int
    articles: dict[str, list[str]]
    total: int


class RepriseSortie(Schema):
    numero: str
    date: dt.date
    titre: str
    url: str
    statut: str
    phrase: str
    decisions_citees: list[str]


def _charger_reprises():
    """Décisions DC du fonds CONSTIT sur une disposition déjà censurée puis adoptée de nouveau
    (donnees/reprises.py ; docs/synthese/sources.md, fiche 4) : le filtre sur le texte se fait dans la
    base."""
    from collecte.models import EnregistrementBrut, Source
    from donnees import reprises

    bruts = (
        EnregistrementBrut.objects.filter(source=Source.CONSTIT, est_courant=True)
        .annotate(xml=KT("contenu__xml"))
        .filter(
            xml__contains="<NATURE>DC</NATURE>",
            xml__iregex="autorit[ée] (qui s.attache|de (la )?chose jug)",
        )
    )
    urls = {
        d.numero: d.url_source
        for d in DecisionCC.objects.filter(nature=DecisionCC.Nature.DC).only("numero", "url_source")
    }
    res = []
    for b in bruts:
        r = reprises.lire(reprises.texte(b.contenu["xml"]))
        if r is None:
            continue
        d = reprises.decision(b.contenu["xml"])
        res.append(
            {
                **d, **r, "date": dt.date.fromisoformat(d["date"]),
                "url": urls.get(d["numero"]) or f"https://www.legifrance.gouv.fr/cons/id/{b.identifiant_source}",
            }
        )  # fmt: skip
    return sorted(res, key=lambda x: x["date"], reverse=True)


@router.get("/conseil-constitutionnel/reprises", response=list[RepriseSortie], tags=["détail"])
def reprises_censures(request, statut: str | None = None):
    """Décisions DC sur une disposition déjà censurée puis adoptée de nouveau, depuis 1958 : reprise
    **jugée** (le Conseil écrit que la disposition méconnaît l'autorité de sa décision antérieure) ou
    **invoquée** (grief des requérants, écarté). Filtre : `statut` (jugee, invoquee)."""
    return [
        x
        for x in _detail_lois("I3", _charger_reprises, avec_lois=False, nom="I3/reprises")
        if statut is None or x["statut"] == statut
    ]


class DecisionDepuis1959Sortie(Schema):
    numero: str
    date: dt.date
    legislature: int
    annee_parlementaire: str
    nature: str
    titre: str
    solution: str
    censure: bool
    loi_numero: str
    url: str


# Liste jusqu'à la 14e législature : ensuite, la liste de chaque législature est dans la page C1
DERNIERE_LEG_LISTE_DEPUIS_1959 = 14


def _detail_depuis_1959() -> list[dict]:
    """Décisions DC sur une loi ordinaire ou organique, de la 1re à la 14e législature (HC) : table à part
    jusqu'au 18/06/2002, `DecisionCC` ensuite ; du plus récent au plus ancien."""
    from donnees.models import DecisionHistoriqueCC

    natures = {"DC04": "loi ordinaire", "DC03": "loi organique"}
    filtre = {"nature_qualifiee__in": list(natures), "annexe": ""}
    anciennes = DecisionHistoriqueCC.objects.filter(**filtre)
    recentes = DecisionCC.objects.filter(
        nature="DC", legislature_id__lte=DERNIERE_LEG_LISTE_DEPUIS_1959, **filtre
    ).select_related("loi")
    res = [
        {
            "numero": d.numero, "date": d.date, "legislature": d.legislature,
            "annee_parlementaire": annee_parlementaire(d.date), "nature": natures[d.nature_qualifiee],
            "titre": d.titre, "solution": d.solution_brute,
            "censure": d.issue_principale in ("nc_partielle", "nc_totale"), "loi_numero": d.loi_numero,
            "url": d.url_cc or d.url_source,
        }
        for d in anciennes
    ] + [
        {
            "numero": d.numero, "date": d.date, "legislature": d.legislature_id,
            "annee_parlementaire": annee_parlementaire(d.date), "nature": natures[d.nature_qualifiee],
            "titre": d.titre, "solution": d.solution_brute,
            "censure": d.issue_principale in ("nc_partielle", "nc_totale"),
            "loi_numero": d.loi.numero if d.loi else "", "url": d.url_cc or d.url_source,
        }
        for d in recentes
    ]  # fmt: skip
    return sorted(res, key=lambda x: (x["date"], x["numero"]), reverse=True)


@router.get("/conseil-constitutionnel/depuis-1959", response=list[DecisionDepuis1959Sortie], tags=["détail"])
def decisions_depuis_1959(
    request,
    legislature: int | None = None,
    annee: str | None = None,
    censure: bool | None = None,
    nature: str | None = None,
):
    """Décisions du Conseil constitutionnel en contrôle a priori (DC) sur une loi ordinaire ou organique, de
    la 1re à la 14e législature (HC, page C1, section « Depuis 1959 »), du plus récent au plus ancien.
    Censure : non-conformité totale ou partielle, quel qu'en soit le motif. Filtres : `legislature`, `annee`
    parlementaire (« 1985-1986 »), `censure`, `nature` (« loi ordinaire », « loi organique »)."""
    return [
        x
        for x in _detail_depuis_1959()
        if (legislature is None or x["legislature"] == legislature)
        and (annee is None or x["annee_parlementaire"] == annee)
        and (censure is None or x["censure"] == censure)
        and (nature is None or x["nature"] == nature)
    ]


@router.get("/conseil-constitutionnel/cavaliers", response=list[DecisionC5Sortie], tags=["détail"])
def decisions_c5(request, legislature: int | None = None, annee: str | None = None):
    """Décisions DC depuis 2010 avec au moins un article censuré comme cavalier législatif, cavalier financier
    ou social, ou pour la règle de l'entonnoir (C5), articles par catégorie. Filtres : `legislature` de la
    décision (13 à 17), `annee` parlementaire (ex. 2018-2019). Mêmes filtres que le calcul de C5."""
    decisions = _detail_lois("C5", _charger_detail_c5, avec_lois=False)
    return [
        x
        for x in decisions
        if (legislature is None or x["legislature"] == legislature) and (annee is None or x["annee"] == annee)
    ]
