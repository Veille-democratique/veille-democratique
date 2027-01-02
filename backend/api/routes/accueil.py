"""Dernières données de chaque série, pour l'encadré de la page d'accueil (décisions du porteur du
15/12/2026), et événements récents, pour le fil Atom du site (porteur, 01/01/2027).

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
from indicateurs.models import LotCalcul

router = Router()


class DerniereDonnee(Schema):
    serie: str
    libelle: str
    date: dt.date
    texte: str
    lien: str
    tableau: str
    source: str | None


class Evenement(Schema):
    id: str
    serie: str
    libelle: str
    date: dt.date
    texte: str
    lien: str
    tableau: str
    source: str | None


class EvenementsSortie(Schema):
    mise_a_jour: dt.datetime | None
    evenements: list[Evenement]


def _periode(x):
    return f"{x['legislature']}/{x['annee_parlementaire']}"


def _fiche_engagement(e, ctx):
    x = _engagement(e, ctx)
    return {
        "id": x["uid"],
        "serie": "49-3",
        "date": x["date"],
        "texte": x["texte"] or "",
        "lien": (page := f"/indicateurs/49-3/{_periode(x)}"),
        "tableau": f"{page}#detail",
        "source": x["texte_url"] or x["source"]["url"],
    }


def _fiche_motion(m, ctx):
    x = _motion(m, ctx)
    procedure = "après un 49.3" if x["alinea"] == 3 else "spontanée (article 49, alinéa 2)"
    s = x["scrutin"]
    if s:
        sort = {"adopté": "adoptée", "rejeté": "rejetée"}.get(s["sort"], s["sort"])  # accord avec « motion »
        issue = f"{sort}, {s['pour']} voix pour, {s['seuil']} requises"
    elif x["statut"] == MotionCensure.Statut.RETIREE:
        issue = "retirée"
    else:
        issue = "aucun vote enregistré"  # vote à venir, ou motion jamais mise aux voix
    return {
        "id": m.identifiant_source,
        "serie": "motion",
        "date": x["date_depot"],
        "texte": f"Motion {procedure} : {issue}",
        "lien": (page := f"/indicateurs/motions-de-censure/{_periode(x)}"),
        "tableau": f"{page}#detail",
        "source": s["url"] if s else x["source"]["url"],
    }


def _decisions_lois():
    """Lois ordinaires et organiques, comme le taux de censure (traités et règlements : page à part)."""
    return _decisions(None, None, None, False).filter(
        nature_qualifiee__in=[DecisionCC.NatureQualifiee.DC03, DecisionCC.NatureQualifiee.DC04]
    )


def _fiche_decision(d, ctx):
    x = _decision(d)
    issue = DecisionCC.Issue(x["issue"]).label.lower() if x["issue"] else "issue non renseignée"
    return {
        "id": x["numero"],
        "serie": "decision",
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


def _fiche_ordonnance(o, ctx):
    return {
        "id": o.identifiant_source,
        "serie": "ordonnance",
        "date": o.date,
        "texte": o.titre,
        "lien": "/indicateurs/ordonnances",
        "tableau": f"/indicateurs/ordonnances?annee={o.date.year}#liste",
        "source": o.url_source or None,
    }


def _fiche_dissolution(d, ctx):
    return {
        "id": d.identifiant_source,
        "serie": "dissolution",
        "date": d.date,
        "texte": d.titre,
        "lien": "/indicateurs/dissolutions",
        "tableau": "/indicateurs/dissolutions#decrets",
        "source": d.url_source or None,
    }


def _fiche_arret_cedh(a, ctx):
    """Arrêt de la Cour européenne des droits de l'homme contre la France (R1, porteur, 18/12/2026) : nom de
    l'affaire, issue et statut tels que lus dans la fiche HUDOC."""
    issue = {
        ArretCedh.Categorie.VIOLATION: "au moins une violation",
        ArretCedh.Categorie.NON_VIOLATION: "aucune violation",
    }.get(a.categorie, "règlement, radiation ou autre arrêt")
    statut = "" if a.statut == ArretCedh.Statut.DEFINITIF else f", {a.get_statut_display().lower()}"
    return {
        "id": a.identifiant_source,
        "serie": "cedh",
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


# Séries de faits : libellé de l'encadré, libellé du fil, lignes dans l'ordre chronologique, fiche
SERIES = {
    "49-3": (
        "Dernier recours au 49.3",
        "Recours au 49.3",
        lambda: _engagements(None, None, None).order_by("date", "uid"),
        _fiche_engagement,
    ),
    "motion": (
        "Dernière motion de censure",
        "Motion de censure",
        lambda: _motions(None, None).order_by("date_depot", "identifiant"),
        _fiche_motion,
    ),
    "decision": (
        "Dernière décision du Conseil constitutionnel sur une loi",
        "Conseil constitutionnel",
        _decisions_lois,
        _fiche_decision,
    ),
    "cedh": (
        "Dernier arrêt de la Cour européenne des droits de l'homme",
        "Cour européenne des droits de l'homme",
        lambda: ArretCedh.objects.order_by("date", "identifiant_source"),
        _fiche_arret_cedh,
    ),
    "ordonnance": (
        "Dernière ordonnance",
        "Journal officiel",
        lambda: Ordonnance.objects.order_by("date", "numero"),
        _fiche_ordonnance,
    ),
    "dissolution": (
        "Dernière dissolution d'association ou de groupement",
        "Journal officiel",
        lambda: DecretDissolution.objects.order_by("date", "identifiant_source"),
        _fiche_dissolution,
    ),
}


def _dernier(serie, ctx):
    libelle, _, lignes, fiche = SERIES[serie]
    x = lignes().last()
    return {**fiche(x, ctx), "libelle": libelle} if x is not None else None


@router.get("/dernieres-donnees", response=list[DerniereDonnee], tags=["référentiel"])
def dernieres_donnees(request):
    """Dernière donnée de chaque série (encadré de l'accueil) : recours au 49.3, motion de censure, décision
    du Conseil constitutionnel sur une loi, mot repéré dans les débats (trois listes, puis familles de
    termes : mot, chambre, date), arrêt de la Cour européenne des droits de l'homme, ordonnance,
    dissolution, texte du Journal officiel dont le titre emploie un
    mot suivi. Date de l'événement ; une série encore vide est omise."""
    ctx = Contexte()
    series = (
        _dernier("49-3", ctx),
        _dernier("motion", ctx),
        _dernier("decision", ctx),
        _dernier("cedh", ctx),
        _dernier_mot(familles=False),
        _dernier_mot(familles=True),
        _dernier("ordonnance", ctx),
        _dernier("dissolution", ctx),
        _dernier_titre_jo(),
    )
    return [{**s, "source": s["source"] or None} for s in series if s is not None]  # adresse vide : aucune


MAX_EVENEMENTS = 50


@router.get("/evenements", response=EvenementsSortie, tags=["référentiel"])
def evenements(request):
    """Les 50 événements les plus récents, toutes séries de faits confondues, du plus récent au plus ancien :
    recours au 49.3, motions de censure, décisions du Conseil constitutionnel sur une loi, arrêts de la Cour
    européenne des droits de l'homme contre la France, ordonnances, dissolutions. Les mots des débats n'y
    sont pas (classement par une intelligence artificielle). `date` est celle de l'événement, qui peut
    arriver sur le site plus tard ; `id`, stable, permet de reconnaître un événement déjà vu. `mise_a_jour` :
    dernier calcul des données. Une motion de censure y entre une fois votée ou retirée. Mêmes entrées dans le
    fil Atom du site, /fil.xml."""
    ctx = Contexte()
    res = []
    for serie, (_, libelle, lignes, fiche) in SERIES.items():
        qs = lignes()
        if serie == "motion":
            # Un lecteur de flux garde souvent la première version d'une entrée : attendre l'issue
            qs = qs.exclude(statut=MotionCensure.Statut.NON_VOTEE)
        for x in qs.reverse()[:MAX_EVENEMENTS]:
            f = fiche(x, ctx)
            res.append(
                {**f, "libelle": libelle, "id": f"{f['serie']}:{f['id']}", "source": f["source"] or None}
            )
    res.sort(key=lambda e: (e["date"], e["id"]), reverse=True)
    lot = LotCalcul.objects.order_by("-date_calcul").first()
    return {"mise_a_jour": lot.date_calcul if lot else None, "evenements": res[:MAX_EVENEMENTS]}
