# ruff: noqa: E501
"""Régimes d'exception (phase D, fiche 3 de docs/synthese/sources.md) : déclarations, prorogations et fins de
l'état d'urgence et de l'état d'urgence sanitaire, lues phrase par phrase dans les articles du Journal
officiel. Phrases tirées du fonds JORF."""

import datetime as dt

import pytest

from collecte.extraction import article_regime
from donnees import regimes as r

PUB = dt.date(2020, 3, 24)


@pytest.mark.parametrize(
    ("phrase", "acte", "regime", "debut", "fin"),
    [
        (
            "L'état d'urgence est déclaré, à compter du 9 novembre 2005, à zéro heure, sur le territoire métropolitain.",
            "declaration", "urgence", dt.date(2005, 11, 9), None,
        ),
        (
            "L'état d'urgence déclaré sur le territoire métropolitain par le décret n° 2005-1386 du 8 novembre 2005 est prorogé pour une période de trois mois à compter du 21 novembre 2005.",
            "prorogation", "urgence", dt.date(2005, 11, 21), dt.date(2006, 2, 20),
        ),
        (
            "- Est prorogé, à compter du 16 juillet 2017, jusqu'au 1er novembre 2017, l'état d'urgence : - déclaré par le décret n° 2015-1475 du 14 novembre 2015",
            "prorogation", "urgence", dt.date(2017, 7, 16), dt.date(2017, 11, 1),
        ),
        (
            "l'état d'urgence sanitaire est déclaré pour une durée de deux mois à compter de l'entrée en vigueur de la présente loi.",
            "declaration", "sanitaire", dt.date(2020, 3, 25), dt.date(2020, 5, 24),
        ),
        (
            "I.-L'état d'urgence sanitaire déclaré par l'article 4 de la loi n° 2020-290 du 23 mars 2020 d'urgence pour faire face à l'épidémie de covid-19 est prorogé jusqu’au 10 juillet 2020 inclus.",
            "prorogation", "sanitaire", None, dt.date(2020, 7, 10),
        ),
        (
            "Il est mis fin, à La Réunion, à compter du 15 octobre 2021, à l'état d'urgence sanitaire déclaré par l'article 1er du décret du 13 juillet 2021",
            "fin", "sanitaire", dt.date(2021, 10, 15), None,
        ),
        (
            "L'état d'urgence est déclaré sur l'ensemble du territoire de la Nouvelle-Calédonie.",
            "declaration", "urgence", PUB, None,
        ),
    ],
)  # fmt: skip
def test_lire_phrase(phrase, acte, regime, debut, fin):
    a = r.lire_phrase(phrase, PUB)
    assert (a["acte"], a["regime"], a["debut"], a["fin"]) == (acte, regime, debut, fin)


@pytest.mark.parametrize(
    "phrase",
    [
        # règles générales, pas des actes
        "L. 3131-13.-L'état d'urgence sanitaire est déclaré par décret en conseil des ministres pris sur le rapport du ministre chargé de la santé.",
        "Il peut être mis fin à l'état d'urgence sanitaire par décret en conseil des ministres avant l'expiration du délai.",
        "les pouvoirs de police que les préfets tiennent du code, lorsque l'état d'urgence est déclaré, les pouvoirs prévus",
        "qui expirent dans un délai de six mois à compter de la date de la cessation de l'état d'urgence sanitaire, sont prorogées de plein droit",
        "Le mandat en cours des conseillers est prorogé jusqu'au renouvellement, pendant l'état d'urgence sanitaire.",
    ],
)  # fmt: skip
def test_regles_generales_ecartees(phrase):
    assert r.lire_phrase(phrase, PUB) is None


def test_territoire_et_textes_cites():
    a = r.lire_phrase(
        "L'état d'urgence sanitaire déclaré par le décret n° 2020-1257 du 14 octobre 2020 déclarant l'état d'urgence sanitaire est prorogé jusqu'au 30 septembre 2021 inclus sur le seul territoire de la Guyane.",
        PUB,
    )
    assert a["cites"] == ["2020-1257"] and a["territoire"] == "sur le seul territoire de la Guyane"


