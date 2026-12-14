"""Droits et libertés : lois censurées au fond (C1), lois jamais examinées (C3a), lois censurées en QPC
(C3b), correspondance avec le plan du Conseil."""

import datetime as dt

from ninja import Router, Schema

from api.commun import (
    _detail_lois,
    _lois_censurees,
)

router = Router()


class SourceLegifrance(Schema):
    url: str
    consulte_le: str


class CensureLoiSortie(Schema):
    legifrance: list[SourceLegifrance] = []
    decision: str
    nature: str
    date: dt.date
    url: str
    paragraphes: str
    articles: list[str]
    familles: list[int]
    rattachement: str
    a_5_ans: bool


class LoiCensureeSortie(Schema):
    numero: str | None
    titre: str
    nature: str = ""
    date: dt.date
    promulguee: bool
    url: str
    legislature: int
    comptes: list[str]
    censures: list[CensureLoiSortie]


@router.get("/droits-et-libertes/lois", response=list[LoiCensureeSortie], tags=["détail"])
def lois_censurees_au_fond(request, legislature: int | None = None):
    """Lois comptées par C1 et H : au moins une disposition censurée au fond depuis 2010, avec chaque censure
    (décision, paragraphes, articles, familles, mode de rattachement, QPC dans les 5 ans).

    `comptes` : cases des résultats où la loi est comptée (« série|contrôle|famille », famille « h » pour H),
    lues dans les ensembles mêmes du calcul. Filtre : `legislature` (13 à 17).
    """
    lois = _lois_censurees()
    return [x for x in lois if legislature is None or x["legislature"] == legislature]


class QpcCiteeSortie(Schema):
    decision: str
    date: dt.date
    url: str
    mode: str


class LoiC3aSortie(Schema):
    numero: str | None
    titre: str
    nature: str
    url: str
    date: dt.date
    statut: dict[str, str]
    qpc: list[QpcCiteeSortie]


class CensureC3bSortie(Schema):
    legifrance: list[SourceLegifrance] = []
    decision: str
    date: dt.date
    url: str
    mode: str
    changement: bool
    articles: list[str]


class LoiC3bSortie(Schema):
    numero: str | None
    titre: str
    nature: str
    url: str
    date: dt.date
    epoque: str
    categories: dict[str, str]
    censures: list[CensureC3bSortie]


@router.get("/droits-et-libertes/lois-jamais-examinees", response=list[LoiC3aSortie], tags=["détail"])
def lois_c3a(request, annee: int | None = None):
    """Lois de C3a (lois ordinaires depuis 2010), leur statut dans chaque série, les QPC qui les désignent.

    `statut` : {« série|horizon »: « dc », « qpc » ou « jamais »}, horizon « 5ans » ou vide (à la date du
    calcul), mêmes règles que le calcul. Filtre : `annee` de promulgation.
    """
    from indicateurs.c3 import charger_detail_c3a

    lois = _detail_lois("C3a", charger_detail_c3a)
    return [x for x in lois if annee is None or x["date"].year == annee]


@router.get("/droits-et-libertes/lois-censurees-qpc", response=list[LoiC3bSortie], tags=["détail"])
def lois_c3b(request, epoque: str | None = None):
    """Lois de C3b (censurées au fond en QPC) : époque, catégorie dans chaque série (`categories` {série:
    « jamais_deferees », « deferees_non_examinee » ou « deferees_changement_circonstances »}), censures QPC.
    Filtre : `epoque` (avant_1959, 1959_1974, 1974_2009, depuis_2010)."""
    from indicateurs.c3 import charger_detail_c3b

    lois = _detail_lois("C3b", charger_detail_c3b)
    return sorted(
        (x for x in lois if epoque is None or x["epoque"] == epoque), key=lambda x: (x["date"], x["cle"])
    )


class CorrespondanceSortie(Schema):
    titre: str
    chemin: str
    famille: str
    note: str


@router.get("/droits-et-libertes/correspondance", response=list[CorrespondanceSortie], tags=["référentiel"])
def correspondance(request):
    """Table de correspondance entre les rubriques des tables analytiques du Conseil constitutionnel et les
    familles de normes de C1 (fichier versionné `donnees/referentiels/correspondance_tables_cc.csv`, qui fait
    foi) ; `titre` : titre de premier niveau des tables, lu dans les commentaires du fichier."""
    from donnees.correspondance import FICHIER

    lignes, titre = [], ""
    with open(FICHIER, encoding="utf-8") as fh:
        for brute in fh:
            if brute.startswith("# ---"):
                titre = brute[5:].split(";")[0].strip()
            elif not brute.startswith("#") and not brute.startswith("chemin;") and brute.strip():
                chemin, famille, note = (brute.rstrip("\n").split(";") + ["", ""])[:3]
                lignes.append({"titre": titre, "chemin": chemin, "famille": famille, "note": note})
    return lignes
