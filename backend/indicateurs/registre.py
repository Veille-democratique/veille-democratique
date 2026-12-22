"""Registre des indicateurs calculés chaque nuit (audit du 14/12/2026, A2) : une fiche par indicateur.

Ajouter un indicateur : sa définition datée (`calcul.DEFINITIONS`), sa fonction de calcul (`lignes.py`), ses
volumes (`volumes.py`), puis sa fiche ici. Le calcul, l'API et la page « Comment ce chiffre est produit »
lisent ce registre ; un test vérifie que le site le connaît (`frontend/shared/utils/indicateurs.ts` et la page
`methode/[code].vue`). L'article 44 (G8) et la CEDH (R1) n'y sont pas : l'API les calcule à la demande.
"""

from collections.abc import Callable
from dataclasses import dataclass

from collecte.models import Source
from donnees import c5 as lecture_c5
from donnees import censures as lecture_censures
from donnees import correspondance
from donnees import dissolutions as lecture_dissolutions
from donnees import historique49 as lecture_historique49
from donnees import ordonnances as lecture_ordonnances
from donnees import regimes as lecture_regimes
from donnees.transformation import Transformation as T

from . import (
    c1,
    c3,
    c5,
    censures_dc,
    dissolutions,
    facteurs,
    historique49,
    lignes,
    ordonnances,
    procedure_acceleree,
    regimes,
    volumes,
)


@dataclass(frozen=True)
class Indicateur:
    code: str
    """Code de travail, tel qu'il est enregistré (« C3a ») ; le code public est côté site."""
    sources: tuple[Source, ...]
    """Sources primaires (cadrage 3.1)."""
    entites: tuple[str, ...]
    """Faits dont les corrections comptent pour l'indicateur (`Correction.entite`)."""
    lecture: tuple[Callable, ...]
    """Fonctions montrées sur la page « Comment ce chiffre est produit », avant `lignes`, dans l'ordre."""
    lignes: Callable[[lignes.Contexte], list[dict]]
    volumes: Callable[[], list[dict]]
    periode: str
    """Type de période donné en exemple à l'entrée de l'API : il garde les réponses légères."""
    publie: bool = True
    """Faux : l'indicateur est calculé, mais l'API ne le publie pas."""


# repérage des censures (motifs) : commun à C1, H, C3b et C5
_REPERAGE = (T.censures, lecture_censures.censures)
# rattachement des censures QPC aux lois et classement par famille de normes
_RATTACHEMENT = (T.dispositions_qpc, T._lois_du_dispositif, T.historique)
_FAMILLES = (T.classements_c1, correspondance.classer, correspondance.familles_comptees)
# `.func` : la fonction derrière la propriété mise en mémoire
_DROITS_COMMUNS = (c1.charger, c1.lois_censurees, lignes.Contexte.__dict__["droits"].func)
_COMPTES = (lignes.periodes, lignes.compter, lignes.en_lignes)
_SOURCES_DROITS = (
    Source.CONSTIT,
    Source.CC_DECISIONS,
    Source.CC_TABLES,
    Source.LEGIFRANCE,
    Source.DOLE,
    Source.AN_DOSSIERS,
    Source.SENAT_PROMULGUEES,
)

