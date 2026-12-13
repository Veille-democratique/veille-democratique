"""API publique en lecture de l'observatoire (Django Ninja). Documentation OpenAPI : /api/docs.

Toutes les réponses sont sourcées : identifiant et lien vers la source primaire quand ils existent,
date de dernière vérification, méthode et lot de calcul pour les indicateurs.
"""

import csv
import datetime as dt
import re
from collections import Counter
from decimal import Decimal

from django.db.models import Count, Max, Min, Q
from django.http import Http404, HttpResponse
from ninja import NinjaAPI, Schema
from ninja.errors import HttpError

from donnees.contexte import Contexte, nom_gouvernement
from donnees.models import (
    AppartenanceGroupe,
    AppartenanceGroupeSenat,
    Correction,
    DecisionCC,
    Depute,
    Engagement493,
    Gouvernement,
    GroupePolitique,
    GroupeSenat,
    Legislature,
    LibelleGroupeSenat,
    Loi,
    LoiTheme,
    MembreConseil,
    MotionCensure,
    NominationConseil,
    Theme,
    VoteCommissionNomination,
)
from donnees.sessions import annee_parlementaire
from indicateurs.models import DefinitionIndicateur, ResultatIndicateur

api = NinjaAPI(
    title="Veille démocratique — API",
    version="0.2.0",
    description="Données publiques et sourcées sur les décisions de l'Assemblée nationale et du Conseil "
    "constitutionnel, et sur les mots des débats de l'Assemblée et du Sénat. Licence des données : "
    "voir la page de méthodologie (DILA, Assemblée nationale, Sénat).",
)

api.add_router("/listes", "listes.api.router")
api.add_router("/listes/propositions", "listes.propositions.router")


# ---------- schémas ----------


class Sante(Schema):
    statut: str
    version: str


class LegislatureSortie(Schema):
    numero: int
    date_debut: dt.date
    date_fin: dt.date | None


class Definition(Schema):
    code: str
    version: int
    date: dt.date
    intitule: str
    texte_methode: str
    reference_journal: str


class CollecteUtilisee(Schema):
    source: str
    nom_fichier: str
    date_collecte: dt.datetime
    md5_calcule: str
    url: str


class Valeur(Schema):
    periode_type: str
    periode: str
    ventilation: str
    valeur: Decimal
    numerateur: int | None
    denominateur: int | None
    # jalon 2 : série (QPC citant la loi / avec rattachements probables), marge de Wilson, partie QPC tronquée
    serie: str = ""
    borne_basse: Decimal | None = None
    borne_haute: Decimal | None = None
    incomplet: bool = False


class ResultatsIndicateur(Schema):
    definition: Definition
    lot: str
    date_calcul: dt.datetime
    collectes: list[CollecteUtilisee]
    valeurs: list[Valeur]


class Source(Schema):
    identifiant: str
    url: str
    verifie_le: dt.datetime


class ThemeSortie(Schema):
    """Thème attribué par le Sénat (data.senat.fr, promulguees.csv)."""

    slug: str
    libelle: str


class EngagementSortie(Schema):
    uid: str
    date: dt.date
    legislature: int
    annee_parlementaire: str
    session: str
    budgetaire: bool
    lecture: str
    texte: str | None
    texte_url: str | None
    texte_uid: str | None
    lois: list[str]
    nombre_motions: int
    themes: list[ThemeSortie]
    gouvernement: str | None
    sieges_hors_opposition: int | None
    groupes_hors_opposition: list[str]
    source: Source


class ScrutinSortie(Schema):
    uid: str
    numero: int
    url: str
    date: dt.date
    sort: str
    pour: int
    seuil: int | None
    ecart_au_seuil: int | None


class MotionSortie(Schema):
    identifiant: str
    date_depot: dt.date
    legislature: int
    annee_parlementaire: str
    alinea: int
    statut: str
    engagement: str | None
    rattachement_engagement: str
    scrutin: ScrutinSortie | None
    rattachement_scrutin: str
    gouvernement: str | None
    sieges_hors_opposition: int | None
    groupes_hors_opposition: list[str]
    source: Source


class DecisionSortie(Schema):
    numero: str
    titre: str
    ecli: str
    date: dt.date
    legislature: int
    annee_parlementaire: str
    nature: str
    issue: str
    reserves: bool
    solution_source: str
    annexe: str
    loi: str | None
    loi_titre: str | None
    loi_url: str | None
    url: str
    themes: list[ThemeSortie]
    source: Source


class DeputeSortie(Schema):
    uid: str
    civilite: str
    prenom: str
    nom: str
    groupe: str
    qualite: str
    place_hemicycle: int | None
    circonscription: str
    url: str


class GroupeEffectif(Schema):
    uid: str
    libelle: str
    abrege: str
    couleur: str
    effectif: int
    place_moyenne: float | None


class GouvernementSortie(Schema):
    uid: str
    nom: str
    date_debut: dt.date
    date_fin: dt.date | None


class GroupeSenatEffectif(Schema):
    code: str
    abrege: str
    libelle: str
    effectif: int
    membres: int
    apparentes: int
    rattaches: int


class SenateurSortie(Schema):
    matricule: str
    civilite: str
    prenom: str
    nom: str
    groupe: str
    qualite: str
    url: str


class CorrectionSortie(Schema):
    entite: str
    identifiant: str
    champ: str
    valeur_source: str
    valeur_retenue: str
    justification: str
    preuve: str


# ---------- utilitaires ----------


def _themes(loi) -> list[dict]:
    """Thèmes du Sénat d'une loi (requêtes préchargées : prefetch_related « themes_senat__theme »)."""
    if loi is None:
        return []
    return sorted(
        ({"slug": t.theme.slug, "libelle": t.theme.libelle} for t in loi.themes_senat.all()),
        key=lambda t: t["libelle"],
    )


def _source(fait) -> dict:
    return {
        "identifiant": fait.identifiant_source,
        "url": fait.url_source,
        "verifie_le": fait.date_verification,
    }


def _contexte(ctx: Contexte | None, jour: dt.date) -> dict:
    """Gouvernement en place et sièges des groupes non déclarés d'opposition (donnees/contexte.py)."""
    c = (ctx or Contexte()).a_la_date(jour)
    return {k: c[k] for k in ("gouvernement", "sieges_hors_opposition", "groupes_hors_opposition")}


def _engagement(e: Engagement493, ctx: Contexte | None = None) -> dict:
    return {
        "uid": e.uid,
        "date": e.date,
        "legislature": e.dossier_engagement.legislature_id,
        "annee_parlementaire": e.session.annee_parlementaire,
        "session": e.session.type,
        "budgetaire": e.budgetaire,
        "lecture": e.lecture,
        "texte": e.dossier_texte.titre if e.dossier_texte else None,
        "texte_url": e.dossier_texte.url_source or None if e.dossier_texte else None,
        "texte_uid": e.dossier_texte.uid if e.dossier_texte else None,
        # Numéros des lois promulguées issues du texte (vide si le texte n'a pas abouti)
        "lois": sorted(lo.numero for lo in e.dossier_texte.loi_set.all()) if e.dossier_texte else [],
        "nombre_motions": e.nb_motions if hasattr(e, "nb_motions") else e.motions.count(),
        # Thèmes de toutes les lois issues du texte (un dossier peut en produire plusieurs ; revue n° 5, M3)
        "themes": sorted(
            {t["slug"]: t for lo in e.dossier_texte.loi_set.all() for t in _themes(lo)}.values(),
            key=lambda t: t["libelle"],
        )
        if e.dossier_texte
        else [],
        **_contexte(ctx, e.date),
        "source": _source(e),
    }


def _motion(m: MotionCensure, ctx: Contexte | None = None) -> dict:
    s = m.scrutin
    return {
        "identifiant": m.identifiant,
        "date_depot": m.date_depot,
        "legislature": m.dossier.legislature_id,
        "annee_parlementaire": annee_parlementaire(m.date_depot),
        "alinea": m.alinea,
        "statut": m.statut,
        "engagement": m.engagement.uid if m.engagement else None,
        "rattachement_engagement": m.mode_rattachement_engagement,
        "scrutin": {
            "uid": s.uid,
            "numero": s.numero,
            "url": s.url_source,
            "date": s.date,
            "sort": s.sort,
            "pour": s.pour,
            "seuil": s.seuil,
            "ecart_au_seuil": (s.seuil - s.pour) if s.seuil is not None else None,
        }
        if s
        else None,
        "rattachement_scrutin": m.mode_rattachement_scrutin,
        **_contexte(ctx, m.date_depot),
        "source": _source(m),
    }


