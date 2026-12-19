# ruff: noqa: E501
"""Route /api/cedh (R1, jalon CEDH, étape g) : série par année (tableau de la Cour, sinon nos fiches), articles
nommés (D11), arrêts avec lien HUDOC, statut et exécution."""

import datetime as dt

import pytest

from collecte.models import Source
from donnees.transformation import Transformation
from indicateurs import cedh
from tests.test_cedh_transformation import JMB_FRE, KAUFMAN, REGARDS, _brut

ENTREE = {"requetes": ["1511/20"], "date": "2026-12-17", "itemid": "001-254048", "titre": "", "langue": "FRE"}


@pytest.fixture
def base(db):
    _brut(Source.CEDH_ARRETS, "001-253823", {"colonnes": {**KAUFMAN, "appno": "9671/15"}})
    _brut(Source.CEDH_ARRETS, "001-254048", {"colonnes": REGARDS})
    _brut(Source.CEDH_EXECUTION, "requete:9671/15", {"arret": "001-253823", "resultats": [JMB_FRE]})
    _brut(
        Source.CEDH_ARRETS,
        "liste-2026",
        {"annee": 2026, "url": "u", "entrees": [ENTREE, {**ENTREE, "itemid": "001-1", "requetes": ["1/26"]}]},
    )
    Transformation().arrets_cedh(aujourdhui=dt.date(2026, 12, 18))


def test_annees_tableau_puis_fiches(base):
    d = cedh.donnees(dt.date(2026, 12, 18))
    a = {x["annee"]: x for x in d["annees"]}
    assert min(a) == 2010 and max(a) == 2026
    assert a[2025]["source"] == "cour" and (a[2025]["total"], a[2025]["violation"]) == (20, 10)
    assert a[2025]["url_tableau"].endswith("stats-violation-2025-eng") and a[2025]["listes"] is None
    # 2026 : pas encore de tableau, série lue dans les fiches ; 2 arrêts listés par HUDOC, 2 fiches lues
    assert a[2026]["source"] == "fiches" and a[2026]["en_cours"]
    assert (a[2026]["total"], a[2026]["violation"], a[2026]["non_violation"]) == (2, 1, 1)
    assert a[2026]["fiches"] == 2 and a[2026]["listes"] == 2 and a[2026]["non_definitifs"] == 1


def test_articles_toujours_nommes(base):
    d = cedh.donnees(dt.date(2026, 12, 18))
    lib = {x["colonne"]: x["libelle"] for x in d["articles"]}
    assert lib["8"] == "article 8 (vie privée et familiale)"
    assert lib["6_duree"] == "article 6 (procès équitable) : durée de la procédure"
    assert lib["P1-1"] == "article 1 du protocole n° 1 (propriété)"
    assert [x["colonne"] for x in d["articles"]][:3] == ["2_vie", "2_enquete", "3_torture"]
    assert next(x for x in d["articles"] if x["colonne"] == "8")["par_annee"]["2025"] == 5


def test_route_arrets(client, base):
    r = client.get("/api/cedh").json()
    kaufman, regards = r["arrets"][1], r["arrets"][0]  # du plus récent au plus ancien
    assert regards["titre"] == "AFFAIRE REGARDS CITOYENS c. FRANCE" and regards["statut"] == "non définitif"
    assert regards["categorie"] == "non_violation" and regards["articles_non_violes"][0]["code"] == "10"
    assert kaufman["url"] == "https://hudoc.echr.coe.int/fre?i=001-253823"
    assert kaufman["articles_violes"] == [{"code": "6", "libelle": "article 6 (procès équitable)"}]
    e = kaufman["execution"]
    assert e["surveillance"] == "soutenue" and not e["close"] and e["date_definitive"] == "2020-05-30"
