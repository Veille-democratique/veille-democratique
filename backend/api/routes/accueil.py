"""Dernières données de chaque série, pour l'encadré de la page d'accueil (décisions du porteur du
15/12/2026).

Une entrée par série : la date de l'événement (pas celle de son arrivée sur le site), un libellé court, le
lien vers la page du site, le lien vers le tableau ou l'extrait sur cette page, et la source officielle
(gardée dans l'API : l'accueil, lui, ne mène pas hors du site, porteur, 15/12/2026). Mot des débats : le
mot, la chambre et la date, sans orateur ni groupe ni citation (neutralité). Requêtes légères (une ligne
par série) ; réponse gardée par le cache de l'API.
"""

import datetime as dt
import re

from ninja import Router, Schema

from api.commun import _decision, _decisions, _engagement, _engagements, _motion, _motions
from donnees.contexte import Contexte
from donnees.models import (
    ArretCedh,
    DecisionCC,
    DecretDissolution,
    MotionCensure,
    Ordonnance,
    TitreJournalOfficiel,
)

router = Router()


class DerniereDonnee(Schema):
    serie: str
    libelle: str
    date: dt.date
    texte: str
    lien: str
    tableau: str
    source: str | None


def _periode(x):
    return f"{x['legislature']}/{x['annee_parlementaire']}"


def _dernier_engagement(ctx):
    e = _engagements(None, None, None).last()
    if e is None:
        return None
    x = _engagement(e, ctx)
    return {
        "serie": "49-3",
        "libelle": "Dernier recours au 49.3",
        "date": x["date"],
        "texte": x["texte"] or "",
        "lien": (page := f"/indicateurs/49-3/{_periode(x)}"),
        "tableau": f"{page}#detail",
        "source": x["texte_url"] or x["source"]["url"],
    }


def _derniere_motion(ctx):
    m = _motions(None, None).order_by("date_depot", "identifiant").last()
    if m is None:
        return None
    x = _motion(m, ctx)
    procedure = "après un 49.3" if x["alinea"] == 3 else "spontanée (article 49, alinéa 2)"
    s = x["scrutin"]
    if s:
        sort = {"adopté": "adoptée", "rejeté": "rejetée"}.get(s["sort"], s["sort"])  # accord avec « motion »
        issue = f"{sort}, {s['pour']} voix pour, {s['seuil']} requises"
    elif x["statut"] == MotionCensure.Statut.RETIREE:
        issue = "retirée"
    else:
        issue = "non mise aux voix"
    return {
        "serie": "motion",
        "libelle": "Dernière motion de censure",
        "date": x["date_depot"],
        "texte": f"Motion {procedure} : {issue}",
        "lien": (page := f"/indicateurs/motions-de-censure/{_periode(x)}"),
        "tableau": f"{page}#detail",
        "source": s["url"] if s else x["source"]["url"],
    }


def _derniere_decision():
    # lois ordinaires et organiques, comme le taux de censure (traités et règlements : page à part)
    d = (
        _decisions(None, None, None, False)
        .filter(nature_qualifiee__in=[DecisionCC.NatureQualifiee.DC03, DecisionCC.NatureQualifiee.DC04])
        .last()
    )
    if d is None:
        return None
    x = _decision(d)
    issue = DecisionCC.Issue(x["issue"]).label.lower() if x["issue"] else "issue non renseignée"
    return {
        "serie": "decision",
        "libelle": "Dernière décision du Conseil constitutionnel sur une loi",
        "date": x["date"],
        "texte": f"Décision n° {x['numero']} DC ({issue}) : {x['titre']}",
        "lien": (page := f"/indicateurs/conseil-constitutionnel/{_periode(x)}"),
        "tableau": f"{page}#detail",
        "source": x["url"],
    }


def _nom_affiche(expression):
    """Nom du mot sur l'accueil : sans la marque « + domaine » des règles de domaine (porteur, 15/12/2026)."""
    return re.sub(r"\s*\+\s*domaine$", "", expression)


def _nom_liste(liste):
    """« famille migrations » → « migrations » ; « I7 disqualifier les arbitres » → « disqualifier les
    arbitres »."""
    from listes.calculs import PREFIXE_FAMILLE

    return re.sub(r"^I\w* ", "", liste.removeprefix(PREFIXE_FAMILLE))


def _extraits(expression, o):
    """Adresse de l'extrait sur la page de l'expression : emplois de l'année de la séance, dans sa chambre, à
    la page (50 extraits, du plus ancien au plus récent) qui le contient."""
    from listes.api import PAR_PAGE
    from listes.calculs import occurrences, slug
    from listes.models import Chambre, Classement

    annee = o.seance.jour.year
    chambre = o.seance.chambre
    uids = list(
        occurrences(
            expression=expression, classe=Classement.Classe.EMPLOI, annee=annee, chambre=chambre
        ).values_list("uid", flat=True)
    )
    page = uids.index(o.uid) // PAR_PAGE + 1 if o.uid in uids else 1
    requete = ("chambre=senat&" if chambre == Chambre.SENAT else "") + f"classe=emploi&annee={annee}"
    if page > 1:
        requete += f"&page={page}"
    return f"/indicateurs/listes-de-mots/expressions/{slug(expression)}?{requete}#extraits"


