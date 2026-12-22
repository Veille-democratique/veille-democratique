"""Volumes lus dans la base à chaque étape, par indicateur (page « Comment ce chiffre est produit »).

Une fonction par indicateur, déclarée dans le registre (`registre.py`) : elle compte les faits avec les mêmes
règles que le calcul, et renvoie des lignes `{"libelle", "nombre"}`.
"""

from collections import Counter

from collecte.models import EnregistrementBrut, Source
from donnees import correspondance
from donnees.legislatures import Legislatures
from donnees.models import (
    ActeRegimeException,
    ArticleLoiOrdonnances,
    Censure,
    ClassementCensure,
    DecisionCC,
    DecisionHistoriqueCC,
    DecretDissolution,
    DispositionCensuree,
    Engagement493,
    EngagementHistorique,
    GroupementDissous,
    Loi,
    LoiCiteeQPC,
    MotionCensure,
    MotionHistorique,
    Ordonnance,
    RecoursDissolution,
    SaisineDC,
)

from . import c1, c3, censures_dc, dissolutions, historique49, ordonnances, procedure_acceleree, regimes
from .lignes import LEGISLATURES_JALON

PERIODE = f"{LEGISLATURES_JALON[0]}e à {LEGISLATURES_JALON[-1]}e législature"


def _dans_la_periode():
    """Test « ce jour est dans la période », avec la même règle que le calcul (législature à la date)."""
    legs = Legislatures()
    return lambda jour: legs.a_la_date(jour) in LEGISLATURES_JALON


def volumes_i1() -> list[dict]:
    dans = _dans_la_periode()
    tous = list(Engagement493.objects.all())
    retenus = [e for e in tous if dans(e.date)]
    return [
        {"libelle": "engagements 49.3 lus dans les dossiers", "nombre": len(tous)},
        {"libelle": f"retenus ({PERIODE})", "nombre": len(retenus)},
        {"libelle": "dont textes budgétaires", "nombre": sum(e.budgetaire for e in retenus)},
    ]


def volumes_i2() -> list[dict]:
    dans = _dans_la_periode()
    motions = list(MotionCensure.objects.all())
    retenues = [m for m in motions if dans(m.date_depot)]
    rattachements = Counter(m.mode_rattachement_scrutin for m in retenues if m.scrutin_id)
    return [
        {"libelle": "motions de censure lues dans les dossiers", "nombre": len(motions)},
        {"libelle": f"retenues ({PERIODE})", "nombre": len(retenues)},
        {"libelle": "dont votées (scrutin rattaché)", "nombre": sum(1 for m in retenues if m.scrutin_id)},
    ] + [
        {"libelle": f"scrutin rattaché par : {mode}", "nombre": n}
        for mode, n in sorted(rattachements.items())
    ]


def volumes_i3() -> list[dict]:
    dans = _dans_la_periode()
    toutes = DecisionCC.objects.filter(nature=DecisionCC.Nature.DC)
    lois = toutes.filter(nature_qualifiee__in=["DC03", "DC04"])
    promulguees = Loi.objects.exclude(nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE])
    return [
        {"libelle": "décisions DC lues dans le fonds CONSTIT", "nombre": toutes.count()},
        {"libelle": "écartées : traités (DC01)", "nombre": toutes.filter(nature_qualifiee="DC01").count()},
        {
            "libelle": "écartées : règlements des assemblées (DC02)",
            "nombre": toutes.filter(nature_qualifiee="DC02").count(),
        },
        {"libelle": "écartées : décisions annexes sur une loi", "nombre": lois.exclude(annexe="").count()},
        {
            "libelle": f"écartées : hors période ({PERIODE})",
            "nombre": lois.filter(annexe="").exclude(legislature_id__in=LEGISLATURES_JALON).count(),
        },
        {
            "libelle": "retenues : lois ordinaires et organiques",
            "nombre": lois.filter(annexe="", legislature_id__in=LEGISLATURES_JALON).count(),
        },
        {
            "libelle": f"lois promulguées, dénominateur ({PERIODE}, hors traités et lois constitutionnelles)",
            "nombre": sum(1 for lo in promulguees.only("date_promulgation") if dans(lo.date_promulgation)),
        },
    ]


def _lois_promulguees():
    return Loi.objects.filter(date_promulgation__gte=c1.DEBUT).exclude(
        nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE]
    )


