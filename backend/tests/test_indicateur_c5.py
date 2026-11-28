# ruff: noqa: E501  (jeux de données de test sur une ligne)
"""C5 : articles censurés comme cavaliers ou pour l'entonnoir (définitions du jalon 2 v0.6, § 4)."""

import datetime as dt

from indicateurs import c5

D = dt.date


def _lignes():
    deferees = {1: D(2013, 1, 10), 2: D(2013, 5, 1), 3: D(2014, 3, 1), 9: D(2009, 12, 1)}
    articles = [
        (1, D(2013, 1, 10), "cavalier", "3"),
        (1, D(2013, 1, 10), "cavalier", "3"),  # même article lu deux fois : une seule fois
        (1, D(2013, 1, 10), "entonnoir", "3"),  # deux catégories : une fois dans le total
        (1, D(2013, 1, 10), "cavalier_financier", "7"),
        (3, D(2014, 3, 1), "entonnoir", "12"),
        (9, D(2009, 12, 1), "cavalier", "1"),  # avant 2010 : hors champ
        (4, D(2013, 6, 1), "cavalier", "2"),  # décision hors périmètre (traité, annexe…)
    ]

    def periodes(jour):
        return [("annee", str(jour.year))]

    return {(x["periode"], x["ventilation"]): x for x in c5.resultats(articles, deferees, periodes)}


def test_articles_distincts_et_categories():
    r = _lignes()
    assert r[("2013", "articles/total")]["numerateur"] == 2
    assert r[("2013", "articles/cavalier")]["numerateur"] == 1
    assert r[("2013", "articles/entonnoir")]["numerateur"] == 1
    assert r[("2013", "articles/cavalier_financier")]["numerateur"] == 1
    assert ("2009", "lois_deferees") not in r


def test_part_des_lois_deferees():
    r = _lignes()
    assert r[("2013", "lois_deferees")]["numerateur"] == 2
    part = r[("2013", "lois_avec/total/part_deferees")]
    assert (part["numerateur"], part["denominateur"]) == (1, 2)
    assert r[("2014", "lois_avec/cavalier/part_deferees")]["numerateur"] == 0  # zéros publiés


def test_liste_des_decisions_identique_aux_comptes():
    """Liste des décisions de C5 (14/11/2026) : mêmes articles distincts que le calcul."""
    deferees = {1: D(2013, 1, 10), 3: D(2014, 3, 1), 9: D(2009, 12, 1)}
    articles = [
        (1, D(2013, 1, 10), "cavalier", "3"), (1, D(2013, 1, 10), "cavalier", "3"),
        (1, D(2013, 1, 10), "entonnoir", "3"), (1, D(2013, 1, 10), "cavalier_financier", "7"),
        (3, D(2014, 3, 1), "entonnoir", "12"), (9, D(2009, 12, 1), "cavalier", "1"), (4, D(2013, 6, 1), "cavalier", "2"),
    ]  # fmt: skip
    d = {x["cle"]: x for x in c5.detail(articles, deferees, lambda jour: 14)}
    assert set(d) == {1, 3}
    assert d[1]["articles"] == {"cavalier": ["3"], "cavalier_financier": ["7"], "entonnoir": ["3"]}
    assert d[1]["total"] == 2  # l'article 3, dans deux catégories, compte une fois
    r = {
        (x["periode"], x["ventilation"]): x["numerateur"]
        for x in c5.resultats(articles, deferees, lambda j: [("p", "p")])
    }
    assert sum(x["total"] for x in d.values()) == r[("p", "articles/total")]