def test_ajouter():
    assert r.ajouter(dt.date(2016, 1, 31), 1, "mois") == dt.date(2016, 2, 28)
    assert r.ajouter(dt.date(2015, 11, 14), 12, "jours") == dt.date(2015, 11, 25)


ARTICLE = """<ARTICLE><META><META_COMMUN><ID>JORFARTI000031473406</ID></META_COMMUN><META_SPEC><META_ARTICLE>
<NUM>1</NUM></META_ARTICLE></META_SPEC></META><CONTEXTE>
<TEXTE cid="JORFTEXT000031473404" date_publi="2015-11-14" date_signature="2015-11-14" nature="DECRET" nor="INTX1527633D" num="2015-1475">
<TITRE_TXT c_titre_court="Décret n° 2015-1475 du 14 novembre 2015" debut="2999-01-01">Décret n° 2015-1475 du 14 novembre 2015 portant application de la loi n° 55-385 du 3 avril 1955</TITRE_TXT>
</TEXTE></CONTEXTE><BLOC_TEXTUEL><CONTENU><p>L'état d'urgence est déclaré, à compter du 14 novembre 2015, à zéro heure, sur le territoire métropolitain et en Corse.</p></CONTENU></BLOC_TEXTUEL></ARTICLE>"""


def test_lire_article():
    a = r.lire_article(ARTICLE)
    assert (a["texte_cid"], a["nature"], a["numero"], a["article"]) == (
        "JORFTEXT000031473404",
        "DECRET",
        "2015-1475",
        "1",
    )
    assert a["date"] == dt.date(2015, 11, 14) and a["titre"].startswith("Décret n° 2015-1475")
    [acte] = a["actes"]
    assert (
        acte["acte"] == "declaration" and acte["territoire"] == "sur le territoire métropolitain et en Corse"
    )
    assert article_regime(ARTICLE)
    assert not article_regime(ARTICLE.replace('nature="DECRET"', 'nature="ARRETE"'))
    assert not article_regime(ARTICLE.replace("est déclaré", "a été évoqué"))


def test_prorogation_par_remplacement_de_date():
    phrase = "A l'article 1er de la loi n° 2020-1379 du 14 novembre 2020 autorisant la prorogation de l'état d'urgence sanitaire et portant diverses mesures de gestion de la crise sanitaire, la date : « 16 février 2021 » est remplacée par la date : « 1er juin 2021 »."
    a = r.lire_phrase(phrase, PUB)
    assert (a["acte"], a["regime"], a["fin"], a["cites"]) == (
        "prorogation",
        "sanitaire",
        dt.date(2021, 6, 1),
        ["2020-1379"],
    )
    # une autre date de la même loi (article 11 : conservation des données) n'est pas une prorogation
    autre = "Au premier alinéa du I de l'article 11 de la loi n° 2020-546 du 11 mai 2020 prorogeant l'état d'urgence sanitaire et complétant ses dispositions, la date : « 1er avril 2021 » est remplacée par la date : « 31 décembre 2021 »."
    assert r.lire_phrase(autre, PUB) is None
    assert article_regime(
        ARTICLE.replace(
            "est déclaré, à compter du 14 novembre 2015,",
            "a été évoqué ; la date : « 1er avril 2021 » est remplacée par la date : « 31 décembre 2021 »",
        )
    )


def test_territoire_les_seuls():
    a = r.lire_phrase(
        "L'état d'urgence sanitaire, déclaré par l'article 4 de la loi n° 2020-290 du 23 mars 2020, est prorogé jusqu'au 30 octobre 2020 inclus sur les seuls territoires de la Guyane et de Mayotte.",
        PUB,
    )
    assert a["territoire"] == "sur les seuls territoires de la Guyane et de Mayotte"