def _dernier_mot(familles):
    """Dernier emploi d'une expression active, deux lignes (porteur, 15/12/2026) : les familles de termes, et
    les trois listes par fonction des mots (arbitres, communauté politique, cadres de la guerre et de
    l'exception)."""
    from listes.calculs import PREFIXE_FAMILLE, slug
    from listes.models import Chambre, Classement, Expression, Occurrence

    actives = Expression.objects.filter(statut=Expression.Statut.ACTIVE)
    actives = (
        actives.filter(liste__startswith=PREFIXE_FAMILLE)
        if familles
        else actives.exclude(liste__startswith=PREFIXE_FAMILLE)
    )
    o = (
        Occurrence.objects.filter(expressions__in=actives, classement__classe=Classement.Classe.EMPLOI)
        .select_related("seance")
        .order_by("-seance__jour", "-uid")
        .first()
    )
    if o is None:
        return None
    e = o.expressions.filter(pk__in=actives).order_by("expression").first()
    senat = o.seance.chambre == Chambre.SENAT
    groupe = f"famille « {_nom_liste(e.liste)} »" if familles else f"liste « {_nom_liste(e.liste)} »"
    return {
        "serie": "mot-famille" if familles else "mot-liste",
        "libelle": (
            "Dernier terme repéré dans les débats, familles de termes"
            if familles
            else "Dernier mot repéré dans les débats, trois listes"
        ),
        "date": o.seance.jour,
        "texte": f"« {_nom_affiche(e.expression)} » ({groupe}), {Chambre(o.seance.chambre).label}",
        "lien": f"/indicateurs/listes-de-mots/expressions/{slug(e.expression)}"
        + ("?chambre=senat" if senat else ""),
        "tableau": _extraits(e.expression, o),
        "source": o.seance.url_compte_rendu,
    }


def _derniere_ordonnance():
    o = Ordonnance.objects.order_by("date", "numero").last()
    if o is None:
        return None
    return {
        "serie": "ordonnance",
        "libelle": "Dernière ordonnance",
        "date": o.date,
        "texte": o.titre,
        "lien": "/indicateurs/ordonnances",
        "tableau": f"/indicateurs/ordonnances?annee={o.date.year}#liste",
        "source": o.url_source or None,
    }


def _derniere_dissolution():
    d = DecretDissolution.objects.order_by("date", "identifiant_source").last()
    if d is None:
        return None
    return {
        "serie": "dissolution",
        "libelle": "Dernière dissolution d'association ou de groupement",
        "date": d.date,
        "texte": d.titre,
        "lien": "/indicateurs/dissolutions",
        "tableau": "/indicateurs/dissolutions#decrets",
        "source": d.url_source or None,
    }


def _dernier_arret_cedh():
    """Dernier arrêt de la Cour européenne des droits de l'homme contre la France (R1, porteur, 18/12/2026) :
    nom de l'affaire, issue et statut tels que lus dans la fiche HUDOC."""
    a = ArretCedh.objects.order_by("date", "identifiant_source").last()
    if a is None:
        return None
    issue = {
        ArretCedh.Categorie.VIOLATION: "au moins une violation",
        ArretCedh.Categorie.NON_VIOLATION: "aucune violation",
    }.get(a.categorie, "règlement, radiation ou autre arrêt")
    statut = "" if a.statut == ArretCedh.Statut.DEFINITIF else f", {a.get_statut_display().lower()}"
    return {
        "serie": "cedh",
        "libelle": "Dernier arrêt de la Cour européenne des droits de l'homme",
        "date": a.date,
        "texte": f"{a.titre} ({issue}{statut})",
        "lien": "/indicateurs/cedh",
        "tableau": f"/indicateurs/cedh?annee={a.date.year}#arrets",
        "source": a.url_source or None,
    }


def _dernier_titre_jo():
    titres = TitreJournalOfficiel.objects.filter(publie=True)
    t = titres.order_by("date_publication", "identifiant_source").last()
    if t is None:
        return None
    mots = ", ".join(f"« {m['expression']} »" for m in t.mots)
    return {
        "serie": "journal-officiel",
        "libelle": "Dernier texte du Journal officiel dont le titre emploie un mot suivi",
        "date": t.date_publication,
        "texte": f"{t.titre} ({mots})" if mots else t.titre,
        "lien": "/indicateurs/listes-de-mots/journal-officiel",
        "tableau": "/indicateurs/listes-de-mots/journal-officiel#liste",
        "source": t.url_source or None,
    }


@router.get("/dernieres-donnees", response=list[DerniereDonnee], tags=["référentiel"])
def dernieres_donnees(request):
    """Dernière donnée de chaque série (encadré de l'accueil) : recours au 49.3, motion de censure, décision
    du Conseil constitutionnel sur une loi, mot repéré dans les débats (trois listes, puis familles de
    termes : mot, chambre, date), arrêt de la Cour européenne des droits de l'homme, ordonnance,
    dissolution, texte du Journal officiel dont le titre emploie un
    mot suivi. Date de l'événement ; une série encore vide est omise."""
    ctx = Contexte()
    series = (
        _dernier_engagement(ctx),
        _derniere_motion(ctx),
        _derniere_decision(),
        _dernier_arret_cedh(),
        _dernier_mot(familles=False),
        _dernier_mot(familles=True),
        _derniere_ordonnance(),
        _derniere_dissolution(),
        _dernier_titre_jo(),
    )
    return [{**s, "source": s["source"] or None} for s in series if s is not None]  # adresse vide : aucune
