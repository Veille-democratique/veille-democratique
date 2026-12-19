# ruff: noqa: E501
"""Cour européenne des droits de l'homme : arrêts contre la France (R1, jalon CEDH, étape g)."""

import datetime as dt

from ninja import Router, Schema

router = Router()


class AnneeCedhSortie(Schema):
    annee: int
    source: str
    url_tableau: str
    en_cours: bool
    total: int
    violation: int
    non_violation: int
    reglement_radiation: int
    autres_arrets: int
    fiches: int
    fiches_violation: int
    non_definitifs: int
    renvoyes: int
    listes: int | None


class ArticleCedhSortie(Schema):
    colonne: str
    libelle: str
    par_annee: dict[str, int]


class ArticleArretSortie(Schema):
    code: str
    libelle: str


class ExecutionSortie(Schema):
    url: str
    close: bool
    surveillance: str
    type_affaire: str
    groupe: str
    date_definitive: dt.date | None
    date_resolution_finale: dt.date | None


class ArretCedhSortie(Schema):
    itemid: str
    url: str
    titre: str
    date: dt.date
    date_introduction: dt.date | None
    numeros_requete: list[str]
    formation: str
    categorie: str
    statut: str
    grande_chambre: str
    violation_conditionnelle: bool
    articles_violes: list[ArticleArretSortie]
    articles_non_violes: list[ArticleArretSortie]
    execution: ExecutionSortie | None


class CedhSortie(Schema):
    annees: list[AnneeCedhSortie]
    articles: list[ArticleCedhSortie]
    arrets: list[ArretCedhSortie]


@router.get("/cedh", response=CedhSortie, tags=["détail"])
def arrets_cedh(request):
    """R1 : arrêts de la Cour européenne des droits de l'homme contre la France depuis 2010. `annees` : série par
    année, lue dans le tableau annuel de la Cour quand il existe (`source` = « cour »), sinon dans nos fiches
    HUDOC (« fiches ») ; `fiches` et `listes` disent où en est la lecture des fiches (arrêts lus, arrêts listés
    par HUDOC pour l'année). `articles` : arrêts de violation par article, tableaux de la Cour. `arrets` : chaque
    arrêt lu, du plus récent au plus ancien, avec son lien HUDOC et l'état de son exécution (HUDOC-EXEC)."""
    from indicateurs import cedh

    return cedh.donnees()
