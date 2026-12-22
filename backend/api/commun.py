"""Fonctions et constantes partagées par les routeurs de l'API : sérialisation des faits, indicateurs
publiés, listes détaillées gardées en mémoire jusqu'au lot de calcul suivant."""

import datetime as dt

from django.db.models import Count

from donnees.contexte import Contexte
from donnees.models import (
    DecisionCC,
    Engagement493,
    Loi,
    MotionCensure,
)
from donnees.sessions import annee_parlementaire
from indicateurs.models import ResultatIndicateur

# Version de l'API, affichée par /api/sante et dans la documentation OpenAPI
VERSION = "0.2.0"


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


# Indicateurs publiés dans l'API, dans l'ordre du catalogue. Un code absent de cette liste répond 404, même
# s'il est calculé.
PUBLIES = ("I1", "I2", "I3", "H", "C1", "C3a", "C3b", "C5", "FC", "DS", "OR", "PA", "RE", "HI", "HC")


def _code(code: str) -> str:
    """Code d'indicateur sans tenir compte de la casse (« c3a », « C3A » → « C3a »)."""
    return {c.upper(): c for c in PUBLIES}.get(code.upper(), code)


_LOIS_CENSUREES: dict = {}  # {lot du dernier calcul de C1 : liste} : recalculée après chaque calcul


def _lois_censurees():
    from donnees.legislatures import Legislatures
    from indicateurs import c1

    dernier = ResultatIndicateur.dernier("C1")
    cle_cache = str(dernier.lot_id) if dernier else ""
    garde = _LOIS_CENSUREES.get(cle_cache)
    if garde is not None:
        return garde
    censures, lois, _ = c1.charger()
    legs = Legislatures()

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
    return detail  # valeur locale : un autre fil peut vider le cache entre-temps (gthread)


_DETAILS: dict = {}  # {(code, lot du dernier calcul) : liste} : recalculée après chaque calcul


def _detail_lois(code, charger, avec_lois=True, nom=""):
    """Liste des lois d'un indicateur avec titre et adresse, gardée jusqu'au calcul suivant (`nom` : seconde
    liste du même indicateur, comme les habilitations de OR)."""
    dernier = ResultatIndicateur.dernier(code)
    cle = (nom or code, str(dernier.lot_id) if dernier else "")
    garde = _DETAILS.get(cle)
    if garde is not None:
        return garde
    detail = charger()
    objets = Loi.objects.in_bulk([x["cle"] for x in detail]) if avec_lois else {}
    for x in detail if avec_lois else ():
        loi = objets[x["cle"]]
        x.update(
            numero=loi.numero, titre=loi.titre, nature=loi.nature, date=loi.date_promulgation,
            url=loi.url_legifrance or loi.url_source,
        )  # fmt: skip
    for k in [k for k in list(_DETAILS) if k[0] == cle[0]]:
        _DETAILS.pop(k, None)
    _DETAILS[cle] = detail
    return detail


def _charger_detail_c5():
    from donnees.legislatures import Legislatures
    from indicateurs import c1, c5

    legs = Legislatures()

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