def _decision(d: DecisionCC) -> dict:
    return {
        "numero": d.numero,
        "titre": d.titre,
        "ecli": d.ecli,
        "date": d.date,
        "legislature": d.legislature_id,
        "annee_parlementaire": annee_parlementaire(d.date),
        "nature": d.nature_qualifiee,
        "issue": d.issue_principale,
        "reserves": d.reserves,
        "solution_source": d.solution_brute,
        "annexe": d.annexe,
        "loi": d.loi.numero if d.loi else None,
        "loi_titre": d.loi.titre if d.loi else None,
        "loi_url": (d.loi.url_legifrance or None) if d.loi else None,
        "url": d.url_cc,
        "themes": _themes(d.loi),
        "source": _source(d),
    }


def _engagements(legislature, annee, session):
    qs = (
        Engagement493.objects.select_related("dossier_engagement", "dossier_texte", "session")
        .prefetch_related("dossier_texte__loi_set__themes_senat__theme")
        .annotate(nb_motions=Count("motions"))  # une seule requête (revue n° 6, S3)
        .order_by("date")
    )
    if legislature:
        qs = qs.filter(dossier_engagement__legislature_id=legislature)
    if annee:
        qs = qs.filter(session__annee_parlementaire=annee)
    if session:
        qs = qs.filter(session__type=session)
    return qs


def _motions(legislature, alinea):
    qs = MotionCensure.objects.select_related("dossier", "engagement", "scrutin").order_by("date_depot")
    if legislature:
        qs = qs.filter(dossier__legislature_id=legislature)
    if alinea:
        qs = qs.filter(alinea=alinea)
    return qs


def _decisions(legislature, nature, issue, annexes):
    qs = (
        DecisionCC.objects.filter(nature=DecisionCC.Nature.DC)  # les QPC (jalon 2) ont leurs propres pages
        .select_related("loi")
        .prefetch_related("loi__themes_senat__theme")
        .order_by("date", "numero")
    )
    if legislature:
        qs = qs.filter(legislature_id=legislature)
    if nature:
        qs = qs.filter(nature_qualifiee=nature)
    if issue:
        qs = qs.filter(issue_principale=issue)
    if not annexes:
        qs = qs.filter(annexe="")
    return qs


# ---------- points d'accès ----------


# Point d'entrée de l'API (02/12/2026) : `/api/` répondait 404, et c'est là que ChatGPT s'est arrêté le 28/11
# (journal d'accès). Les assistants d'IA n'ouvrent que des adresses écrites en entier : on les écrit ici, avec
# un filtre de période qui garde les réponses légères.
PERIODE_PAR_INDICATEUR = {
    "I1": "legislature",
    "I2": "legislature",
    "I3": "legislature",
    "H": "legislature",
    "C1": "legislature",
    "C3a": "annee_promulgation",
    "C3b": "legislature",
    "C5": "legislature",
    "FC": "legislature",
    "DS": "annee",
    "OR": "annee",
    "PA": "legislature",
    "RE": "annee",
    "HI": "legislature",
    "HC": "legislature",
}


@api.get("/", include_in_schema=False)
def accueil(request):
    """Adresses complètes des points d'entrée, prêtes à ouvrir."""
    u = request.build_absolute_uri
    publiees = DefinitionIndicateur.objects.filter(code__in=METHODES_PUBLIEES).order_by("version")
    definitions = {d.code: d.intitule for d in publiees}  # dernière version de chaque indicateur
    return {
        "site": "Veille démocratique, site citoyen non officiel",
        "documentation": u("/api/docs"),
        "openapi": u("/api/openapi.json"),
        "presentation_pour_les_assistants": u("/llms.txt"),
        "catalogue_des_indicateurs": u("/api/indicateurs"),
        "indicateurs": [
            {
                "code": c,
                "intitule": definitions[c],
                "resultats": u(f"/api/indicateurs/{c}?periode_type={PERIODE_PAR_INDICATEUR[c]}"),
                "csv": u(f"/api/export/indicateurs/{c}.csv"),
            }
            for c in METHODES_PUBLIEES
            if c in definitions
        ],
        "faits": {
            "engagements_49_3": u("/api/engagements"),
            "motions_de_censure": u("/api/motions"),
            "decisions_du_conseil_constitutionnel": u("/api/decisions"),
            "listes_de_mots": u("/api/listes/resume"),
            "corrections": u("/api/corrections"),
            "collectes": u("/api/collectes"),
        },
    }


@api.get("/sante", response=Sante, tags=["système"])
def sante(request):
    """Vérifie que l'API répond (supervision)."""
    return {"statut": "ok", "version": api.version}


@api.get("/legislatures", response=list[LegislatureSortie], tags=["référentiel"])
def legislatures(request):
    """Législatures connues, dates de début et de fin (fin absente pour la législature en cours)."""
    return list(Legislature.objects.order_by("numero"))


# Indicateurs publiés. Jalon 2 : ouverts page par page sur la branche d'intégration `jalon2`, publiée en une
# fois (décision du porteur du 14/11/2026) ; les autres restent hors de l'API
PUBLIES = ("I1", "I2", "I3", "H", "C1", "C3a", "C3b", "C5", "FC", "DS", "OR", "PA", "RE", "HI", "HC")
# Méthodes publiées avant les résultats (définitions du jalon 2, § 1 : question, définitions et
# facteurs confondants sont publiés avant les séries) : définitions seules, résultats toujours en 404
METHODES_PUBLIEES = PUBLIES


def _code(code: str) -> str:
    """Code d'indicateur sans tenir compte de la casse (« c3a », « C3A » → « C3a »)."""
    return {c.upper(): c for c in METHODES_PUBLIEES}.get(code.upper(), code)


@api.get("/indicateurs", response=list[Definition], tags=["indicateurs"])
def indicateurs(request):
    """Définitions en vigueur (dernière version de chaque indicateur), texte de méthode inclus."""
    return [
        DefinitionIndicateur.objects.filter(code=c).first()
        for c in METHODES_PUBLIEES
        if DefinitionIndicateur.objects.filter(code=c).exists()
    ]


@api.get("/indicateurs/{code}", response=ResultatsIndicateur, tags=["indicateurs"])
def indicateur(request, code: str, periode_type: str | None = None, periode: str | None = None):
    """Résultats du dernier calcul de l'indicateur (codes : /api/indicateurs), avec la méthode et les
    collectes utilisées.

    Filtres : `periode_type` (legislature, annee_parlementaire, session, legislature_annee,
    legislature_session) et `periode` (ex. 17, 2024-2025, 17/2024-2025, 17/2024-2025/ordinaire).
    """
    dernier = (
        ResultatIndicateur.objects.filter(definition__code=_code(code)).order_by("-date_calcul").first()
        if _code(code) in PUBLIES
        else None
    )
    if dernier is None:
        raise Http404("Indicateur inconnu ou non calculé")
    valeurs = ResultatIndicateur.objects.filter(lot=dernier.lot, definition=dernier.definition)
    if periode_type:
        valeurs = valeurs.filter(periode_type=periode_type)
    if periode:
        valeurs = valeurs.filter(periode=periode)
    return {
        "definition": dernier.definition,
        "lot": str(dernier.lot),
        "date_calcul": dernier.date_calcul,
        "collectes": list(dernier.collectes.all()),
        "valeurs": list(valeurs.order_by("periode_type", "periode", "ventilation")),
    }


@api.get("/indicateurs/{code}/production", tags=["indicateurs"])
def production(request, code: str):
    """Comment le chiffre est produit : fichiers sources (adresse, MD5, date), volumes bruts, faits retenus
    et écartés, corrections, résultats figés, code Python du calcul tel qu'il est exécuté (version déployée).
    """
    from indicateurs.production import SOURCES
    from indicateurs.production import production as parcours

    if code.upper() not in SOURCES:
        raise Http404("Indicateur inconnu")
    return parcours(code)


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


@api.get("/conseil/membres", response=list[MembreConseilSortie], tags=["contexte"])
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


@api.get("/conseil/nominations/votes", response=list[NominationVotesSortie], tags=["contexte"])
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


@api.get("/conseil/nominations", response=list[NominationSortie], tags=["contexte"])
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


@api.get("/conseil/nominations/fiche", response=FicheSortie, tags=["contexte"])
def fiche_membre_conseil(request, membre: str):
    """Parcours d'un membre du Conseil constitutionnel, tel que sa fiche l'écrit.

    Rubriques dans l'ordre et avec les titres du Conseil. `membre` : chemin de la fiche, par exemple
    `/membres/jacques-mezard`."""
    n = NominationConseil.objects.filter(identifiant_source=membre).first()
    if n is None:
        raise Http404("Membre inconnu")
    return n


