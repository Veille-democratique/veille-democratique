"""C1 : lois censurées au fond par famille de normes (définitions du jalon 2 v0.6, § 2)."""

import datetime as dt

import pytest

from indicateurs import c1

D = dt.date


def _lois():
    return {
        "a": c1.LoiC1("a", D(2013, 3, 1)),
        "b": c1.LoiC1("b", D(2013, 6, 1)),
        "c": c1.LoiC1("c", D(2014, 1, 1)),
        "ancienne": c1.LoiC1("ancienne", D(1990, 1, 1)),
        "dc:2012-647": c1.LoiC1("dc:2012-647", D(2013, 2, 1), promulguee=False),
    }


def _censures():
    return [
        c1.CensureC1("DC", D(2013, 2, 20), {1, 2}, [("a", "deferee")]),
        c1.CensureC1("DC", D(2013, 2, 1), {3}, [("dc:2012-647", "deferee")]),
        # QPC à moins de 5 ans, loi citée
        c1.CensureC1("QPC", D(2016, 1, 1), {2}, [("b", "decision_numero")]),
        # QPC à plus de 5 ans, rattachement probable seulement
        c1.CensureC1("QPC", D(2020, 1, 1), {4}, [("c", "historique_legifrance")]),
        # loi antérieure à 2010 : hors champ
        c1.CensureC1("QPC", D(2015, 1, 1), {1}, [("ancienne", "decision_numero")]),
    ]


def test_series_controles_et_horizon():
    r = c1.lois_censurees(_censures(), _lois())
    assert r[("", "dc")]["toutes"] == {"a", "dc:2012-647"}
    assert r[("", "dc")]["1"] == r[("", "dc")]["2"] == {"a"}  # une loi compte dans chaque famille
    cite, prob = c1.SERIE_CITE, c1.SERIE_PROBABLES
    assert r[(cite, "qpc")]["toutes"] == {"b"}  # rattachement probable et loi ancienne exclus
    assert r[(prob, "qpc")]["toutes"] == {"b", "c"}
    assert r[(prob, "qpc_5ans")]["toutes"] == {"b"}  # c : censure plus de 5 ans après la promulgation
    assert r[(cite, "ensemble_5ans")]["toutes"] == {"a", "b", "dc:2012-647"}
    assert "ancienne" not in set().union(*(f["toutes"] for f in r.values()))


def test_horizon_de_cinq_ans_au_jour_pres():
    lois = {"x": c1.LoiC1("x", D(2012, 2, 29))}
    dans = c1.CensureC1("QPC", D(2017, 2, 28), {1}, [("x", "decision_date")])
    hors = c1.CensureC1("QPC", D(2017, 3, 1), {2}, [("x", "decision_date")])
    r = c1.lois_censurees([dans, hors], lois)
    assert r[(c1.SERIE_CITE, "qpc_5ans")]["1"] == {"x"}
    assert "2" not in r[(c1.SERIE_CITE, "qpc_5ans")]
    assert r[(c1.SERIE_CITE, "qpc")]["2"] == {"x"}


def test_wilson():
    bas, haut = c1.wilson(0, 10)
    assert bas == 0 and haut == pytest.approx(0.2775, abs=1e-4)
    bas, haut = c1.wilson(14, 29)
    assert (bas, haut) == (pytest.approx(0.3139, abs=1e-4), pytest.approx(0.6557, abs=1e-4))


AUJOURDHUI = D(2026, 11, 14)


def _lignes(aujourdhui=AUJOURDHUI):
    lois = _lois()
    deferees = {"a", "dc:2012-647"}

    def periodes(loi):
        return [("annee", str(loi.date.year))]

    lignes = c1.resultats(c1.lois_censurees(_censures(), lois), lois, deferees, periodes, aujourdhui)
    return {(x["periode"], x["serie"], x["ventilation"]): x for x in lignes}


def test_parts_effectifs_et_loi_non_promulguee():
    r = _lignes()
    assert r[("2013", "", "lois_promulguees")]["numerateur"] == 2  # a, b (2012-647 jamais promulguée)
    assert r[("2013", "", "lois_deferees")]["numerateur"] == 2
    dc = r[("2013", "", "dc/toutes/part_deferees")]
    assert (dc["numerateur"], dc["denominateur"]) == (2, 2)
    dc = r[("2013", "", "dc/toutes/part_promulguees")]
    assert (dc["numerateur"], dc["denominateur"]) == (1, 2)  # la loi non promulguée n'y entre pas
    assert r[("2013", "", "dc/5")]["numerateur"] == 0  # zéros publiés
    assert ("1990", "", "lois_promulguees") not in r  # avant 2010 : aucune période


