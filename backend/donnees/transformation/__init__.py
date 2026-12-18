"""Transformation du brut courant en faits (feuille de route, étape 5).

Principe : les faits sont une fonction du brut courant. Chaque exécution reconstruit l'ensemble
des faits dans une transaction (suppression puis recréation), ce qui garantit qu'aucun fait ne
survit à une correction de la source. Les corrections automatiques sont réenregistrées à chaque
exécution ; les corrections saisies à la main (préfixe de justification « Manuelle ») sont conservées.

Les règles appliquées sont celles validées lors des inspections (docs/sources/*.md).

Organisation (découpage du 14/12/2026, audit A1) : une classe d'étapes par domaine dans ce paquet
(`referentiel`, `lois`, `assemblee`, `decisions_cc`, `censures_cc`, `executif`), réunies dans
`Transformation` ; l'ordre d'exécution et les faits créés par chaque étape sont dans `ETAPES` ; constantes et
lecture du brut dans `outils`.
"""

import datetime as dt
from collections import defaultdict

from django.db import transaction

from donnees.models import (
    ActeRegimeException,
    ActeStructurant,
    AppartenanceGroupe,
    AppartenanceGroupeSenat,
    ArretCedh,
    ArticleLoiOrdonnances,
    Censure,
    ClassementCensure,
    ClassementTable,
    Correction,
    CorrespondanceRubrique,
    DecisionCC,
    DecisionHistoriqueCC,
    DecisionReferendumCC,
    DecretDissolution,
    DecretRevision,
    Depute,
    DispositionCensuree,
    DossierLegislatif,
    Engagement493,
    EngagementHistorique,
    EtapeRevision,
    ExecutionCedh,
    Gouvernement,
    GroupementDissous,
    GroupePolitique,
    GroupeSenat,
    LibelleGroupeSenat,
    Loi,
    LoiCiteeQPC,
    LoiTheme,
    ModificationActe,
    MotionCensure,
    MotionHistorique,
    NominationConseil,
    Ordonnance,
    PresenceDecision,
    RecoursDissolution,
    RubriqueTable,
    SaisineDC,
    Scrutin,
    ScrutinGroupe,
    Senateur,
    Session,
    StatCedhAnnuelle,
    TexteRevision,
    Theme,
    TitreJournalOfficiel,
    VoteCommissionNomination,
)
from donnees.transformation.assemblee import EtapesAssemblee
from donnees.transformation.cedh import EtapesCedh
from donnees.transformation.censures_cc import EtapesCensuresCC
from donnees.transformation.decisions_cc import EtapesDecisionsCC
from donnees.transformation.executif import EtapesExecutif
from donnees.transformation.lois import EtapesLois
from donnees.transformation.outils import (
    Rapport,
)
from donnees.transformation.referentiel import EtapesReferentiel

