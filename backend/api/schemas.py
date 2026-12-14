"""Schémas de sortie communs à plusieurs domaines de l'API."""

import datetime as dt
from decimal import Decimal

from ninja import Schema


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
