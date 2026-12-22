"""« Comment ce chiffre est produit » : parcours des données et code du calcul de chaque indicateur.

Demande du porteur du 06/11/2026 (transparence) : de la source jusqu'au résultat affiché, avec les volumes
réels lus dans la base à chaque étape, et le code Python **réellement exécuté** (lu dans les modules chargés
par le serveur, avec la version déployée), pour qu'il ne puisse pas différer du code qui produit les chiffres.
"""

import inspect
import re
import textwrap
from collections import Counter

from django.conf import settings

from collecte.models import EnregistrementBrut, Source
from donnees import c5 as lecture_c5
from donnees import censures as lecture_censures
from donnees import correspondance, transformation
from donnees import dissolutions as lecture_dissolutions
from donnees import historique49 as lecture_historique49
from donnees import ordonnances as lecture_ordonnances
from donnees import regimes as lecture_regimes
from donnees.legislatures import Legislatures
from donnees.models import (
    Censure,
    ClassementCensure,
    Correction,
    DecisionCC,
    DispositionCensuree,
    Engagement493,
    Loi,
    LoiCiteeQPC,
    MotionCensure,
    SaisineDC,
)

from . import (
    c1,
    c3,
    c5,
    calcul,
    censures_dc,
    dissolutions,
    facteurs,
    historique49,
    ordonnances,
    procedure_acceleree,
    regimes,
)
from .models import ResultatIndicateur

# Sources primaires de chaque indicateur (cadrage 3.1)
_DROITS = [
    Source.CONSTIT,
    Source.CC_DECISIONS,
    Source.CC_TABLES,
    Source.LEGIFRANCE,
    Source.DOLE,
    Source.AN_DOSSIERS,
    Source.SENAT_PROMULGUEES,
]
SOURCES = {
    "I1": [Source.AN_DOSSIERS],
    "I2": [Source.AN_DOSSIERS, Source.AN_SCRUTINS],
    "I3": [Source.CONSTIT, Source.DOLE, Source.AN_DOSSIERS],
    # jalon 2 (demande du porteur du 15/11/2026 : même transparence que pour les indicateurs I)
    "C1": _DROITS,
    "H": _DROITS,
    "C3A": [
        Source.CONSTIT,
        Source.CC_DECISIONS,
        Source.LEGIFRANCE,
        Source.DOLE,
        Source.AN_DOSSIERS,
        Source.SENAT_PROMULGUEES,
    ],
    "C3B": _DROITS,
    "C5": [Source.CONSTIT, Source.CC_DECISIONS],
    "FC": [Source.CONSTIT, Source.CC_DECISIONS, Source.DOLE, Source.AN_DOSSIERS, Source.SENAT_PROMULGUEES],
    "DS": [Source.JORF, Source.CE_DECISIONS],
    "OR": [Source.JORF_ORDONNANCES],
    "PA": [Source.AN_DOSSIERS, Source.DOLE, Source.SENAT_PROMULGUEES],
    "RE": [Source.JORF_REGIMES],
    "HI": [Source.AN_HISTORIQUE_49, Source.AN_DOSSIERS, Source.AN_SCRUTINS],
    "HC": [Source.CONSTIT, Source.SENAT_PROMULGUEES],
}
ENTITES = {
    "I1": ["Engagement493"],
    "I2": ["MotionCensure"],
    "I3": ["DecisionCC", "Loi"],
    "C1": ["DecisionCC", "Loi"],
    "H": ["DecisionCC", "Loi"],
    "C3A": ["DecisionCC", "Loi"],
    "C3B": ["DecisionCC", "Loi"],
    "C5": ["DecisionCC"],
    "FC": ["DecisionCC", "Loi"],
    "DS": ["DecretDissolution", "GroupementDissous", "RecoursDissolution"],
    "OR": ["Ordonnance", "ArticleLoiOrdonnances"],
    "PA": ["DossierLegislatif", "Loi"],
    "RE": ["ActeRegimeException"],
    "HI": ["EngagementHistorique", "MotionHistorique", "Engagement493", "MotionCensure"],
    "HC": ["DecisionHistoriqueCC", "DecisionCC"],
}
# code tel qu'il est enregistré (« C3a ») à partir du code de l'adresse, mis en capitales
CODES = {"C3A": "C3a", "C3B": "C3b"}
# commentaire qui ouvre le bloc de l'indicateur dans calcul.calculer()
BLOCS = {"C3a": "C3a, C3b", "C3b": "C3a, C3b", "FC": "Facteurs confondants"}
PERIODE = calcul.LEGISLATURES_JALON