# Faits supprimés puis recréés à chaque transformation, dans cet ordre (dépendances d'abord)
FAITS_RECONSTRUITS = (
    # historique du 49.3 et des motions depuis 1958 (phase E, fiche 5, 30/11/2026)
    MotionHistorique,
    EngagementHistorique,
    # décisions DC avant la 12e législature (phase E, fiche 7, 01/12/2026)
    DecisionHistoriqueCC,
    Gouvernement,  # contexte des 49.3 et des motions (phase C, 29/11/2026)
    VoteCommissionNomination,  # votes des commissions sur ces nominations (05/12/2026)
    NominationConseil,  # nominations au Conseil constitutionnel (étude du 05/12/2026)
    # Cour européenne des droits de l'homme (jalon CEDH, étape f, 17/12/2026)
    ExecutionCedh,
    ArretCedh,
    StatCedhAnnuelle,
    # ordonnances de l'article 38 (phase D, fiche 2, 29/11/2026)
    Ordonnance,
    # régimes d'exception (phase D, fiche 3, 30/11/2026)
    ActeRegimeException,
    # registre des actes structurants (étude du 05/12/2026)
    ModificationActe,
    ActeStructurant,
    TitreJournalOfficiel,  # titres du Journal officiel (06/12/2026)
    # révisions de la Constitution et référendums (étude du 11/12/2026)
    EtapeRevision,
    TexteRevision,
    DecretRevision,
    DecisionReferendumCC,
    ArretCedh,
    ArticleLoiOrdonnances,
    # dissolutions administratives (phase D, 29/11/2026)
    RecoursDissolution,
    GroupementDissous,
    DecretDissolution,
    # jalon 2 : faits dérivés des décisions et des lois, reconstruits avec elles
    LoiCiteeQPC,
    SaisineDC,
    ClassementCensure,
    CorrespondanceRubrique,
    DispositionCensuree,
    Censure,
    ClassementTable,
    PresenceDecision,
    RubriqueTable,
    LoiTheme,
    Theme,
    MotionCensure,
    Engagement493,
    DecisionCC,
    ScrutinGroupe,
    Scrutin,
    Loi,
    DossierLegislatif,
    AppartenanceGroupe,
    Depute,
    GroupePolitique,
    # composition du Sénat (23/11/2026)
    AppartenanceGroupeSenat,
    LibelleGroupeSenat,
    Senateur,
    GroupeSenat,
)


# Étapes de la transformation, dans l'ordre d'exécution, avec les faits que chacune crée (registre déclaratif,
# audit A1 du 13/12/2026). Un test vérifie que ces faits sont exactement ceux de FAITS_RECONSTRUITS et que
# chaque étape ne crée que les faits qu'elle déclare.
ETAPES = (
    ("legislatures", ()),
    ("gouvernements", (Gouvernement,)),
    ("groupes", (AppartenanceGroupe, Depute, GroupePolitique)),
    ("composition_senat", (AppartenanceGroupeSenat, GroupeSenat, LibelleGroupeSenat, Senateur)),
    ("dossiers", (DossierLegislatif, EtapeRevision, TexteRevision)),
    ("lois", (Loi,)),
    ("themes", (LoiTheme, Theme)),
    ("scrutins", (Scrutin, ScrutinGroupe)),
    ("engagements_et_motions", (Engagement493, MotionCensure)),
    (
        "decisions",
        (
            Censure,
            DecisionCC,
            DecisionHistoriqueCC,
            DecisionReferendumCC,
            DispositionCensuree,
            LoiCiteeQPC,
            PresenceDecision,
            SaisineDC,
        ),
    ),
    ("tables_cc", (ClassementTable, RubriqueTable)),
    ("classements_c1", (ClassementCensure, CorrespondanceRubrique)),
    ("dissolutions", (DecretDissolution, GroupementDissous, RecoursDissolution)),
    ("ordonnances", (ArticleLoiOrdonnances, Ordonnance)),
    ("regimes", (ActeRegimeException,)),
    ("actes_structurants", (ActeStructurant, ModificationActe)),
    ("titres_journal_officiel", (TitreJournalOfficiel,)),
    ("decrets_revision", (DecretRevision,)),
    ("historique_49", (EngagementHistorique, MotionHistorique)),
    ("nominations_conseil", (NominationConseil, VoteCommissionNomination)),
    ("arrets_cedh", (ArretCedh, ExecutionCedh, StatCedhAnnuelle)),
)