# Dans l'ordre du catalogue de l'API
REGISTRE = (
    Indicateur(
        code="I1",
        sources=(Source.AN_DOSSIERS,),
        entites=("Engagement493",),
        lecture=(T.engagements_et_motions, *_COMPTES),
        lignes=lignes.lignes_i1,
        volumes=volumes.volumes_i1,
        periode="legislature",
    ),
    Indicateur(
        code="I2",
        sources=(Source.AN_DOSSIERS, Source.AN_SCRUTINS),
        entites=("MotionCensure",),
        lecture=(T.engagements_et_motions, T._rattacher_scrutins, *_COMPTES),
        lignes=lignes.lignes_i2,
        volumes=volumes.volumes_i2,
        periode="legislature",
    ),
    Indicateur(
        code="I3",
        sources=(Source.CONSTIT, Source.DOLE, Source.AN_DOSSIERS),
        entites=("DecisionCC", "Loi"),
        lecture=(T.classer_solution, T.decisions, T._loi_deferee, *_COMPTES),
        lignes=lignes.lignes_i3,
        volumes=volumes.volumes_i3,
        periode="legislature",
    ),
    Indicateur(
        code="H",
        sources=_SOURCES_DROITS,
        entites=("DecisionCC", "Loi"),
        lecture=(
            *_REPERAGE,
            *_RATTACHEMENT,
            *_FAMILLES,
            *_DROITS_COMMUNS,
            lignes.Contexte.periodes_loi,
            c1.resultats_h,
            c1.wilson,
        ),
        lignes=lignes.lignes_h,
        volumes=volumes.volumes_h,
        periode="legislature",
    ),
    Indicateur(
        code="C1",
        sources=_SOURCES_DROITS,
        entites=("DecisionCC", "Loi"),
        lecture=(
            *_REPERAGE,
            *_RATTACHEMENT,
            *_FAMILLES,
            *_DROITS_COMMUNS,
            lignes.Contexte.periodes_loi,
            c1.resultats,
            c1.wilson,
        ),
        lignes=lignes.lignes_c1,
        volumes=volumes.volumes_c1,
        periode="legislature",
    ),
    Indicateur(
        code="C3a",
        sources=(
            Source.CONSTIT,
            Source.CC_DECISIONS,
            Source.LEGIFRANCE,
            Source.DOLE,
            Source.AN_DOSSIERS,
            Source.SENAT_PROMULGUEES,
        ),
        entites=("DecisionCC", "Loi"),
        lecture=(
            T.lois_citees_qpc,
            T.saisines_dc,
            c3.charger_c3a,
            c3.statut_c3a,
            c3.examinee_en_qpc,
            c3.resultats_c3a,
        ),
        lignes=lignes.lignes_c3a,
        volumes=volumes.volumes_c3a,
        periode="annee_promulgation",
    ),
    Indicateur(
        code="C3b",
        sources=_SOURCES_DROITS,
        entites=("DecisionCC", "Loi"),
        lecture=(
            *_REPERAGE,
            *_RATTACHEMENT,
            c3.charger_c3b,
            c3.lois_c3b,
            c3.categorie_c3b,
            c3.resultats_c3b,
        ),
        lignes=lignes.lignes_c3b,
        volumes=volumes.volumes_c3b,
        periode="legislature",
    ),
    Indicateur(
        code="C5",
        sources=(Source.CONSTIT, Source.CC_DECISIONS),
        entites=("DecisionCC",),
        lecture=(
            *_REPERAGE,
            lecture_c5.articles,
            lecture_c5.articles_cites,
            lecture_c5.comparaison,
            lecture_c5.censures_dispositif,
            c5.charger,
            lignes.Contexte.periodes_decision,
            c5.resultats,
        ),
        lignes=lignes.lignes_c5,
        volumes=volumes.volumes_c5,
        periode="legislature",
    ),
    Indicateur(
        code="FC",
        sources=(
            Source.CONSTIT,
            Source.CC_DECISIONS,
            Source.DOLE,
            Source.AN_DOSSIERS,
            Source.SENAT_PROMULGUEES,
        ),
        entites=("DecisionCC", "Loi"),
        lecture=(
            T.saisines_dc,
            facteurs.charger,
            lignes.Contexte.periodes_decision,
            facteurs.resultats,
        ),
        lignes=lignes.lignes_fc,
        volumes=volumes.volumes_fc,
        periode="legislature",
    ),
    Indicateur(
        code="DS",
        sources=(Source.JORF, Source.CE_DECISIONS),
        entites=("DecretDissolution", "GroupementDissous", "RecoursDissolution"),
        lecture=(
            T.dissolutions,
            lecture_dissolutions.lire_decret,
            lecture_dissolutions.fondement,
            lecture_dissolutions.groupements,
            lecture_dissolutions.lire_decision,
            lecture_dissolutions.rattacher,
            dissolutions.charger,
            dissolutions.resultats,
        ),
        lignes=lignes.lignes_ds,
        volumes=volumes.volumes_ds,
        periode="annee",
    ),
    Indicateur(
        code="OR",
        sources=(Source.JORF_ORDONNANCES,),
        entites=("Ordonnance", "ArticleLoiOrdonnances"),
        lecture=(
            T.ordonnances,
            lecture_ordonnances.lire_ordonnance,
            lecture_ordonnances.fondement,
            lecture_ordonnances.lire_article,
            lecture_ordonnances.ratifiees,
            lecture_ordonnances.ordonnances_citees,
            ordonnances.charger,
            ordonnances.echeance,
            ordonnances.resultats,
        ),
        lignes=lignes.lignes_or,
        volumes=volumes.volumes_or,
        periode="annee",
    ),
    Indicateur(
        code="PA",
        sources=(Source.AN_DOSSIERS, Source.DOLE, Source.SENAT_PROMULGUEES),
        entites=("DossierLegislatif", "Loi"),
        lecture=(
            T.dossiers,
            T.lois,
            procedure_acceleree.charger,
            procedure_acceleree.legislature_a_la_date,
            procedure_acceleree.classer,
            procedure_acceleree.resultats,
        ),
        lignes=lignes.lignes_pa,
        volumes=volumes.volumes_pa,
        periode="legislature",
    ),
    Indicateur(
        code="RE",
        sources=(Source.JORF_REGIMES,),
        entites=("ActeRegimeException",),
        lecture=(
            T.regimes,
            lecture_regimes.lire_article,
            lecture_regimes.lire_phrase,
            regimes.charger,
            regimes.periodes,
            regimes.episodes,
            regimes.jours_par_an,
            regimes.resultats,
        ),
        lignes=lignes.lignes_re,
        volumes=volumes.volumes_re,
        periode="annee",
    ),
    Indicateur(
        code="HI",
        sources=(Source.AN_HISTORIQUE_49, Source.AN_DOSSIERS, Source.AN_SCRUTINS),
        entites=("EngagementHistorique", "MotionHistorique", "Engagement493", "MotionCensure"),
        lecture=(
            T.historique_49,
            lecture_historique49.engagements,
            lecture_historique49.motions_spontanees,
            lecture_historique49.correction,
            historique49.charger,
            historique49.resultats,
        ),
        lignes=lignes.lignes_hi,
        volumes=volumes.volumes_hi,
        periode="legislature",
    ),
    Indicateur(
        code="HC",
        sources=(Source.CONSTIT, Source.SENAT_PROMULGUEES),
        entites=("DecisionHistoriqueCC", "DecisionCC"),
        lecture=(T._decision_historique, censures_dc.charger, censures_dc.resultats),
        lignes=lignes.lignes_hc,
        volumes=volumes.volumes_hc,
        periode="legislature",
    ),
)

_PAR_CODE = {i.code.upper(): i for i in REGISTRE}


def trouver(code: str) -> Indicateur | None:
    """Fiche d'un indicateur, sans tenir compte de la casse (« c3a », « C3A » → C3a)."""
    return _PAR_CODE.get(code.upper())