def version_deployee() -> str:
    fichier = settings.RACINE_DEPOT / "VERSION"
    return fichier.read_text().strip() if fichier.exists() else "développement"


def _bloc_calcul(code: str) -> str:
    """Bloc de l'indicateur dans calcul.calculer(), du commentaire « # I1 — » au suivant."""
    lignes = inspect.getsource(calcul.calculer).splitlines()
    marque = BLOCS.get(code, code)
    debut = next(i for i, ligne in enumerate(lignes) if ligne.strip().startswith(f"# {marque} "))
    retrait = len(lignes[debut]) - len(lignes[debut].lstrip())
    # le bloc suivant commence par un commentaire au même retrait (« # C1 — », « # Facteurs confondants »)
    fin = next(
        (
            i
            for i in range(debut + 1, len(lignes))
            if re.match(rf"^ {{{retrait}}}(?:# (?:[IHCDOPR]\w*[ ,]|Facteurs)|collectes =)", lignes[i])
        ),
        len(lignes),
    )
    return textwrap.dedent("\n".join(lignes[debut:fin])).strip()


def _fonction(objet) -> dict:
    lignes, premiere = inspect.getsourcelines(objet)
    return {
        "nom": objet.__qualname__,
        "module": objet.__module__,
        "lignes": f"{premiere}-{premiere + len(lignes) - 1}",
        "source": textwrap.dedent("".join(lignes)).rstrip(),
    }


def code_calcul(code: str) -> list[dict]:
    t = transformation.Transformation
    # repérage des censures (motifs) : commun à C1, H, C3b et C5
    reperage = [t.censures, lecture_censures.censures]
    # rattachement des censures QPC aux lois et classement par famille de normes
    rattachement = [t.dispositions_qpc, t._lois_du_dispositif, t.historique]
    familles = [t.classements_c1, correspondance.classer, correspondance.familles_comptees]
    lectures: dict[str, list] = {
        "I1": [t.engagements_et_motions],
        "I2": [t.engagements_et_motions, t._rattacher_scrutins],
        "I3": [t.classer_solution, t.decisions, t._loi_deferee],
        "C1": reperage + rattachement + familles + [c1.charger, c1.lois_censurees, c1.resultats, c1.wilson],
        "H": reperage + rattachement + familles + [c1.charger, c1.lois_censurees, c1.resultats_h, c1.wilson],
        "C3a": [
            t.lois_citees_qpc,
            t.saisines_dc,
            c3.charger_c3a,
            c3.statut_c3a,
            c3.examinee_en_qpc,
            c3.resultats_c3a,
        ],
        "C3b": reperage + rattachement + [c3.charger_c3b, c3.lois_c3b, c3.categorie_c3b, c3.resultats_c3b],
        "C5": reperage
        + [
            lecture_c5.articles,
            lecture_c5.articles_cites,
            lecture_c5.comparaison,
            lecture_c5.censures_dispositif,
            c5.charger,
            c5.resultats,
        ],
        "FC": [t.saisines_dc, facteurs.charger, facteurs.resultats],
        "DS": [
            t.dissolutions,
            lecture_dissolutions.lire_decret,
            lecture_dissolutions.fondement,
            lecture_dissolutions.groupements,
            lecture_dissolutions.lire_decision,
            lecture_dissolutions.rattacher,
            dissolutions.charger,
            dissolutions.resultats,
        ],
        "OR": [
            t.ordonnances,
            lecture_ordonnances.lire_ordonnance,
            lecture_ordonnances.fondement,
            lecture_ordonnances.lire_article,
            lecture_ordonnances.ratifiees,
            lecture_ordonnances.ordonnances_citees,
            ordonnances.charger,
            ordonnances.echeance,
            ordonnances.resultats,
        ],
        "PA": [
            t.dossiers,
            t.lois,
            procedure_acceleree.charger,
            procedure_acceleree.legislature_a_la_date,
            procedure_acceleree.classer,
            procedure_acceleree.resultats,
        ],
        "RE": [
            t.regimes,
            lecture_regimes.lire_article,
            lecture_regimes.lire_phrase,
            regimes.charger,
            regimes.periodes,
            regimes.episodes,
            regimes.jours_par_an,
            regimes.resultats,
        ],
        "HI": [
            t.historique_49,
            lecture_historique49.engagements,
            lecture_historique49.motions_spontanees,
            lecture_historique49.correction,
            historique49.charger,
            historique49.resultats,
        ],
        "HC": [
            t._decision_historique,
            censures_dc.charger,
            censures_dc.resultats,
        ],
    }
    lecture = lectures[code]
    bloc = {
        "nom": f"calculer() — bloc {BLOCS.get(code, code)}",
        "module": calcul.__name__,
        "lignes": "",
        "source": _bloc_calcul(code),
    }
    communs = [_fonction(calcul.periodes), _fonction(calcul._compter)] if code.startswith("I") else []
    return [_fonction(f) for f in lecture] + communs + [bloc]