class Transformation(
    EtapesReferentiel,
    EtapesLois,
    EtapesAssemblee,
    EtapesDecisionsCC,
    EtapesCensuresCC,
    EtapesExecutif,
    EtapesCedh,
):
    def __init__(self):
        self.rapport = Rapport()
        self.sessions: dict[tuple[str, str], Session] = {}
        self.regles_censures: dict[tuple[int, int], tuple] = {}  # (décision, rang) -> norme des règles
        # décision -> (rang, raisonnement) des censures au fond
        self.segments_fond: dict[int, list[tuple[int, str]]] = defaultdict(list)
        self.api_legifrance = None  # réponses gardées de l'API Légifrance, lues hors ligne à la demande
        self.codes_legifrance: dict = {}
        self.senat: dict[str, tuple] = {}  # numéro -> (brut, date de promulgation)
        self.seances: dict = {}  # ECLI → séance lue dans « où siégeaient » (composition du Conseil)
        self.loi_def_dc: list[tuple] = []  # (brut, décision XML, numéro, date, LOI_DEF) : DC depuis 1959
        self.senat_par_date: dict[str, list[str]] = defaultdict(list)

    # ---------- corrections ----------

    def _correction(self, entite, identifiant, champ, valeur_source, valeur_retenue, justification, preuve):
        Correction.objects.create(
            entite=entite,
            identifiant=identifiant,
            champ=champ,
            valeur_source=valeur_source,
            valeur_retenue=valeur_retenue,
            justification=f"Automatique — {justification}",
            preuve=preuve,
        )
        self.rapport.comptes["corrections_automatiques"] += 1

    # ---------- exécution ----------

    def detacher_groupes(self) -> list:
        """Clés vers les groupes hors des faits reconstruits (occurrences du jalon 3, importées à part) :
        uid du groupe relevés, puis clé remise à vide pour que les groupes puissent être recréés."""
        liens = []
        for rel in GroupePolitique._meta.related_objects:
            if rel.related_model in FAITS_RECONSTRUITS:
                continue
            champ = rel.field.name
            uids = dict(
                rel.related_model.objects.filter(**{f"{champ}__isnull": False}).values_list(
                    "pk", f"{champ}__uid"
                )
            )
            rel.related_model.objects.filter(pk__in=uids).update(**{champ: None})
            liens.append((rel.related_model, champ, uids))
        return liens

    def rattacher_groupes(self, liens: list):
        """Relie de nouveau par uid (identifiant de l'organe à l'AN, stable d'une collecte à l'autre)."""
        for modele, champ, uids in liens:
            objets = list(modele.objects.filter(pk__in=uids))
            perdus = 0
            for o in objets:
                setattr(o, champ, self.grp.get(uids[o.pk]))
                perdus += getattr(o, champ) is None
            modele.objects.bulk_update(objets, [champ], batch_size=2000)
            cle = f"{modele._meta.label_lower}.{champ}"
            self.rapport.comptes[f"groupes_rattaches_{cle}"] = len(objets) - perdus
            if perdus:
                self.rapport.alerte(f"{perdus} {cle} dont le groupe a disparu de la collecte : lien retiré")

    def executer(self) -> Rapport:
        liens = self.detacher_groupes()
        for modele in FAITS_RECONSTRUITS:
            modele.objects.all().delete()
        Correction.objects.filter(justification__startswith="Automatique").delete()
        for nom, _faits in ETAPES:
            getattr(self, nom)()
            if nom == "groupes":
                self.rattacher_groupes(liens)  # dès que les groupes existent de nouveau
        return self.rapport


def transformer() -> Rapport:
    # Une seule transaction pour toute la reconstruction : si une étape échoue, la base garde les
    # faits de la veille (pas de tables vides ni à moitié reconstruites, liens de groupe conservés).
    # Ne pas poser @transaction.atomic sur une méthode de Transformation à la place : un décorateur
    # déplacé par l'insertion d'une méthode (c5fe1c7, 05/12/2026) avait rendu executer non atomique.
    with transaction.atomic():
        return Transformation().executer()


def composition(jour: dt.date) -> dict[str, int]:
    """Effectif de chaque groupe à une date (députés distincts), d'après AMO30."""
    effectifs = defaultdict(set)
    for groupe, acteur in (
        AppartenanceGroupe.objects.filter(date_debut__lte=jour)
        .exclude(date_fin__lt=jour)
        .values_list("groupe__uid", "acteur")
    ):
        effectifs[groupe].add(acteur)
    return {g: len(a) for g, a in effectifs.items()}