def _decisions_dc():
    return DecisionCC.objects.filter(
        date__gte=c1.DEBUT, nature="DC", nature_qualifiee__in=["DC03", "DC04"], annexe=""
    )


def _nombre_qpc() -> dict:
    nombre = DecisionCC.objects.filter(date__gte=c1.DEBUT, nature="QPC").count()
    return {"libelle": "décisions QPC depuis 2010", "nombre": nombre}


def _nombre_lois() -> dict:
    return {
        "libelle": "lois promulguées depuis 2010 (hors traités et lois constitutionnelles)",
        "nombre": _lois_promulguees().count(),
    }


def _par_valeur(valeurs, choix, prefixe: str) -> list[dict]:
    """Une ligne par valeur d'un champ à choix, avec son libellé."""
    noms = dict(choix)
    return [
        {"libelle": f"{prefixe} : {noms.get(v, v)}", "nombre": n} for v, n in sorted(Counter(valeurs).items())
    ]


def _censures_reperees() -> list[dict]:
    """Commun à C1, H, C3b et C5 : décisions lues et censures repérées dans leurs motifs, par motif."""
    censures = Censure.objects.filter(decision__date__gte=c1.DEBUT)
    return [
        {
            "libelle": "décisions DC sur une loi depuis 2010 (CONSTIT et site du Conseil)",
            "nombre": _decisions_dc().count(),
        },
        _nombre_qpc(),
        {"libelle": "censures repérées dans les motifs (DC et QPC)", "nombre": censures.count()},
    ] + _par_valeur(censures.values_list("motif", flat=True), Censure.Motif.choices, "censures")


def _censures_au_fond():
    return Censure.objects.filter(decision__date__gte=c1.DEBUT, motif=Censure.Motif.FOND)


def volumes_c3b() -> list[dict]:
    dispositions = DispositionCensuree.objects.filter(
        censure__in=_censures_au_fond(), censure__decision__nature="QPC", au_dispositif=True
    )
    return _censures_reperees() + _par_valeur(
        dispositions.values_list("mode_rattachement", flat=True),
        DispositionCensuree.Rattachement.choices,
        "dispositions censurées au fond en QPC, rattachées par",
    )


def volumes_c1() -> list[dict]:
    """Mêmes étapes que C3b, puis le classement par famille et le dénominateur."""
    classements = ClassementCensure.objects.filter(censure__in=_censures_au_fond())
    return (
        volumes_c3b()
        + _par_valeur(
            classements.values_list("origine", flat=True),
            ClassementCensure.Origine.choices,
            "censures au fond classées par famille",
        )
        + [_nombre_lois()]
    )


def volumes_h() -> list[dict]:
    """Mêmes étapes que C1, puis les censures comptées dans une famille de H, avec la règle du calcul :
    familles comptées (correspondance.familles_comptees), puis familles de H."""
    classements = ClassementCensure.objects.filter(censure__in=_censures_au_fond())
    dans_h = sum(
        1
        for cl in classements.select_related("famille_principale").prefetch_related("familles_secondaires")
        if correspondance.familles_comptees(
            cl.famille_principale.numero, [f.numero for f in cl.familles_secondaires.all()], cl.origine
        )
        & c1.FAMILLES_H
    )
    return volumes_c1() + [
        {"libelle": "censures au fond comptées dans une famille de H (1, 2, 3 ou 5)", "nombre": dans_h}
    ]


def volumes_c3a() -> list[dict]:
    ordinaires = _lois_promulguees().filter(hors_periode=False).exclude(nature=Loi.Nature.ORGANIQUE)
    return [
        {"libelle": "lois ordinaires promulguées depuis 2010 (dénominateur)", "nombre": ordinaires.count()},
        {
            "libelle": "dont déférées au Conseil avant promulgation",
            "nombre": ordinaires.filter(pk__in=c3.lois_deferees()).count(),
        },
        _nombre_qpc(),
    ] + _par_valeur(
        LoiCiteeQPC.objects.values_list("mode", flat=True),
        LoiCiteeQPC.Mode.choices,
        "lois citées par une décision QPC",
    )