def _faits(code: str) -> list[dict]:
    """Volumes à chaque étape, comptés avec la même règle que le calcul (législature à la date du fait)."""
    legs = Legislatures()
    dans = lambda jour: legs.a_la_date(jour) in PERIODE  # noqa: E731
    periode = f"{PERIODE[0]}e à {PERIODE[-1]}e législature"
    if code == "I1":
        tous = list(Engagement493.objects.all())
        retenus = [e for e in tous if dans(e.date)]
        return [
            {"libelle": "engagements 49.3 lus dans les dossiers", "nombre": len(tous)},
            {"libelle": f"retenus ({periode})", "nombre": len(retenus)},
            {"libelle": "dont textes budgétaires", "nombre": sum(e.budgetaire for e in retenus)},
        ]
    if code == "I2":
        motions = list(MotionCensure.objects.all())
        retenues = [m for m in motions if dans(m.date_depot)]
        rattachements = Counter(m.mode_rattachement_scrutin for m in retenues if m.scrutin_id)
        return [
            {"libelle": "motions de censure lues dans les dossiers", "nombre": len(motions)},
            {"libelle": f"retenues ({periode})", "nombre": len(retenues)},
            {"libelle": "dont votées (scrutin rattaché)", "nombre": sum(1 for m in retenues if m.scrutin_id)},
        ] + [
            {"libelle": f"scrutin rattaché par : {mode}", "nombre": n}
            for mode, n in sorted(rattachements.items())
        ]
    if code == "DS":
        return _faits_ds()
    if code == "OR":
        return _faits_or()
    if code == "RE":
        return _faits_re()
    if code == "PA":
        return _faits_pa()
    if code == "HI":
        return _faits_hi()
    if code == "HC":
        return _faits_hc()
    if code != "I3":
        return _faits_jalon2(code)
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
            "libelle": f"écartées : hors période ({periode})",
            "nombre": lois.filter(annexe="").exclude(legislature_id__in=PERIODE).count(),
        },
        {
            "libelle": "retenues : lois ordinaires et organiques",
            "nombre": lois.filter(annexe="", legislature_id__in=PERIODE).count(),
        },
        {
            "libelle": f"lois promulguées, dénominateur ({periode}, hors traités et lois constitutionnelles)",
            "nombre": sum(1 for lo in promulguees.only("date_promulgation") if dans(lo.date_promulgation)),
        },
    ]


