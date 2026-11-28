# ruff: noqa: E501  (jeux de données de test sur une ligne)
"""C3a et C3b : lois jamais examinées ; lois censurées en QPC sans contrôle préalable (définitions, § 3)."""

import datetime as dt

from donnees.transformation import Transformation
from indicateurs import c3

D = dt.date
AUJOURDHUI = D(2026, 11, 14)


def _c3a(aujourdhui=AUJOURDHUI):
    lois = {"dc": D(2012, 3, 1), "qpc": D(2012, 5, 1), "tard": D(2012, 7, 1), "vise": D(2012, 9, 1),
            "rien": D(2012, 10, 1), "ancienne": D(2005, 1, 1)}  # fmt: skip
    citations = {
        "dc": [(D(2013, 1, 1), "decision_numero")],
        "qpc": [(D(2014, 1, 1), "decision_date")],
        "tard": [(D(2019, 1, 1), "decision_numero")],  # plus de 5 ans après la promulgation
        "vise": [(D(2014, 1, 1), "visa")],
    }
    lignes = c3.resultats_c3a(lois, {"dc"}, citations, aujourdhui)
    return {(x["periode"], x["serie"], x["ventilation"]): x for x in lignes}


def test_c3a_examens_horizon_et_series():
    r = _c3a()
    assert r[("2012", "", "lois")]["numerateur"] == 5
    assert ("2005", "", "lois") not in r  # avant 2010 : hors champ
    assert r[("2012", "", "examinees_dc")]["numerateur"] == 1  # la loi déférée ne compte pas en QPC
    cite, vise = c3.SERIE_CITE, c3.SERIE_VISEES
    assert r[("2012", cite, "examinees_qpc_seulement")]["numerateur"] == 2  # qpc, tard
    assert (r[("2012", cite, "jamais")]["numerateur"], r[("2012", cite, "jamais")]["denominateur"]) == (2, 5)
    assert r[("2012", cite, "jamais_5ans")]["numerateur"] == 3  # tard : examinée trop tard
    assert r[("2012", vise, "jamais")]["numerateur"] == 1  # seule « rien » : la loi visée compte
    assert r[("ensemble", cite, "jamais")]["numerateur"] == 2


def test_c3a_incomplet_tant_que_les_lois_n_ont_pas_5_ans():
    assert _c3a(D(2016, 1, 1))[("2012", c3.SERIE_CITE, "jamais")]["incomplet"] is True
    assert _c3a()[("2012", c3.SERIE_CITE, "jamais")]["incomplet"] is False


def test_c3b_categories_epoques_et_ordonnances():
    dispositions = [
        # (décision, loi, mode, ordonnance, changement des circonstances)
        ("q1", "a", "decision_numero", False, False),  # jamais déférée, avant 1959
        ("q2", "b", "decision_date", False, False),  # déférée, disposition non examinée
        ("q3", "c", "decision_numero", False, True),  # déférée, puis changement des circonstances
        ("q4", "d", "historique_legifrance", False, False),  # rattachement probable seulement
        ("q5", None, "historique_legifrance", True, False),  # ordonnance
        ("q6", None, "non_rattache", False, False),  # sans loi
    ]
    epoques = {"a": "avant_1959", "b": "1974_2009", "c": "depuis_2010", "d": "depuis_2010"}
    lignes = c3.resultats_c3b(dispositions, epoques, {"b", "c"})
    r = {(x["serie"], x["periode"], x["ventilation"]): x for x in lignes}
    cite, prob = c3.SERIE_CITE, c3.SERIE_PROBABLES
    assert r[(cite, "ensemble", "lois_censurees")]["numerateur"] == 3
    jamais = r[(cite, "ensemble", "jamais_deferees")]
    assert (jamais["numerateur"], jamais["denominateur"]) == (1, 3)
    assert r[(cite, "ensemble", "deferees_non_examinee")]["numerateur"] == 1
    assert r[(cite, "ensemble", "deferees_changement_circonstances")]["numerateur"] == 1
    assert r[(cite, "avant_1959", "jamais_deferees")]["numerateur"] == 1
    assert r[(prob, "depuis_2010", "lois_censurees")]["numerateur"] == 2  # c, d
    assert r[(prob, "ensemble", "jamais_deferees")]["numerateur"] == 2  # a, d
    assert r[(cite, "ensemble", "qpc_ordonnance")]["numerateur"] == 1
    assert r[(cite, "ensemble", "qpc_sans_loi")]["numerateur"] == 2  # q4 (probable) et q6
    assert r[(prob, "ensemble", "qpc_sans_loi")]["numerateur"] == 1