def volumes_c5() -> list[dict]:
    # (décision, article) distincts, comme le calcul
    articles = (
        DispositionCensuree.objects.filter(
            au_dispositif=True,
            censure__motif__in=[
                Censure.Motif.CAVALIER,
                Censure.Motif.CAVALIER_FINANCIER,
                Censure.Motif.ENTONNOIR,
            ],
            censure__decision__in=_decisions_dc(),
        )
        .values_list("censure__decision_id", "article")
        .distinct()
    )
    return _censures_reperees() + [
        {
            "libelle": "articles distincts censurés au dispositif comme cavaliers ou pour l'entonnoir",
            "nombre": articles.count(),
        }
    ]


def volumes_fc() -> list[dict]:
    return [
        _nombre_lois(),
        {"libelle": "décisions DC sur une loi depuis 2010", "nombre": _decisions_dc().count()},
        _nombre_qpc(),
    ] + _par_valeur(
        SaisineDC.objects.values_list("origine", flat=True),
        SaisineDC.Origine.choices,
        "saisines avant promulgation, lues dans",
    )


def volumes_ds() -> list[dict]:
    """Volumes des dissolutions : décrets lus au Journal officiel, retenus par fondement depuis 2000,
    groupements, décisions du Conseil d'État lues et rattachées."""
    textes = EnregistrementBrut.objects.filter(source=Source.JORF, est_courant=True)
    serie = DecretDissolution.objects.filter(date__year__gte=dissolutions.DEBUT)
    fondements = dict(DecretDissolution.Fondement.choices)
    modes = dict(RecoursDissolution.Rattachement.choices)
    return (
        [
            {
                "libelle": "décrets « portant dissolution » lus au Journal officiel (toutes dates)",
                "nombre": textes.filter(identifiant_source__startswith="JORFTEXT").count(),
            },
            {
                "libelle": "décrets retenus, depuis 1990 (fondement reconnu dans les visas)",
                "nombre": DecretDissolution.objects.count(),
            },
        ]
        + [
            {"libelle": f"depuis {dissolutions.DEBUT}, fondement : {fondements[f]}", "nombre": n}
            for f, n in sorted(Counter(serie.values_list("fondement", flat=True)).items())
        ]
        + [
            {
                "libelle": f"groupements dissous depuis {dissolutions.DEBUT} (hors supporters)",
                "nombre": GroupementDissous.objects.filter(decret__in=serie)
                .exclude(decret__fondement="sport")
                .count(),
            },
            {
                "libelle": "décrets dont les articles ne nomment pas les groupements",
                "nombre": serie.filter(noms_lus=False).count(),
            },
            {
                "libelle": "décisions du Conseil d'État lues (dissolution, article L. 212-1)",
                "nombre": EnregistrementBrut.objects.filter(
                    source=Source.CE_DECISIONS, est_courant=True
                ).count(),
            },
        ]
        + [
            {"libelle": f"décisions rattachées {modes[m]}", "nombre": n}
            for m, n in sorted(
                Counter(RecoursDissolution.objects.values_list("rattachement", flat=True)).items()
            )
        ]
    )


def volumes_or() -> list[dict]:
    """Volumes des ordonnances : textes lus au Journal officiel, retenus par fondement depuis 2000, ratifiés,
    articles de loi d'habilitation."""
    brut = EnregistrementBrut.objects.filter(source=Source.JORF_ORDONNANCES, est_courant=True)
    serie = Ordonnance.objects.filter(date__year__gte=ordonnances.DEBUT)
    fondements = dict(Ordonnance.Fondement.choices)
    articles = ArticleLoiOrdonnances.objects.filter(loi_date__year__gte=ordonnances.DEBUT)
    return (
        [
            {
                "libelle": "textes de nature « ordonnance » lus au Journal officiel (toutes dates)",
                "nombre": brut.filter(identifiant_source__startswith="JORFTEXT").count(),
            },
            {
                "libelle": "ordonnances numérotées depuis 1958, un texte par numéro",
                "nombre": Ordonnance.objects.count(),
            },
        ]
        + [
            {"libelle": f"depuis {ordonnances.DEBUT}, fondement : {fondements[f]}", "nombre": n}
            for f, n in sorted(Counter(serie.values_list("fondement", flat=True)).items())
        ]
        + [
            {
                "libelle": f"ordonnances de l'article 38 depuis {ordonnances.DEBUT} ratifiées expressément",
                "nombre": serie.filter(fondement="38").exclude(ratification=None).count(),
            },
            {
                "libelle": "articles de loi lus au Journal officiel (ratification ou habilitation)",
                "nombre": brut.filter(identifiant_source__startswith="JORFARTI").count(),
            },
            {
                "libelle": f"articles d'habilitation depuis {ordonnances.DEBUT}",
                "nombre": articles.filter(habilite=True).count(),
            },
            {
                "libelle": f"articles de ratification depuis {ordonnances.DEBUT}",
                "nombre": articles.filter(ratifie=True).count(),
            },
        ]
    )