def _faits_ds() -> list[dict]:
    """Volumes des dissolutions : décrets lus au Journal officiel, retenus par fondement depuis 2000,
    groupements, décisions du Conseil d'État lues et rattachées."""
    from donnees.models import DecretDissolution, GroupementDissous, RecoursDissolution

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


def _faits_or() -> list[dict]:
    """Volumes des ordonnances : textes lus au Journal officiel, retenus par fondement depuis 2000, ratifiés,
    articles de loi d'habilitation."""
    from donnees.models import ArticleLoiOrdonnances, Ordonnance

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


def _faits_pa() -> list[dict]:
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


def _faits_re() -> list[dict]:
    """Volumes des régimes d'exception : articles lus au Journal officiel, actes lus, par acte et par régime
    depuis 1990."""
    from donnees.models import ActeRegimeException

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


def _faits_hi() -> list[dict]:
    """Volumes de la série depuis 1958 : faits historiques (législatures 1 à 14) et faits des données
    ouvertes (à partir de la 15e)."""
    from donnees.models import EngagementHistorique, MotionHistorique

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


def _faits_hc() -> list[dict]:
    """Volumes de la série depuis 1959 : décisions anciennes (table à part) et décisions DC depuis la 12e
    législature, sur une loi ordinaire ou organique."""
    from donnees.models import DecisionHistoriqueCC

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


def _faits_jalon2(code: str) -> list[dict]:
    """Volumes du jalon 2, lus dans la base avec les mêmes filtres que `charger()` de chaque indicateur."""
    debut = c1.DEBUT
    lois = Loi.objects.filter(date_promulgation__gte=debut).exclude(
        nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE]
    )
    decisions = DecisionCC.objects.filter(date__gte=debut)
    dc_lois = decisions.filter(nature="DC", nature_qualifiee__in=["DC03", "DC04"], annexe="")
    qpc = decisions.filter(nature="QPC")
    censures = Censure.objects.filter(decision__date__gte=debut)
    motifs = Counter(censures.values_list("motif", flat=True))
    libelles = dict(Censure.Motif.choices)
    lignes = [
        {
            "libelle": "décisions DC sur une loi depuis 2010 (CONSTIT et site du Conseil)",
            "nombre": dc_lois.count(),
        },
        {"libelle": "décisions QPC depuis 2010", "nombre": qpc.count()},
        {"libelle": "censures repérées dans les motifs (DC et QPC)", "nombre": censures.count()},
    ] + [{"libelle": f"censures : {libelles.get(m, m)}", "nombre": n} for m, n in sorted(motifs.items())]
    if code in ("C1", "H", "C3b"):
        fond = censures.filter(motif=Censure.Motif.FOND)
        disp = DispositionCensuree.objects.filter(
            censure__in=fond, censure__decision__nature="QPC", au_dispositif=True
        )
        modes = dict(DispositionCensuree.Rattachement.choices)
        lignes += [
            {
                "libelle": f"dispositions censurées au fond en QPC, rattachées par : {modes.get(m, m)}",
                "nombre": n,
            }
            for m, n in sorted(Counter(disp.values_list("mode_rattachement", flat=True)).items())
        ]
    if code in ("C1", "H"):
        origines = dict(ClassementCensure.Origine.choices)
        classement = ClassementCensure.objects.filter(censure__in=fond)
        lignes += [
            {"libelle": f"censures au fond classées par famille : {origines.get(o, o)}", "nombre": n}
            for o, n in sorted(Counter(classement.values_list("origine", flat=True)).items())
        ]
        lignes.append(
            {
                "libelle": "lois promulguées depuis 2010 (hors traités et lois constitutionnelles)",
                "nombre": lois.count(),
            }
        )
    if code == "H":
        # même règle que le calcul : familles comptées (correspondance.familles_comptees), puis familles de H
        dans_h = sum(
            1
            for cl in classement.select_related("famille_principale").prefetch_related("familles_secondaires")
            if correspondance.familles_comptees(
                cl.famille_principale.numero, [f.numero for f in cl.familles_secondaires.all()], cl.origine
            )
            & c1.FAMILLES_H
        )
        lignes.append(
            {
                "libelle": "censures au fond comptées dans une famille de H (1, 2, 3 ou 5)",
                "nombre": dans_h,
            }
        )
    if code == "C3a":
        ordinaires = lois.filter(hors_periode=False).exclude(nature=Loi.Nature.ORGANIQUE)
        cites = dict(LoiCiteeQPC.Mode.choices)
        lignes = [
            {
                "libelle": "lois ordinaires promulguées depuis 2010 (dénominateur)",
                "nombre": ordinaires.count(),
            },
            {
                "libelle": "dont déférées au Conseil avant promulgation",
                "nombre": ordinaires.filter(pk__in=c3.lois_deferees()).count(),
            },
            {"libelle": "décisions QPC depuis 2010", "nombre": qpc.count()},
        ] + [
            {"libelle": f"lois citées par une décision QPC : {cites.get(m, m)}", "nombre": n}
            for m, n in sorted(Counter(LoiCiteeQPC.objects.values_list("mode", flat=True)).items())
        ]
    if code == "C5":
        lignes.append(
            {
                "libelle": "articles distincts censurés au dispositif comme cavaliers ou pour l'entonnoir",
                # (décision, article) distincts, comme le calcul
                "nombre": DispositionCensuree.objects.filter(
                    au_dispositif=True,
                    censure__motif__in=[
                        Censure.Motif.CAVALIER,
                        Censure.Motif.CAVALIER_FINANCIER,
                        Censure.Motif.ENTONNOIR,
                    ],
                    censure__decision__in=dc_lois,
                )
                .values_list("censure__decision_id", "article")
                .distinct()
                .count(),
            }
        )
    if code == "FC":
        origines = dict(SaisineDC.Origine.choices)
        lignes = [
            {
                "libelle": "lois promulguées depuis 2010 (hors traités et lois constitutionnelles)",
                "nombre": lois.count(),
            },
            {"libelle": "décisions DC sur une loi depuis 2010", "nombre": dc_lois.count()},
            {"libelle": "décisions QPC depuis 2010", "nombre": qpc.count()},
        ] + [
            {"libelle": f"saisines avant promulgation, lues dans : {origines.get(o, o)}", "nombre": n}
            for o, n in sorted(Counter(SaisineDC.objects.values_list("origine", flat=True)).items())
        ]
    return lignes