def test_lois_de_traites_venues_de_dole():
    """32 lois de traités venues de DOLE seulement (avant la 15e) étaient classées ordinaires (14/11/2026)."""
    nature = Transformation.nature_loi_dole
    assert nature("LOI n° 2012-1171 du 22 octobre 2012 autorisant la ratification du traité X") == "traite"
    assert nature("LOI n° 2015-264 du 9 mars 2015 autorisant l'accord local de répartition") == "ordinaire"
    assert nature("LOI n° 2013-712 du 5 août 2013 de règlement du budget et d'approbation") == "ordinaire"


def test_listes_des_lois_identiques_aux_comptes():
    """Listes des lois de C3a et C3b (14/11/2026) : mêmes statuts et catégories que le calcul."""
    lois = {"dc": D(2012, 3, 1), "qpc": D(2012, 5, 1), "tard": D(2012, 7, 1), "vise": D(2012, 9, 1),
            "rien": D(2012, 10, 1), "ancienne": D(2005, 1, 1)}  # fmt: skip
    citations = {"dc": [(D(2013, 1, 1), "decision_numero")], "qpc": [(D(2014, 1, 1), "decision_date")],
                 "tard": [(D(2019, 1, 1), "decision_numero")], "vise": [(D(2014, 1, 1), "visa")]}  # fmt: skip
    detail = c3.detail_c3a(lois, {"dc"}, citations, {})
    assert {x["cle"] for x in detail} == set(lois) - {"ancienne"}
    r = {(x["serie"], x["ventilation"]): x["numerateur"] for x in c3.resultats_c3a(lois, {"dc"}, citations, AUJOURDHUI)
         if x["periode"] == "2012"}  # fmt: skip
    for serie in (c3.SERIE_CITE, c3.SERIE_VISEES):
        for suffixe, v in (("", "jamais"), ("5ans", "jamais_5ans")):
            assert sum(x["statut"][f"{serie}|{suffixe}"] == "jamais" for x in detail) == r[(serie, v)]
        assert (
            sum(x["statut"][f"{serie}|5ans"] == "qpc" for x in detail)
            == r[(serie, "examinees_qpc_seulement_5ans")]
        )
    dispositions = [
        ("q1", "a", "decision_numero", False, False), ("q2", "b", "decision_date", False, False),
        ("q3", "c", "decision_numero", False, True), ("q4", "d", "historique_legifrance", False, False),
        ("q5", None, "historique_legifrance", True, False),
    ]  # fmt: skip
    epoques = {"a": "avant_1959", "b": "1974_2009", "c": "depuis_2010", "d": "depuis_2010"}
    infos = [(f"{i} QPC", D(2015, 1, 1), "", f"article {i}") for i in range(5)]
    b = {x["cle"]: x for x in c3.detail_c3b(dispositions, epoques, {"b", "c"}, infos)}
    assert set(b) == {"a", "b", "c", "d"}
    assert b["d"]["categories"] == {c3.SERIE_PROBABLES: "jamais_deferees"}  # rattachement probable seulement
    assert b["c"]["categories"][c3.SERIE_CITE] == "deferees_changement_circonstances"
    assert b["b"]["categories"][c3.SERIE_CITE] == "deferees_non_examinee"
    assert b["a"]["censures"][0]["articles"] == ["article 0"]