def volumes_pa() -> list[dict]:
    """Volumes de G7 : lois promulguées de la période, puis chaque catégorie (même règle que le calcul)."""
    lois, legislatures = procedure_acceleree.charger()
    dans = [
        lo
        for lo in lois
        if procedure_acceleree.legislature_a_la_date(legislatures, lo.date_promulgation)
        in procedure_acceleree.LEGISLATURES
    ]
    c = Counter(procedure_acceleree.classer(lo) for lo in dans)
    return [
        {"libelle": "lois promulguées depuis la 15e législature", "nombre": len(dans)},
        {"libelle": "écartées : traités", "nombre": c["ecartees_traites"]},
        {
            "libelle": "écartées : lois de finances et de financement de la sécurité sociale",
            "nombre": c["ecartees_finances"],
        },
        {"libelle": "écartées : lois constitutionnelles", "nombre": c["ecartees_constitutionnelles"]},
        {"libelle": "procédure inconnue (pas de dossier à l'Assemblée)", "nombre": c["sans_dossier"]},
        {"libelle": "retenues, dénominateur", "nombre": c["acceleree"] + c["non_acceleree"]},
        {"libelle": "dont procédure accélérée", "nombre": c["acceleree"]},
    ]


def volumes_re() -> list[dict]:
    """Volumes des régimes d'exception : articles lus au Journal officiel, actes lus, par acte et par régime
    depuis 1990."""
    brut = EnregistrementBrut.objects.filter(source=Source.JORF_REGIMES, est_courant=True)
    serie = ActeRegimeException.objects.filter(date__year__gte=regimes.DEBUT)
    actes = dict(ActeRegimeException.Acte.choices)
    noms = dict(ActeRegimeException.Regime.choices)
    return [
        {"libelle": "articles de loi ou de décret lus au Journal officiel", "nombre": brut.count()},
        {
            "libelle": "actes lus (une phrase par acte, toutes dates)",
            "nombre": ActeRegimeException.objects.count(),
        },
    ] + [
        {"libelle": f"depuis {regimes.DEBUT}, {noms[r]} : {actes[a]}", "nombre": n}
        for (r, a), n in sorted(Counter(serie.values_list("regime", "acte")).items())
    ]


def volumes_hi() -> list[dict]:
    """Volumes de la série depuis 1958 : faits historiques (législatures 1 à 14) et faits des données
    ouvertes (à partir de la 15e)."""
    engagements, motions = historique49.charger()
    ouverte = historique49.PREMIERE_OUVERTE
    return [
        {"libelle": "engagements lus dans la page de l'Assemblée (1re à 14e législature)",
         "nombre": EngagementHistorique.objects.count()},
        {"libelle": "motions lues dans les pages de l'Assemblée (1re à 14e législature)",
         "nombre": MotionHistorique.objects.count()},
        {"libelle": f"engagements retenus, toutes législatures (données ouvertes depuis la {ouverte}e)",
         "nombre": len(engagements)},
        {"libelle": "dont textes budgétaires", "nombre": sum(e["budgetaire"] for e in engagements)},
        {"libelle": "motions retenues, toutes législatures", "nombre": len(motions)},
        {"libelle": "dont adoptées", "nombre": sum(m["adoptee"] for m in motions)},
    ]  # fmt: skip


def volumes_hc() -> list[dict]:
    """Volumes de la série depuis 1959 : décisions anciennes (table à part) et décisions DC depuis la 12e
    législature, sur une loi ordinaire ou organique."""
    decisions, promulguees = censures_dc.charger()
    return [
        {"libelle": "décisions DC avant la 12e législature (toutes natures)",
         "nombre": DecisionHistoriqueCC.objects.count()},
        {"libelle": "décisions DC sur une loi ordinaire ou organique, depuis 1959", "nombre": len(decisions)},
        {"libelle": "dont censures (non-conformité totale ou partielle)",
         "nombre": sum(d["censure"] for d in decisions)},
        {"libelle": "lois ordinaires promulguées de la liste du Sénat (hors traités)",
         "nombre": len(promulguees)},
    ]  # fmt: skip
