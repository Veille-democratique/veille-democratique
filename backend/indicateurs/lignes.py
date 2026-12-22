"""Calcul de chaque indicateur : une fonction par indicateur, qui renvoie des lignes de même forme.

Chaque fonction `lignes_…` reçoit le `Contexte` du lot et renvoie des dictionnaires : `periode_type`,
`periode`, `ventilation`, `numerateur`, et s'il y a lieu `denominateur`, `bornes`, `serie`, `incomplet`.
`calcul.calculer()` les enregistre ; le registre (`registre.py`) dit quelle fonction sert à quel indicateur.
La page « Comment ce chiffre est produit » montre ces fonctions telles quelles (audit du 14/12/2026, A2).
"""

import datetime as dt
from collections import Counter, defaultdict
from functools import cached_property

from django.utils import timezone

from donnees.legislatures import Legislatures
from donnees.models import DecisionCC, Engagement493, Loi, MotionCensure
from donnees.sessions import annee_parlementaire, type_session

from . import (
    c1,
    c3,
    c5,
    censures_dc,
    dissolutions,
    facteurs,
    historique49,
    ordonnances,
    procedure_acceleree,
    regimes,
)
from .models import ResultatIndicateur

LEGISLATURES_JALON = (15, 16, 17)


class Contexte:
    """Ce que les indicateurs d'un même lot partagent : législatures, date du calcul, lois censurées."""

    def __init__(self):
        self.legislatures = Legislatures()
        self.aujourdhui = timezone.localdate()

    @cached_property
    def droits(self) -> tuple[dict, dict, set]:
        """Lois censurées au fond, lois promulguées et lois déférées : lues une fois pour C1 et H."""
        censures, lois, deferees = c1.charger()
        return c1.lois_censurees(censures, lois), lois, deferees

    def periodes_loi(self, loi) -> list[tuple[str, str]]:
        """Périodes d'une loi (C1, H), à sa date de promulgation."""
        leg = self.legislatures.a_la_date(loi.date)
        if leg not in c1.LEGISLATURES:
            return []
        return [
            (ResultatIndicateur.PeriodeType.LEGISLATURE, str(leg)),
            (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee_parlementaire(loi.date)),
        ]

    def periodes_decision(self, jour: dt.date) -> list[tuple[str, str]]:
        """Périodes d'une décision (C5) ou d'un fait daté (facteurs confondants)."""
        leg = self.legislatures.a_la_date(jour)
        if leg not in c1.LEGISLATURES:
            return []
        return [
            (ResultatIndicateur.PeriodeType.LEGISLATURE, str(leg)),
            (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee_parlementaire(jour)),
            # drill-down législature → année, comme l'indicateur 3 (demande du porteur du 14/11/2026) : année
            # à cheval sur deux législatures n'y compte que sa part
            (ResultatIndicateur.PeriodeType.LEGISLATURE_ANNEE, f"{leg}/{annee_parlementaire(jour)}"),
        ]


def periodes(jour: dt.date, legislature: int) -> list[tuple[str, str]]:
    annee = annee_parlementaire(jour)
    return [
        (ResultatIndicateur.PeriodeType.LEGISLATURE, str(legislature)),
        (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee),
        (ResultatIndicateur.PeriodeType.SESSION, f"{annee}/{type_session(jour)}"),
        (ResultatIndicateur.PeriodeType.LEGISLATURE_ANNEE, f"{legislature}/{annee}"),
        (ResultatIndicateur.PeriodeType.LEGISLATURE_SESSION, f"{legislature}/{annee}/{type_session(jour)}"),
    ]


def compter(elements, cle_legislature, cle_date, ventilations) -> dict:
    """{(periode_type, periode): Counter(ventilation)}"""
    comptes: defaultdict = defaultdict(Counter)
    for e in elements:
        leg = cle_legislature(e)
        if leg not in LEGISLATURES_JALON:
            continue
        for periode in periodes(cle_date(e), leg):
            for v in ventilations(e):
                comptes[periode][v] += 1
    return comptes


def en_lignes(comptes, ratios=()) -> list[dict]:
    """Une ligne par compte, puis une par part (nom, numérateur, dénominateur) si le dénominateur existe."""
    lignes = []
    for (ptype, periode), c in comptes.items():
        base = {"periode_type": ptype, "periode": periode}
        lignes += [{**base, "ventilation": v, "numerateur": n} for v, n in c.items()]
        lignes += [
            {**base, "ventilation": nom, "numerateur": c[num], "denominateur": c[den]}
            for nom, num, den in ratios
            if c[den]
        ]
    return lignes


def lignes_i1(ctx: Contexte) -> list[dict]:
    """Engagements 49.3, et textes distincts sur lesquels ils portent."""
    engagements = list(Engagement493.objects.select_related("dossier_engagement"))
    comptes = compter(
        engagements,
        lambda e: ctx.legislatures.a_la_date(e.date),
        lambda e: e.date,
        lambda e: ["total", "budgetaire" if e.budgetaire else "autres"],
    )
    textes = defaultdict(set)
    for e in engagements:
        leg = ctx.legislatures.a_la_date(e.date)
        if leg in LEGISLATURES_JALON and e.dossier_texte_id:
            for cle in periodes(e.date, leg):
                textes[cle].add(e.dossier_texte_id)
    distincts = {cle: Counter(textes_distincts=len(ids)) for cle, ids in textes.items()}
    return en_lignes(comptes) + en_lignes(distincts)