class SourceLegifrance(Schema):
    url: str
    consulte_le: str


class CensureLoiSortie(Schema):
    legifrance: list[SourceLegifrance] = []
    decision: str
    nature: str
    date: dt.date
    url: str
    paragraphes: str
    articles: list[str]
    familles: list[int]
    rattachement: str
    a_5_ans: bool


class LoiCensureeSortie(Schema):
    numero: str | None
    titre: str
    nature: str = ""
    date: dt.date
    promulguee: bool
    url: str
    legislature: int
    comptes: list[str]
    censures: list[CensureLoiSortie]


_LOIS_CENSUREES = {}  # {lot du dernier calcul de C1 : liste} : recalculée après chaque calcul


def _lois_censurees():
    from indicateurs import c1
    from indicateurs.calcul import _Legislatures

    dernier = ResultatIndicateur.objects.filter(definition__code="C1").order_by("-date_calcul").first()
    cle_cache = str(dernier.lot) if dernier else ""
    if cle_cache not in _LOIS_CENSUREES:
        censures, lois, _ = c1.charger()
        legs = _Legislatures()

        def legislature(loi):
            leg = legs.a_la_date(loi.date)
            return leg if leg in c1.LEGISLATURES else None

        detail = c1.detail_lois(censures, lois, legislature)
        objets = Loi.objects.in_bulk([int(x["cle"]) for x in detail if x["cle"].isdigit()])
        decisions = {
            f"dc:{d.numero}": d for d in DecisionCC.objects.filter(numero__in=[x["cle"][3:] for x in detail])
        }
        for x in detail:
            loi = objets.get(int(x["cle"])) if x["cle"].isdigit() else None
            if loi is not None:
                x.update(
                    numero=loi.numero,
                    titre=loi.titre,
                    nature=loi.nature,
                    url=loi.url_legifrance or loi.url_source,
                )
            else:  # loi déférée censurée en totalité, jamais promulguée : titre lu dans la décision
                d = decisions.get(x["cle"])
                x.update(numero=None, titre=d.titre if d else "", url=d.url_cc if d else "")
        _LOIS_CENSUREES.clear()
        _LOIS_CENSUREES[cle_cache] = detail
    return _LOIS_CENSUREES[cle_cache]


@api.get("/droits-et-libertes/lois", response=list[LoiCensureeSortie], tags=["détail"])
def lois_censurees_au_fond(request, legislature: int | None = None):
    """Lois comptées par C1 et H : au moins une disposition censurée au fond depuis 2010, avec chaque censure
    (décision, paragraphes, articles, familles, mode de rattachement, QPC dans les 5 ans).

    `comptes` : cases des résultats où la loi est comptée (« série|contrôle|famille », famille « h » pour H),
    lues dans les ensembles mêmes du calcul. Filtre : `legislature` (13 à 17).
    """
    if "H" not in PUBLIES:
        raise Http404("Indicateur non publié")
    lois = _lois_censurees()
    return [x for x in lois if legislature is None or x["legislature"] == legislature]


class QpcCiteeSortie(Schema):
    decision: str
    date: dt.date
    url: str
    mode: str


class LoiC3aSortie(Schema):
    numero: str | None
    titre: str
    nature: str
    url: str
    date: dt.date
    statut: dict[str, str]
    qpc: list[QpcCiteeSortie]


class CensureC3bSortie(Schema):
    legifrance: list[SourceLegifrance] = []
    decision: str
    date: dt.date
    url: str
    mode: str
    changement: bool
    articles: list[str]


class LoiC3bSortie(Schema):
    numero: str | None
    titre: str
    nature: str
    url: str
    date: dt.date
    epoque: str
    categories: dict[str, str]
    censures: list[CensureC3bSortie]


_DETAILS = {}  # {(code, lot du dernier calcul) : liste} : recalculée après chaque calcul


def _detail_lois(code, charger, avec_lois=True, nom=""):
    """Liste des lois d'un indicateur avec titre et adresse, gardée jusqu'au calcul suivant (`nom` : seconde
    liste du même indicateur, comme les habilitations de OR)."""
    dernier = ResultatIndicateur.objects.filter(definition__code=code).order_by("-date_calcul").first()
    cle = (nom or code, str(dernier.lot) if dernier else "")
    if cle not in _DETAILS:
        detail = charger()
        objets = Loi.objects.in_bulk([x["cle"] for x in detail]) if avec_lois else {}
        for x in detail if avec_lois else ():
            loi = objets[x["cle"]]
            x.update(
                numero=loi.numero, titre=loi.titre, nature=loi.nature, date=loi.date_promulgation,
                url=loi.url_legifrance or loi.url_source,
            )  # fmt: skip
        for k in [k for k in _DETAILS if k[0] == cle[0]]:
            del _DETAILS[k]
        _DETAILS[cle] = detail
    return _DETAILS[cle]


@api.get("/droits-et-libertes/lois-jamais-examinees", response=list[LoiC3aSortie], tags=["détail"])
def lois_c3a(request, annee: int | None = None):
    """Lois de C3a (lois ordinaires depuis 2010), leur statut dans chaque série, les QPC qui les désignent.

    `statut` : {« série|horizon »: « dc », « qpc » ou « jamais »}, horizon « 5ans » ou vide (à la date du
    calcul), mêmes règles que le calcul. Filtre : `annee` de promulgation.
    """
    if "C3a" not in PUBLIES:
        raise Http404("Indicateur non publié")
    from indicateurs.c3 import charger_detail_c3a

    lois = _detail_lois("C3a", charger_detail_c3a)
    return [x for x in lois if annee is None or x["date"].year == annee]


@api.get("/droits-et-libertes/lois-censurees-qpc", response=list[LoiC3bSortie], tags=["détail"])
def lois_c3b(request, epoque: str | None = None):
    """Lois de C3b (censurées au fond en QPC) : époque, catégorie dans chaque série (`categories` {série:
    « jamais_deferees », « deferees_non_examinee » ou « deferees_changement_circonstances »}), censures QPC.
    Filtre : `epoque` (avant_1959, 1959_1974, 1974_2009, depuis_2010)."""
    if "C3b" not in PUBLIES:
        raise Http404("Indicateur non publié")
    from indicateurs.c3 import charger_detail_c3b

    lois = _detail_lois("C3b", charger_detail_c3b)
    return sorted(
        (x for x in lois if epoque is None or x["epoque"] == epoque), key=lambda x: (x["date"], x["cle"])
    )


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