def test_periode_incomplete_pour_les_qpc_seulement():
    r = _lignes(aujourdhui=D(2018, 1, 1))
    assert r[("2013", c1.SERIE_CITE, "qpc_5ans/toutes")]["incomplet"] is True
    assert r[("2013", "", "dc/toutes")]["incomplet"] is False
    assert _lignes()[("2013", c1.SERIE_CITE, "qpc_5ans/toutes")]["incomplet"] is False


def test_titre_du_senat_comparable_a_celui_de_constit():
    """2016-743 et 2016-744 DC : CONSTIT ne donne pas le numéro de la loi, retrouvée par son titre."""
    from donnees.transformation.outils import _normaliser_titre

    senat = "LOI n° 2016-1917 du 29 décembre 2016 de finances pour 2017"
    assert _normaliser_titre(senat) == _normaliser_titre("Loi de finances pour 2017")
    assert _normaliser_titre("LOI organique n° 2017-54 du 1er janvier 2017 relative à X") == "relative à x"


def test_h_reunit_les_familles_1_2_3_5():
    lois = _lois()
    censures = _censures() + [c1.CensureC1("DC", D(2014, 6, 1), {4, 6}, [("c", "deferee")])]
    r = c1.lois_censurees(censures, lois)
    assert r[("", "dc")][c1.H] == {"a", "dc:2012-647"}  # familles 1 et 2 ; famille 3
    assert r[("", "dc")]["toutes"] == {"a", "dc:2012-647", "c"}  # c : familles 4 et 6, hors de H


def test_h_lignes_sans_segment_de_famille():
    lois = _lois()

    def periodes(loi):
        return [("annee", str(loi.date.year))]

    lignes = c1.resultats_h(
        c1.lois_censurees(_censures(), lois), lois, {"a", "dc:2012-647"}, periodes, AUJOURDHUI
    )
    r = {(x["periode"], x["serie"], x["ventilation"]): x for x in lignes}
    assert r[("2013", c1.SERIE_CITE, "ensemble_5ans")]["numerateur"] == 3  # a (1, 2), 2012-647 (3), b (2)
    part = r[("2013", c1.SERIE_CITE, "ensemble_5ans/part_promulguees")]
    assert (part["numerateur"], part["denominateur"]) == (2, 2)
    assert not any("/h" in v for _p, _s, v in r)


def test_methodes_du_jalon_2_publiees_avant_les_resultats(db, client):
    """Définitions du jalon 2 (§ 1) : la méthode est publiée avant les séries, qui restent hors de l'API."""
    from indicateurs.calcul import definitions

    definitions()
    codes = [d["code"] for d in client.get("/api/indicateurs").json()]
    assert codes == [
        "I1",
        "I2",
        "I3",
        "H",
        "C1",
        "C3a",
        "C3b",
        "C5",
        "FC",
        "DS",
        "OR",
        "PA",
        "RE",
        "HI",
        "HC",
    ]
    # résultats : tous ouverts sur la branche jalon2 (14/11/2026), sauf un code inconnu
    assert client.get("/api/indicateurs/C9").status_code == 404


def test_liste_des_lois_identique_aux_comptes():
    """Liste des lois (page de chaque législature, 14/11/2026) : mêmes lois que les ensembles du calcul ;
    deux censures d'une même décision restent distinctes, avec leurs familles."""
    censures = _censures() + [
        c1.CensureC1("DC", D(2013, 2, 20), {6}, [("a", "deferee")], {"censure": 99, "decision": "X DC"})
    ]
    lois = _lois()
    detail = {x["cle"]: x for x in c1.detail_lois(censures, lois, lambda loi: 14)}
    assert set(detail) == {"a", "b", "c", "dc:2012-647"}  # loi antérieure à 2010 exclue
    r = c1.lois_censurees(censures, lois)
    for (serie, controle), par_famille in r.items():
        for famille, cles in par_famille.items():
            assert cles == {k for k, x in detail.items() if f"{serie}|{controle}|{famille}" in x["comptes"]}
    assert sorted(c["familles"] for c in detail["a"]["censures"]) == [[1, 2], [6]]
    c = detail["c"]["censures"][0]
    assert (c["rattachement"], c["a_5_ans"]) == ("historique_legifrance", False)
    assert detail["dc:2012-647"]["promulguee"] is False