def production(code: str) -> dict:
    cle = code.upper()
    sources = SOURCES[cle]
    code = CODES.get(cle, cle)
    fichiers = [c for c in calcul.dernieres_collectes() if c.source in sources]
    dernier = ResultatIndicateur.dernier(code)
    resultats = (
        ResultatIndicateur.objects.filter(lot_id=dernier.lot_id, definition=dernier.definition)
        if dernier
        else None
    )
    return {
        "code": code,
        "version": version_deployee(),
        "sources": [
            {
                "source": c.source,
                "fichier": c.nom_fichier,
                "url": c.url_publique,
                "legislature": c.legislature,
                "date_collecte": c.date_collecte,
                "last_modified": c.last_modified,
                "md5_publie": c.md5_publie,
                "md5_calcule": c.md5_calcule,
            }
            for c in sorted(fichiers, key=lambda c: (c.source, c.legislature or 0, c.nom_fichier))
        ],
        "brut": [
            {
                "source": s,
                "courants": EnregistrementBrut.objects.filter(source=s, est_courant=True).count(),
                "versions": EnregistrementBrut.objects.filter(source=s).count(),
            }
            for s in sources
        ],
        "faits": _faits(code),
        "corrections": Correction.objects.filter(entite__in=ENTITES[cle]).count(),
        "resultats": {
            "nombre": resultats.count() if resultats is not None else 0,
            "lot": str(dernier.lot_id) if dernier else None,
            "date_calcul": dernier.date_calcul if dernier else None,
            "definition_version": dernier.definition.version if dernier else None,
        },
        "code_source": code_calcul(code),
    }