def _charger_detail_c5():
    from indicateurs import c1, c5
    from indicateurs.calcul import _Legislatures

    legs = _Legislatures()

    def legislature(jour):
        leg = legs.a_la_date(jour)
        return leg if leg in c1.LEGISLATURES else None

    detail = c5.detail(*c5.charger(), legislature)
    decisions = DecisionCC.objects.select_related("loi").in_bulk([x["cle"] for x in detail])
    for x in detail:
        d = decisions[x["cle"]]
        x.update(
            annee=annee_parlementaire(x["date"]),
            decision=f"{d.numero} DC", url=d.url_cc, loi=d.loi.titre if d.loi else d.titre, loi_id=d.loi_id,
            loi_url=(d.loi.url_legifrance or d.loi.url_source) if d.loi else "",
        )  # fmt: skip
    return detail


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

    bruts = EnregistrementBrut.objects.filter(source=Source.CONSTIT, est_courant=True).extra(
        where=["contenu->>'xml' LIKE %s", "contenu->>'xml' ~* %s"],
        params=["%<NATURE>DC</NATURE>%", "autorit[ée] (qui s.attache|de (la )?chose jug)"],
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


@api.get("/conseil-constitutionnel/reprises", response=list[RepriseSortie], tags=["détail"])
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


def _historique_cc_publie():
    if "HC" not in PUBLIES:
        raise Http404("Indicateur non publié")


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


@api.get("/conseil-constitutionnel/depuis-1959", response=list[DecisionDepuis1959Sortie], tags=["détail"])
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
    _historique_cc_publie()
    return [
        x
        for x in _detail_depuis_1959()
        if (legislature is None or x["legislature"] == legislature)
        and (annee is None or x["annee_parlementaire"] == annee)
        and (censure is None or x["censure"] == censure)
        and (nature is None or x["nature"] == nature)
    ]


@api.get("/conseil-constitutionnel/cavaliers", response=list[DecisionC5Sortie], tags=["détail"])
def decisions_c5(request, legislature: int | None = None, annee: str | None = None):
    """Décisions DC depuis 2010 avec au moins un article censuré comme cavalier législatif, cavalier financier
    ou social, ou pour la règle de l'entonnoir (C5), articles par catégorie. Filtres : `legislature` de la
    décision (13 à 17), `annee` parlementaire (ex. 2018-2019). Mêmes filtres que le calcul de C5."""
    if "C5" not in PUBLIES:
        raise Http404("Indicateur non publié")
    decisions = _detail_lois("C5", _charger_detail_c5, avec_lois=False)
    return [
        x
        for x in decisions
        if (legislature is None or x["legislature"] == legislature) and (annee is None or x["annee"] == annee)
    ]


class GroupementSortie(Schema):
    nom: str
    nature: str


class RecoursSortie(Schema):
    numero: str
    url: str
    date: dt.date
    refere: bool
    formation: str
    solution: str
    rattachement: str
    ecli: str


class DecretDissolutionSortie(Schema):
    cid: str
    date: dt.date
    date_publication: dt.date | None
    nor: str
    titre: str
    url: str
    fondement: str
    alineas: list[str]
    noms_lus: bool
    groupements: list[GroupementSortie]
    recours: list[RecoursSortie]


def _detail_dissolutions():
    from indicateurs import dissolutions

    return dissolutions.detail(dissolutions.charger()[0])


@api.get("/dissolutions", response=list[DecretDissolutionSortie], tags=["détail"])
def decrets_dissolution(request, annee: int | None = None, fondement: str | None = None):
    """Décrets de dissolution d'associations et de groupements de fait depuis 2000 (DS, code public G4),
    du plus récent au plus ancien, avec les groupements dissous et les décisions du Conseil d'État qui les
    jugent. Filtres : `annee` du décret ; `fondement` (csi, loi_1936, sport)."""
    if "DS" not in PUBLIES:
        raise Http404("Indicateur non publié")
    decrets = _detail_lois("DS", _detail_dissolutions, avec_lois=False)
    return [
        x
        for x in decrets
        if (annee is None or x["date"].year == annee) and (fondement is None or x["fondement"] == fondement)
    ]


class RatificationSortie(Schema):
    loi_numero: str
    loi_date: dt.date | None
    loi_titre: str
    article: str
    url: str


class OrdonnanceSortie(Schema):
    numero: str
    date: dt.date
    date_publication: dt.date | None
    nor: str
    titre: str
    url: str
    fondement: str
    ratifiee_dans_le_delai: bool
    ratification: RatificationSortie | None


class HabilitationSortie(Schema):
    loi_numero: str
    loi_date: dt.date | None
    loi_titre: str
    article: str
    url: str


def _detail_ordonnances():
    from indicateurs import ordonnances

    return ordonnances.detail(ordonnances.charger()[0])


def _detail_habilitations():
    from indicateurs import ordonnances

    return ordonnances.detail_habilitations(ordonnances.charger()[1])


def _ordonnances_publiees():
    if "OR" not in PUBLIES:
        raise Http404("Indicateur non publié")


@api.get("/ordonnances", response=list[OrdonnanceSortie], tags=["détail"])
def ordonnances_article_38(request, annee: int | None = None, fondement: str | None = None):
    """Ordonnances de l'article 38 et de l'article 74-1 depuis 2000 (OR, code public G5), de la plus récente
    à la plus ancienne, avec la loi qui les ratifie expressément. Filtres : `annee` de l'ordonnance ;
    `fondement` (38, 74-1)."""
    _ordonnances_publiees()
    return [
        x
        for x in _detail_lois("OR", _detail_ordonnances, avec_lois=False)
        if (annee is None or x["date"].year == annee) and (fondement is None or x["fondement"] == fondement)
    ]


class LoiProcedureAccelereeSortie(Schema):
    numero: str | None
    date: dt.date
    titre: str
    url: str
    nature: str
    legislature: int
    annee_parlementaire: str
    categorie: str
    date_procedure_acceleree: dt.date | None
    dossier_url: str


def _detail_procedure_acceleree():
    from indicateurs import procedure_acceleree as pa

    lois, legislatures = pa.charger()
    res = []
    for loi in lois:
        leg = pa.legislature_a_la_date(legislatures, loi.date_promulgation)
        if leg not in pa.LEGISLATURES:
            continue
        res.append(
            {
                "cle": loi.pk,
                "legislature": leg,
                "annee_parlementaire": annee_parlementaire(loi.date_promulgation),
                "categorie": pa.classer(loi),
                "date_procedure_acceleree": loi.dossier.date_procedure_acceleree if loi.dossier else None,
                "dossier_url": loi.dossier.url_source if loi.dossier else "",
            }
        )
    return res


class RecoursArticle44Sortie(Schema):
    date: dt.date
    legislature: int
    alinea: int
    texte: str
    dossier: str
    dossier_url: str
    seances: list[str]
    comptes_rendus: list[str]
    auteur: str
    objet: str


class ComptesArticle44Sortie(Schema):
    legislature: int
    alinea_2: int
    alinea_3: int


class Article44Sortie(Schema):
    corpus_jusquau: dt.date
    comptes: list[ComptesArticle44Sortie]
    recours: list[RecoursArticle44Sortie]


@api.get("/article-44", response=Article44Sortie, tags=["détail"])
def recours_article_44(request):
    """G8 : recours du Gouvernement à l'article 44, alinéas 2 et 3, de la Constitution, à l'Assemblée
    nationale, lus dans les comptes rendus des séances (registre, un recours par texte et par jour), avec le
    compte par législature et la date jusqu'à laquelle les comptes rendus ont été lus."""
    from indicateurs import article44

    return {
        "corpus_jusquau": article44.CORPUS_JUSQUAU,
        "comptes": article44.comptes(),
        "recours": article44.recours(),
    }


class OrdonnanceArticle47Sortie(Schema):
    numero: str
    date: dt.date
    titre: str
    url: str


class Articles47Sortie(Schema):
    lu_jusquau: dt.date | None
    ordonnances: list[OrdonnanceArticle47Sortie]


@api.get("/articles-47", response=Articles47Sortie, tags=["détail"])
def ordonnances_articles_47(request):
    """Lois de finances ou de financement de la sécurité sociale mises en vigueur par ordonnance (articles 47
    et 47-1 de la Constitution), lues dans le Journal officiel depuis 1959, et date du dernier fichier du
    Journal officiel lu. Liste vide : aucune."""
    from indicateurs import articles47

    return {"lu_jusquau": articles47.lu_jusquau(), "ordonnances": articles47.ordonnances()}


@api.get("/procedure-acceleree", response=list[LoiProcedureAccelereeSortie], tags=["détail"])
def lois_procedure_acceleree(request, legislature: int | None = None, annee: str | None = None):
    """Lois promulguées depuis la 15e législature (PA, code public G7), de la plus récente à la plus ancienne,
    avec leur catégorie : `acceleree`, `non_acceleree`, `sans_dossier` (procédure inconnue), ou écartée
    (`ecartees_traites`, `ecartees_finances`, `ecartees_constitutionnelles`). Filtres : `legislature`,
    `annee` (année parlementaire, « 2022-2023 »)."""
    if "PA" not in PUBLIES:
        raise Http404("Indicateur non publié")
    lignes = _detail_lois("PA", _detail_procedure_acceleree)
    return sorted(
        (
            x
            for x in lignes
            if (legislature is None or x["legislature"] == legislature)
            and (annee is None or x["annee_parlementaire"] == annee)
        ),
        key=lambda x: x["date"],
        reverse=True,
    )


@api.get("/ordonnances/habilitations", response=list[HabilitationSortie], tags=["détail"])
def habilitations_ordonnances(request, annee: int | None = None):
    """Articles de loi qui autorisent le Gouvernement à prendre des ordonnances (article 38), depuis 2000,
    du plus récent au plus ancien. Filtre : `annee` de la loi."""
    _ordonnances_publiees()
    return [
        x
        for x in _detail_lois("OR", _detail_habilitations, avec_lois=False, nom="OR/habilitations")
        if annee is None or (x["loi_date"] and x["loi_date"].year == annee)
    ]


class TexteRegimeSortie(Schema):
    acte: str
    nature: str
    numero: str
    date: dt.date | None
    titre: str
    article: str
    debut: dt.date | None
    fin: dt.date | None
    territoire: str
    url: str


class EpisodeRegimeSortie(Schema):
    regime: str
    debut: dt.date
    fin: dt.date
    en_cours: bool
    jours: int
    territoires: list[str]
    textes: list[TexteRegimeSortie]


def _detail_regimes():
    from indicateurs import regimes

    return regimes.detail(regimes.charger(), dt.date.today())


def _regimes_publies():
    if "RE" not in PUBLIES:
        raise Http404("Indicateur non publié")


@api.get("/regimes-exception", response=list[EpisodeRegimeSortie], tags=["détail"])
def episodes_regimes(request, regime: str | None = None):
    """Épisodes d'état d'urgence et d'état d'urgence sanitaire depuis 1990 (RE, code public G6), du plus
    récent au plus ancien, avec leurs territoires et les textes qui les déclarent, les prorogent ou y
    mettent fin.
    Filtre : `regime` (urgence, sanitaire)."""
    _regimes_publies()
    return [
        x
        for x in _detail_lois("RE", _detail_regimes, avec_lois=False)
        if regime is None or x["regime"] == regime
    ]


# ---------- Registre des actes structurants (étude du 05/12/2026, docs/synthese/etude-registre-actes.md)
# Liste, pas un indicateur : ni score ni série calculée. Année = année de publication au Journal officiel (le
# critère d'inscription porte sur la publication depuis 1990).


TAILLE_PAGE_ACTES = 50  # liste complète avec les phrases citées : 510 Ko (05/12/2026)


class ResumeActeSortie(Schema):
    annee: int
    nature: str
    textes: list[str]


class ModificationActeSortie(Schema):
    texte: str
    article: str
    phrase: str
    url: str


class DecisionActeSortie(Schema):
    numero: str
    date: dt.date
    issue: str
    url: str


class ActeSortie(Schema):
    nature: str
    numero: str
    date: dt.date | None
    date_publication: dt.date | None
    titre: str
    url: str
    modifications: list[ModificationActeSortie]
    decisions: list[DecisionActeSortie]


def _actes():
    """Actes du registre, du plus récent au plus ancien ; 503 tant que la première collecte n'a rien inscrit
    (une page à zéro dirait qu'aucune règle n'a changé)."""
    from donnees.models import ActeStructurant

    actes = list(
        ActeStructurant.objects.filter(date_publication__isnull=False)
        .prefetch_related("modifications")
        .order_by("-date_publication", "-numero")
    )
    if not actes:
        raise HttpError(503, "Registre pas encore constitué")
    return actes


def _decisions_actes(numeros):
    """Décisions DC (hors décisions annexes) sur les lois du registre, par numéro de loi : DecisionCC depuis
    2002, DecisionHistoriqueCC avant."""
    from donnees.models import DecisionHistoriqueCC

    res = {}
    recentes = DecisionCC.objects.filter(nature="DC", annexe="", loi__numero__in=numeros).select_related(
        "loi"
    )
    anciennes = DecisionHistoriqueCC.objects.filter(annexe="", loi_numero__in=numeros)
    for loi, d in [(d.loi.numero, d) for d in recentes] + [(d.loi_numero, d) for d in anciennes]:
        x = {"numero": d.numero, "date": d.date, "issue": d.get_issue_principale_display(), "url": d.url_cc}
        if x not in res.setdefault(loi, []):
            res[loi].append(x)
    return {n: sorted(v, key=lambda x: x["date"]) for n, v in res.items()}


@api.get("/registre-actes/resume", response=list[ResumeActeSortie], tags=["détail"])
def registre_actes_resume(request):
    """Registre des actes structurants : pour chaque acte, l'année de publication, la nature et les textes de
    la liste qu'il modifie (clés de `ModificationActe.Cible`), pour les comptes et les filtres de la page."""
    return [
        {
            "annee": a.date_publication.year,
            "nature": a.nature,
            "textes": sorted({m.texte_modifie for m in a.modifications.all()}),
        }
        for a in _actes()
    ]


@api.get("/registre-actes", response=list[ActeSortie], tags=["détail"])
def registre_actes(
    request, annee: int | None = None, texte: str | None = None, nature: str | None = None,
    depuis: int | None = None, page: int = 1,
):  # fmt: skip
    """Registre des actes structurants (lois constitutionnelles et organiques, lois et ordonnances qui
    modifient un texte de la liste) publiés au Journal officiel depuis 1990, du plus récent au plus ancien,
    avec la proposition qui modifie chaque texte, citée telle quelle, et la décision du Conseil
    constitutionnel sur la loi s'il y en a une. Filtres : `annee` et `depuis` (année de publication),
    `texte` (clé du texte modifié), `nature` (LOI_CONSTIT, LOI_ORGANIQUE, LOI, ORDONNANCE). Par pages de
    50 textes (`page`, à partir de 1)."""
    actes = [
        a
        for a in _actes()
        if (annee is None or a.date_publication.year == annee)
        and (depuis is None or a.date_publication.year >= depuis)
        and (nature is None or a.nature == nature)
        and (texte is None or any(m.texte_modifie == texte for m in a.modifications.all()))
    ][TAILLE_PAGE_ACTES * (max(page, 1) - 1) : TAILLE_PAGE_ACTES * max(page, 1)]
    decisions = _decisions_actes([a.numero for a in actes if a.nature != "ORDONNANCE" and a.numero])
    return [
        {
            "nature": a.nature,
            "numero": a.numero,
            "date": a.date,
            "date_publication": a.date_publication,
            "titre": a.titre,
            "url": a.url_source,
            "modifications": [
                {"texte": m.texte_modifie, "article": m.article, "phrase": m.phrase, "url": m.url_source}
                for m in a.modifications.all()
            ],
            "decisions": decisions.get(a.numero, []) if a.nature != "ORDONNANCE" else [],
        }
        for a in actes
    ]


class MotTitreSortie(Schema):
    liste: str
    expression: str
    slug: str


class TitreJOSortie(Schema):
    nature: str
    numero: str
    date: dt.date | None
    date_publication: dt.date | None
    titre: str
    url: str
    mots: list[MotTitreSortie]


class EcartTitreSortie(Schema):
    classe: str
    raison: str
    nombre: int


class TitreARelireSortie(Schema):
    identifiant: str
    date_publication: dt.date | None
    titre: str
    mots: list[MotTitreSortie]


class TitresJOSortie(Schema):
    textes: list[TitreJOSortie]
    ecartes: list[EcartTitreSortie]
    a_relire: list[TitreARelireSortie]


@api.get("/journal-officiel/titres", response=TitresJOSortie, tags=["détail"])
def titres_journal_officiel(request):
    """Textes publiés au Journal officiel depuis 1990 dont le titre emploie un mot du registre des listes
    (relecture versionnée, docs/jalon3/titres-jo-relecture.csv), du plus récent au plus ancien, avec le lien
    Légifrance de chacun ; liste sans courbe ni comptage annuel. `ecartes` : titres relus et non publiés (hors
    sujet ou indécis), comptés par raison. `a_relire` : titres trouvés pas encore relus, non publiés sur le
    site (la revue de nuit les relit). 503 tant que la première collecte n'a rien trouvé."""
    from donnees.models import TitreJournalOfficiel
    from listes.calculs import slug

    titres = list(TitreJournalOfficiel.objects.order_by("-date_publication", "-numero", "identifiant_source"))
    if not titres:
        raise HttpError(503, "Titres du Journal officiel pas encore collectés")

    def mots(t):
        return [{**m, "slug": slug(m["expression"])} for m in t.mots]

    A_RELIRE = TitreJournalOfficiel.Classe.A_RELIRE
    # un emploi non publié : son expression a été retirée du registre depuis la relecture
    ecartes = Counter(
        (t.classe, t.raison or "expression retirée du registre")
        for t in titres
        if not t.publie and t.classe != A_RELIRE
    )
    return {
        "textes": [
            {
                "nature": t.nature,
                "numero": t.numero,
                "date": t.date,
                "date_publication": t.date_publication,
                "titre": t.titre,
                "url": t.url_source,
                "mots": mots(t),
            }
            for t in titres
            if t.publie
        ],
        "ecartes": [
            {"classe": c, "raison": r, "nombre": n}
            for (c, r), n in sorted(ecartes.items(), key=lambda x: (-x[1], x[0]))
        ],
        "a_relire": [
            {
                "identifiant": t.identifiant_source,
                "date_publication": t.date_publication,
                "titre": t.titre,
                "mots": mots(t),
            }
            for t in titres
            if t.classe == A_RELIRE
        ],
    }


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


def _historique_publie():
    if "HI" not in PUBLIES:
        raise Http404("Indicateur non publié")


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


@api.get("/historique-49", response=list[FaitHistoriqueSortie], tags=["détail"])
def historique_49(
    request, alinea: int | None = None, legislature: int | None = None, annee: str | None = None
):
    """Engagements de responsabilité (article 49, alinéa 3, avec leurs motions) et motions de censure
    spontanées (alinéa 2) de la 1re à la 14e législature (HI, pages G1 et G2, section « Depuis 1958 »), lus
    dans les pages de l'Assemblée nationale, du plus récent au plus ancien. Filtres : `alinea` (2, 3),
    `legislature`, `annee` parlementaire (« 1988-1989 »)."""
    _historique_publie()
    return [
        x
        for x in _detail_historique()
        if (alinea is None or x["alinea"] == alinea)
        and (legislature is None or x["legislature"] == legislature)
        and (annee is None or x["annee_parlementaire"] == annee)
    ]


class CorrespondanceSortie(Schema):
    titre: str
    chemin: str
    famille: str
    note: str


@api.get("/droits-et-libertes/correspondance", response=list[CorrespondanceSortie], tags=["référentiel"])
def correspondance(request):
    """Table de correspondance entre les rubriques des tables analytiques du Conseil constitutionnel et les
    familles de normes de C1 (fichier versionné `donnees/referentiels/correspondance_tables_cc.csv`, qui fait
    foi) ; `titre` : titre de premier niveau des tables, lu dans les commentaires du fichier."""
    if "C1" not in PUBLIES:
        raise Http404("Indicateur non publié")
    from donnees.correspondance import FICHIER

    lignes, titre = [], ""
    with open(FICHIER, encoding="utf-8") as fh:
        for brute in fh:
            if brute.startswith("# ---"):
                titre = brute[5:].split(";")[0].strip()
            elif not brute.startswith("#") and not brute.startswith("chemin;") and brute.strip():
                chemin, famille, note = (brute.rstrip("\n").split(";") + ["", ""])[:3]
                lignes.append({"titre": titre, "chemin": chemin, "famille": famille, "note": note})
    return lignes


class ThemeResume(Schema):
    slug: str
    libelle: str
    lois: int
    lois_49_3: int
    lois_deferees: int
    lois_cavaliers: int
    lois_qpc: int
    lois_qpc_probables: int


def complements_jalon2(detail_c5, detail_c3b) -> tuple[dict, dict]:
    """Ce que le jalon 2 sait d'une loi, pour les pages Thèmes (décision du porteur du 15/11/2026).

    - `cavaliers` {loi : articles distincts censurés comme cavaliers ou pour l'entonnoir}, d'après la liste
      de C5 (total de chaque décision, sommé si une loi en a plusieurs) ;
    - `qpc` {loi : [{decision, date, url, probable}]}, censures au fond en QPC d'après la liste de C3b, une
      ligne par décision ; `probable` : la décision ne désigne pas la loi, le rattachement vient seulement de
      l'historique des articles sur Légifrance (série « avec les rattachements probables »).
    """
    cavaliers = Counter()
    for x in detail_c5:
        if x.get("loi_id") is not None:
            cavaliers[x["loi_id"]] += x["total"]
    qpc = {}
    for x in detail_c3b:
        par_decision = {}
        for c in x["censures"]:
            ligne = {"decision": c["decision"], "date": c["date"], "url": c["url"], "probable": True}
            d = par_decision.setdefault(c["decision"], ligne)
            d["probable"] &= c["mode"] == "historique_legifrance"
        qpc[x["cle"]] = sorted(par_decision.values(), key=lambda d: (d["date"], d["decision"]))
    return dict(cavaliers), qpc


def _complements_jalon2():
    """`complements_jalon2` sur les listes publiées de C5 et C3b (vides si l'indicateur n'est pas publié)."""
    from indicateurs.c3 import charger_detail_c3b

    c5 = _detail_lois("C5", _charger_detail_c5, avec_lois=False) if "C5" in PUBLIES else []
    c3b = _detail_lois("C3b", charger_detail_c3b) if "C3b" in PUBLIES else []
    return complements_jalon2(c5, c3b)


@api.get("/themes", response=list[ThemeResume], tags=["thèmes"])
def themes(request):
    """Thèmes attribués par le Sénat, avec le nombre de lois promulguées de la période étudiée (15e-17e)."""
    from indicateurs.calcul import LEGISLATURES_JALON, _Legislatures

    legs = _Legislatures()
    # Mêmes règles que la page d'un thème : au moins un 49.3 sur le texte de la loi ; décision DC hors annexes
    avec_493 = set(
        Loi.objects.filter(dossier__engagements_sur_texte__isnull=False).values_list("id", flat=True)
    )
    deferees = set(DecisionCC.objects.filter(annexe="", loi__isnull=False).values_list("loi_id", flat=True))
    cavaliers, qpc = _complements_jalon2()
    comptes, comptes_493, comptes_def = Counter(), Counter(), Counter()
    comptes_cav, comptes_qpc, comptes_qpc_prob = Counter(), Counter(), Counter()
    for slug, loi_id, jour in LoiTheme.objects.values_list("theme__slug", "loi_id", "loi__date_promulgation"):
        if legs.a_la_date(jour) in LEGISLATURES_JALON:
            comptes[slug] += 1
            comptes_493[slug] += loi_id in avec_493
            comptes_def[slug] += loi_id in deferees
            comptes_cav[slug] += loi_id in cavaliers
            # Deux séries, comme C3b : décision qui cite la loi ; avec les rattachements probables
            comptes_qpc[slug] += any(not c["probable"] for c in qpc.get(loi_id, ()))
            comptes_qpc_prob[slug] += loi_id in qpc
    return [
        {
            "slug": t.slug,
            "libelle": t.libelle,
            "lois": comptes[t.slug],
            "lois_49_3": comptes_493[t.slug],
            "lois_deferees": comptes_def[t.slug],
            "lois_cavaliers": comptes_cav[t.slug],
            "lois_qpc": comptes_qpc[t.slug],
            "lois_qpc_probables": comptes_qpc_prob[t.slug],
        }
        for t in Theme.objects.all()
    ]


@api.get("/themes/{slug}", tags=["thèmes"])
def theme(request, slug: str):
    """Lois d'un thème (période étudiée) et ce que l'observatoire en sait : 49.3, motions, décision DC,
    articles censurés comme cavaliers (C5), censures au fond en QPC (C3b)."""
    from indicateurs.calcul import LEGISLATURES_JALON, _Legislatures

    t = Theme.objects.filter(slug=slug).first() if re.fullmatch(r"[a-z0-9-]{1,100}", slug) else None
    if t is None:
        raise Http404("Thème inconnu")
    legs = _Legislatures()
    cavaliers, qpc = _complements_jalon2()
    lois = (
        Loi.objects.filter(themes_senat__theme=t)
        .select_related("dossier")
        .prefetch_related("themes_senat__theme", "decisions", "dossier__engagements_sur_texte__motions")
        .order_by("-date_promulgation")
    )
    res = []
    for lo in lois:
        if legs.a_la_date(lo.date_promulgation) not in LEGISLATURES_JALON:
            continue
        engagements = list(lo.dossier.engagements_sur_texte.all()) if lo.dossier else []
        # Ordre explicite si une loi a plusieurs décisions (revue n° 5, M3) : la plus ancienne
        decision = min(
            (d for d in lo.decisions.all() if d.annexe == ""), key=lambda d: (d.date, d.numero), default=None
        )
        lien = next((x for x in lo.themes_senat.all() if x.theme_id == t.id), None)
        res.append(
            {
                "numero": lo.numero,
                "titre": lo.titre,
                "date_promulgation": lo.date_promulgation,
                "nature": lo.nature,
                "legislature": legs.a_la_date(lo.date_promulgation),
                "url_legifrance": lo.url_legifrance,
                "url_senat": lien.url_source if lien else "",
                "themes": _themes(lo),
                "engagements_49_3": len(engagements),
                "motions": sum(e.motions.count() for e in engagements),
                "decision": {
                    "numero": decision.numero,
                    "issue": decision.issue_principale,
                    "reserves": decision.reserves,
                    "url": decision.url_cc,
                }
                if decision
                else None,
                "cavaliers": cavaliers.get(lo.id, 0),
                "qpc": qpc.get(lo.id, []),
            }
        )
    return {"slug": t.slug, "libelle": t.libelle, "lois": res}


@api.get("/engagements", response=list[EngagementSortie], tags=["détail"])
def engagements(
    request, legislature: int | None = None, annee: str | None = None, session: str | None = None
):
    """Engagements 49.3 (indicateur I1), filtrables par législature, année parlementaire, session."""
    ctx = Contexte()
    return [_engagement(e, ctx) for e in _engagements(legislature, annee, session)]


@api.get("/motions", response=list[MotionSortie], tags=["détail"])
def motions(request, legislature: int | None = None, alinea: int | None = None):
    """Motions de censure (indicateur I2), avec scrutin, seuil et mode de rattachement."""
    ctx = Contexte()
    return [_motion(m, ctx) for m in _motions(legislature, alinea)]


@api.get("/decisions", response=list[DecisionSortie], tags=["détail"])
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


@api.get("/traites", response=list[DecisionSortie], tags=["détail"])
def traites(request):
    """Décisions sur des traités (article 54), présentées à part, hors taux de censure."""
    return [_decision(d) for d in _decisions(None, "DC01", None, True)]


@api.get("/gouvernements", response=list[GouvernementSortie], tags=["contexte"])
def gouvernements(request):
    """Gouvernements publiés par l'Assemblée (AMO30), avec leurs dates (repères de la phase C, 29/11/2026)."""
    return [
        {"uid": g.uid, "nom": nom_gouvernement(g.nom), "date_debut": g.date_debut, "date_fin": g.date_fin}
        for g in Gouvernement.objects.order_by("date_debut")
    ]


@api.get("/composition", response=list[GroupeEffectif], tags=["contexte"])
def composition(request, date: dt.date):
    """Effectif de chaque groupe politique à une date (mandats AMO30), sans commentaire.

    Groupes ordonnés selon leur placement réel dans l'hémicycle, de gauche à droite vu du fauteuil du
    président : moyenne des numéros de siège (placeHemicycle, AMO30) de leurs membres, décroissante.
    """
    membres: dict[int, dict[str, int | None]] = {}
    for groupe_id, acteur, place in (
        AppartenanceGroupe.objects.filter(date_debut__lte=date)
        .exclude(date_fin__lt=date)
        .values_list("groupe_id", "acteur", "place_hemicycle")
    ):
        membres.setdefault(groupe_id, {})[acteur] = place
    groupes = GroupePolitique.objects.in_bulk(list(membres))

    def place_moyenne(gid):
        places = [p for p in membres[gid].values() if p]
        return sum(places) / len(places) if places else None

    res = [
        {
            "uid": g.uid,
            "libelle": g.libelle,
            "abrege": g.libelle_abrege,
            "couleur": g.couleur,
            "effectif": len(membres[i]),
            "place_moyenne": place_moyenne(i),
        }
        for i, g in groupes.items()
    ]
    # L'AN numérote les sièges à partir de la droite de l'hémicycle : ordre décroissant = de gauche à droite.
    return sorted(res, key=lambda x: (x["place_moyenne"] is None, -(x["place_moyenne"] or 0), -x["effectif"]))


def _appartenances_senat(date: dt.date):
    return AppartenanceGroupeSenat.objects.filter(date_debut__lte=date).exclude(date_fin__lt=date)


@api.get("/senat/composition", response=list[GroupeSenatEffectif], tags=["contexte"])
def composition_senat(request, date: dt.date):
    """Effectif de chaque groupe politique du Sénat à une date (base des sénateurs, data.senat.fr), avec ses
    membres, apparentés et rattachés, sans commentaire. Nom du groupe à cette date. Ni couleur ni ordre dans
    l'hémicycle : le Sénat n'en publie pas ; tri par effectif décroissant, non-inscrits en dernier.
    Appartenances comptées pendant un mandat de sénateur seulement."""
    comptes: dict[int, dict[str, set]] = {}
    for groupe_id, senateur_id, qualite in _appartenances_senat(date).values_list(
        "groupe_id", "senateur_id", "qualite"
    ):
        comptes.setdefault(groupe_id, {}).setdefault(qualite, set()).add(senateur_id)
    noms = {
        x.groupe_id: x
        for x in LibelleGroupeSenat.objects.filter(groupe_id__in=comptes, date_debut__lte=date).exclude(
            date_fin__lt=date
        )
    }
    groupes = GroupeSenat.objects.in_bulk(list(comptes))
    res = []
    for gid, q in comptes.items():
        g, nom = groupes[gid], noms.get(gid)
        res.append(
            {
                "code": g.code,
                "abrege": (nom.abrege if nom else "") or g.abrege or g.code,
                "libelle": (nom.libelle if nom else "") or g.libelle,
                "effectif": len(set().union(*q.values())),
                "membres": len(q.get("membre", ())),
                "apparentes": len(q.get("apparente", ())),
                "rattaches": len(q.get("rattache", ())),
            }
        )
    return sorted(res, key=lambda x: (x["code"] in ("NI", "AUCUN"), -x["effectif"], x["abrege"]))


@api.get("/senateurs", response=list[SenateurSortie], tags=["contexte"])
def senateurs(request, date: dt.date, groupe: str | None = None):
    """Sénateurs d'un groupe (code du Sénat, ex. SOC) ou de tous les groupes à une date, triés par nom."""
    qs = _appartenances_senat(date).select_related("senateur", "groupe")
    if groupe:
        qs = qs.filter(groupe__code=groupe)
    res = {
        a.senateur.matricule: {
            "matricule": a.senateur.matricule,
            "civilite": a.senateur.civilite,
            "prenom": a.senateur.prenom,
            "nom": a.senateur.nom,
            "groupe": a.groupe.code,
            "qualite": a.qualite,
            "url": a.senateur.url_source,
            "_tri": a.senateur.nom_tri or a.senateur.nom,
        }
        for a in qs.order_by("date_debut")
    }
    return sorted(res.values(), key=lambda x: (x["_tri"].lower(), x["prenom"]))


@api.get("/deputes", response=list[DeputeSortie], tags=["contexte"])
def deputes(request, date: dt.date, groupe: str | None = None):
    """Députés d'un groupe ou non inscrits à une date (mandats AMO30) : groupe, siège, circonscription.

    `groupe` : uid de l'organe (ex. PO845413). Siège : publié par l'Assemblée pour une partie seulement des
    mandats (rare pour les législatures passées), sinon `null`. Tri par siège, puis par nom.
    """
    qs = (
        AppartenanceGroupe.objects.filter(date_debut__lte=date)
        .exclude(date_fin__lt=date)
        .select_related("groupe")
    )
    if groupe:
        qs = qs.filter(groupe__uid=groupe)
    appartenances = {a.acteur: a for a in qs.order_by("date_debut")}  # une ligne par député
    identites = Depute.objects.in_bulk(list(appartenances), field_name="uid")
    res = []
    for uid, a in appartenances.items():
        d = identites.get(uid)
        res.append(
            {
                "uid": uid,
                "civilite": d.civilite if d else "",
                "prenom": d.prenom if d else "",
                "nom": d.nom if d else uid,
                "groupe": a.groupe.uid,
                "qualite": a.qualite,
                "place_hemicycle": a.place_hemicycle,
                "circonscription": a.circonscription,
                "url": d.url_source if d else "",
                "_tri": (d.nom_tri or d.nom) if d else uid,
            }
        )
    res.sort(key=lambda x: (x["place_hemicycle"] is None, x["place_hemicycle"] or 0, x["_tri"].lower()))
    return res


class CollecteReussieSortie(Schema):
    """Dernier téléchargement vérifié d'un fichier dont le dernier est en anomalie (version utilisée)."""

    nom_fichier: str
    url: str

    @staticmethod
    def resolve_url(c) -> str:
        return c.url_publique

    date_collecte: dt.datetime
    md5_publie: str
    md5_calcule: str


class CollecteSortie(Schema):
    source: str
    source_libelle: str  # libellé lisible de la source (le code reste pour les réutilisateurs)

    @staticmethod
    def resolve_source_libelle(c) -> str:
        return c.get_source_display()

    legislature: int | None
    nom_fichier: str
    url: str

    @staticmethod
    def resolve_url(c) -> str:
        return c.url_publique  # dossier du fonds pour la DILA, qui supprime ses archives datées

    date_collecte: dt.datetime
    last_modified: dt.datetime | None
    md5_publie: str
    md5_calcule: str
    statut: str
    message: str
    # Si le dernier téléchargement est en anomalie (demande du porteur du 13/12/2026) : nombre d'anomalies
    # successives (celle-ci comprise) et dernier téléchargement vérifié, dont le site se sert encore
    echecs_successifs: int = 0
    derniere_reussie: CollecteReussieSortie | None = None


@api.get("/collectes", response=list[CollecteSortie], tags=["transparence"])
def collectes(request):
    """Dernière collecte de chaque fichier source (date, MD5 publié et calculé, statut) ; si elle est en
    anomalie, nombre d'anomalies successives et dernier téléchargement vérifié."""
    from collecte.models import Collecte

    dernieres, res = (
        {},
        [],
    )  # fichier -> dernière collecte ; une collecte en anomalie remonte à la dernière vérifiée
    for c in Collecte.objects.order_by("-date_collecte").exclude(source__in=["CONSTIT", "DOLE"]):
        cle = (c.source, c.legislature, c.nom_fichier)
        if cle not in dernieres:
            dernieres[cle] = c
            c.echecs_successifs, c.derniere_reussie = (0, None) if c.statut == "ok" else (1, None)
            res.append(c)
            continue
        d = dernieres[cle]
        if d.statut == "ok" or d.derniere_reussie is not None:
            continue
        if c.statut == "ok":
            d.derniere_reussie = c
        else:
            d.echecs_successifs += 1
    for source in ("CONSTIT", "DOLE"):  # fonds DILA : dernier incrément intégré
        if c := Collecte.objects.filter(source=source, statut="ok").order_by("-date_collecte").first():
            res.append(c)
    return res


@api.get("/corrections", response=list[CorrectionSortie], tags=["transparence"])
def corrections(request):
    """Écarts entre valeurs publiées par les sources et valeurs retenues, avec justification."""
    return Correction.objects.order_by("entite", "identifiant")


# ---------- exports CSV ----------

EXPORTS = {
    # une ligne par groupement dissous (unité de DS), recours résumés
    "dissolutions": (
        lambda: (
            {
                "date": d["date"],
                "date_publication": d["date_publication"],
                "nor": d["nor"],
                "fondement": d["fondement"],
                "groupement": g["nom"],
                "nature": g["nature"],
                "titre": d["titre"],
                "url": d["url"],
                "recours": " ; ".join(
                    f"CE n° {r['numero']} du {r['date']:%d/%m/%Y} ({'référé' if r['refere'] else 'fond'}) : "
                    f"{r['solution'] or 'solution non renseignée'}"
                    for r in d["recours"]
                ),
            }
            for d in _detail_lois("DS", _detail_dissolutions, avec_lois=False)
            for g in d["groupements"]
        ),
        ["date", "date_publication", "nor", "fondement", "groupement", "nature", "titre", "url", "recours"],
    ),  # fmt: skip
    # une ligne par décision DC sur une loi, de la 1re à la 14e législature (HC)
    "censures-depuis-1959": (
        lambda: (_historique_cc_publie(), _detail_depuis_1959())[1],
        [
            "numero",
            "date",
            "legislature",
            "annee_parlementaire",
            "nature",
            "titre",
            "solution",
            "censure",
            "loi_numero",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par engagement ou motion spontanée de la 1re à la 14e législature (HI)
    "historique-49": (
        lambda: (
            {
                "alinea": x["alinea"],
                "legislature": x["legislature"],
                "annee_parlementaire": x["annee_parlementaire"],
                "date": x["date"],
                "gouvernement": x["gouvernement"],
                "texte": x["texte"],
                "auteurs": x["auteurs"],
                "budgetaire": x["budgetaire"],
                "motions_deposees": len(x["motions"]),
                "motions_adoptees": sum(m["adoptee"] for m in x["motions"]),
                "corrige": x["corrige"],
                "url": x["url"],
            }
            for x in (_historique_publie(), _detail_historique())[1]
        ),
        [
            "alinea",
            "legislature",
            "annee_parlementaire",
            "date",
            "gouvernement",
            "texte",
            "auteurs",
            "budgetaire",
            "motions_deposees",
            "motions_adoptees",
            "corrige",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par texte d'un épisode de régime d'exception (RE)
    "regimes-exception": (
        lambda: (
            {
                "regime": e["regime"],
                "episode_debut": e["debut"],
                "episode_fin": e["fin"],
                "acte": t["acte"],
                "nature": t["nature"],
                "numero": t["numero"],
                "date": t["date"],
                "debut": t["debut"],
                "fin": t["fin"],
                "territoire": t["territoire"],
                "url": t["url"],
            }
            for e in (_regimes_publies(), _detail_lois("RE", _detail_regimes, avec_lois=False))[1]
            for t in e["textes"]
        ),
        [
            "regime",
            "episode_debut",
            "episode_fin",
            "acte",
            "nature",
            "numero",
            "date",
            "debut",
            "fin",
            "territoire",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par ordonnance (unité de OR), avec sa loi de ratification
    "ordonnances": (
        lambda: (
            {
                "numero": o["numero"],
                "date": o["date"],
                "fondement": o["fondement"],
                "titre": o["titre"],
                "url": o["url"],
                "ratifiee_dans_le_delai": o["ratifiee_dans_le_delai"],
                "loi_ratification": (o["ratification"] or {}).get("loi_numero", ""),
                "date_ratification": (o["ratification"] or {}).get("loi_date"),
                "url_ratification": (o["ratification"] or {}).get("url", ""),
            }
            for o in (_ordonnances_publiees(), _detail_lois("OR", _detail_ordonnances, avec_lois=False))[1]
        ),
        [
            "numero",
            "date",
            "fondement",
            "titre",
            "url",
            "ratifiee_dans_le_delai",
            "loi_ratification",
            "date_ratification",
            "url_ratification",
        ],
    ),  # fmt: skip
    # une ligne par texte modifié (acte inscrit par nature sans modification : une ligne, texte vide)
    "registre-actes": (
        lambda: (
            {
                "nature": a.nature,
                "numero": a.numero,
                "date": a.date,
                "date_publication": a.date_publication,
                "titre": a.titre,
                "url": a.url_source,
                "texte_modifie": m.texte_modifie if m else "",
                "article": m.article if m else "",
                "phrase": m.phrase if m else "",
                "url_article": m.url_source if m else "",
            }
            for a in _actes()
            for m in (list(a.modifications.all()) or [None])
        ),
        [
            "nature",
            "numero",
            "date",
            "date_publication",
            "titre",
            "url",
            "texte_modifie",
            "article",
            "phrase",
            "url_article",
        ],
    ),  # fmt: skip
    "engagements": (
        lambda: (_engagement(e, ctx) for ctx in [Contexte()] for e in _engagements(None, None, None)),
        [
            "uid",
            "date",
            "legislature",
            "annee_parlementaire",
            "session",
            "budgetaire",
            "lecture",
            "texte",
            "nombre_motions",
            "gouvernement",
            "sieges_hors_opposition",
        ],
    ),
    "motions": (
        lambda: (_motion(m, ctx) for ctx in [Contexte()] for m in _motions(None, None)),
        [
            "identifiant",
            "date_depot",
            "legislature",
            "alinea",
            "statut",
            "engagement",
            "rattachement_engagement",
            "rattachement_scrutin",
            "gouvernement",
            "sieges_hors_opposition",
        ],
    ),
    "decisions": (
        lambda: (_decision(d) for d in _decisions(None, None, None, True)),
        [
            "numero",
            "ecli",
            "date",
            "legislature",
            "annee_parlementaire",
            "nature",
            "issue",
            "reserves",
            "solution_source",
            "annexe",
            "loi",
            "url",
        ],
    ),
}


def _cellule_csv(valeur):
    """Neutralise les formules de tableur (injection CSV) : préfixe « ' » devant = + - @ tabulation."""
    if isinstance(valeur, str) and valeur[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + valeur
    return valeur


COLONNES_RESULTATS = [
    "code", "version", "lot", "date_calcul", "periode_type", "periode", "serie", "ventilation", "valeur",
    "numerateur", "denominateur", "borne_basse", "borne_haute", "incomplet",
]  # fmt: skip


@api.get("/export/indicateurs/{code}.csv", tags=["exports"])
def export_resultats(request, code: str):
    """Résultats du dernier calcul d'un indicateur publié (CSV, UTF-8, séparateur « ; »), marges comprises."""
    code = _code(code)
    dernier = (
        ResultatIndicateur.objects.filter(definition__code=code).order_by("-date_calcul").first()
        if code in PUBLIES
        else None
    )
    if dernier is None:
        raise Http404("Indicateur inconnu ou non publié")
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="observatoire-{code}.csv"'
    reponse.write("\ufeff")
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(COLONNES_RESULTATS)
    d = dernier.definition
    for r in ResultatIndicateur.objects.filter(lot=dernier.lot, definition=d).order_by(
        "periode_type", "periode", "serie", "ventilation"
    ):
        ecrivain.writerow([
            d.code, d.version, r.lot, r.date_calcul.isoformat(), r.periode_type, r.periode, r.serie,
            r.ventilation, r.valeur, r.numerateur, r.denominateur, r.borne_basse, r.borne_haute, r.incomplet,
        ])  # fmt: skip
    return reponse


@api.get("/export/{jeu}.csv", tags=["exports"])
def export_csv(request, jeu: str):
    """Export CSV (UTF-8, séparateur « ; ») : engagements, motions, decisions."""
    if jeu not in EXPORTS:
        raise Http404("Jeu de données inconnu")
    lignes, colonnes = EXPORTS[jeu]
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="observatoire-{jeu}.csv"'
    reponse.write("﻿")  # BOM : ouverture correcte dans les tableurs
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(colonnes)
    for ligne in lignes():
        ecrivain.writerow([_cellule_csv(ligne.get(c)) for c in colonnes])
    return reponse