def lignes_i2(ctx: Contexte) -> list[dict]:
    """Motions de censure, rattachées à la période de leur dépôt."""

    def ventilations(m):
        v = ["deposees", f"deposees_alinea_{m.alinea}"]
        if m.statut == MotionCensure.Statut.VOTEE:
            v += ["votees", f"votees_alinea_{m.alinea}"]
            if m.scrutin and m.scrutin.sort == "adopté":
                v.append("adoptees")
        return v

    motions = MotionCensure.objects.select_related("scrutin")
    return en_lignes(
        compter(
            motions,
            lambda m: ctx.legislatures.a_la_date(m.date_depot),
            lambda m: m.date_depot,
            ventilations,
        )
    )


def lignes_i3(ctx: Contexte) -> list[dict]:
    """Décisions DC sur les lois ; dénominateur : lois promulguées hors traités et constitutionnelles."""

    def ventilations(d):
        v = ["deferees", d.issue_principale, f"deferees_{d.nature_qualifiee}"]
        if d.issue_principale in (DecisionCC.Issue.NC_PARTIELLE, DecisionCC.Issue.NC_TOTALE):
            v.append("censures")
        if d.reserves:
            v.append("avec_reserves")
        return v

    def compter_lois(lois, ventilation):
        return compter(
            lois,
            lambda lo: ctx.legislatures.a_la_date(lo.date_promulgation),
            lambda lo: lo.date_promulgation,
            lambda lo: [ventilation],
        )

    decisions = DecisionCC.objects.filter(nature_qualifiee__in=["DC03", "DC04"], annexe="")
    comptes = compter(decisions, lambda d: d.legislature_id, lambda d: d.date, ventilations)
    lois = Loi.objects.exclude(nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE])
    traites = Loi.objects.filter(nature=Loi.Nature.TRAITE)
    for comptes_lois in (
        compter_lois(lois, "lois_promulguees"),
        compter_lois(traites, "lois_traites_promulguees"),
    ):
        for periode, c in comptes_lois.items():
            comptes[periode].update(c)
    return en_lignes(
        comptes,
        ratios=[
            ("part_censures_deferees", "censures", "deferees"),
            ("part_censures_promulguees", "censures", "lois_promulguees"),
        ],
    )


def lignes_c1(ctx: Contexte) -> list[dict]:
    """Lois censurées au fond, par famille de normes (jalon 2)."""
    return c1.resultats(*ctx.droits, ctx.periodes_loi, ctx.aujourdhui)


def lignes_h(ctx: Contexte) -> list[dict]:
    """Droits et libertés (familles 1, 2, 3, 5), mêmes lois et mêmes contrôles que C1."""
    return c1.resultats_h(*ctx.droits, ctx.periodes_loi, ctx.aujourdhui)


def lignes_c3a(ctx: Contexte) -> list[dict]:
    """Lois jamais examinées par le Conseil constitutionnel (jalon 2)."""
    return c3.resultats_c3a(*c3.charger_c3a(), ctx.aujourdhui)


def lignes_c3b(ctx: Contexte) -> list[dict]:
    """Lois censurées en QPC sans contrôle préalable (jalon 2)."""
    return c3.resultats_c3b(*c3.charger_c3b())


def lignes_c5(ctx: Contexte) -> list[dict]:
    """Articles censurés comme cavaliers ou pour l'entonnoir (jalon 2), à la période de la décision."""
    return c5.resultats(*c5.charger(), ctx.periodes_decision)


def lignes_fc(ctx: Contexte) -> list[dict]:
    """Facteurs confondants de H : taux de saisine, volume législatif, activité QPC (jalon 2)."""
    return facteurs.resultats(*facteurs.charger(), ctx.periodes_decision)


def lignes_ds(ctx: Contexte) -> list[dict]:
    """Dissolutions administratives par année du décret, et issue des recours (phase D, 29/11/2026)."""
    return dissolutions.resultats(*dissolutions.charger(), ctx.aujourdhui)


def lignes_or(ctx: Contexte) -> list[dict]:
    """Ordonnances de l'article 38, ratification dans les 3 ans, habilitations (phase D, 29/11/2026)."""
    return ordonnances.resultats(*ordonnances.charger(), ctx.aujourdhui)


def lignes_pa(ctx: Contexte) -> list[dict]:
    """Lois adoptées en procédure accélérée (étude des autres procédures, 04/12/2026)."""
    return procedure_acceleree.resultats(*procedure_acceleree.charger())


def lignes_re(ctx: Contexte) -> list[dict]:
    """Régimes d'exception : jours par an sous l'état d'urgence, et sous l'état d'urgence sanitaire
    (phase D, 30/11/2026)."""
    return regimes.resultats(regimes.charger(), ctx.aujourdhui)


def lignes_hi(ctx: Contexte) -> list[dict]:
    """49.3 et motions de censure depuis 1958 (phase E, 30/11/2026)."""
    return historique49.resultats(*historique49.charger(), ctx.aujourdhui)


def lignes_hc(ctx: Contexte) -> list[dict]:
    """Censures en DC depuis 1959 (phase E, fiche 7, 01/12/2026)."""
    return censures_dc.resultats(*censures_dc.charger(), ctx.aujourdhui)
