# ruff: noqa: E501
"""Ordonnances de l'article 38 (phase D, fiche 2 de docs/synthese/sources.md) : fondement lu dans le visa,
ratifications lues dans les phrases « est (sont) ratifiée(s) », habilitations ; textes tirés du Journal
officiel."""

import datetime as dt

import pytest

from collecte.extraction import article_loi_ordonnances
from donnees import ordonnances as o


@pytest.mark.parametrize(
    ("visas", "attendu"),
    [
        ("Vu la Constitution, notamment son article 38 ; Vu le code civil", "38"),
        ("Vu la Constitution, notamment ses articles 38 et 74-1 ;", "38"),
        ("Vu la Constitution, notamment son article 74-1 ;", "74-1"),
        ("Vu la Constitution, notamment son article 92 ;", ""),
        ("Vu la Constitution ; Vu la loi n° 2019-486, notamment son article 38", ""),
        ("Vu le code de commerce ;", ""),
    ],
)
def test_fondement(visas, attendu):
    assert o.fondement(visas) == attendu


def test_ratification_dans_la_phrase():
    texte = (
        "I.-L'ordonnance n° 2022-408 du 23 mars 2022 relative au régime de responsabilité financière des "
        "gestionnaires publics est ratifiée. II.-Après le 14° de l'article L. 142-1-1 du code des juridictions "
        "financières, il est inséré un 15° ainsi rédigé. III.-L'ordonnance n° 58-1100 du 17 novembre 1958 est modifiée."
    )
    assert o.ratifiees(texte) == ["2022-408"]


def test_ratification_par_liste():
    texte = (
        "I. ― Sont ratifiées : 1° L'ordonnance n° 2005-389 du 28 avril 2005 relative au transfert d'une partie du "
        "personnel ; 2° L'ordonnance n° 2005-395 du 28 avril 2005 relative au service public du changement "
        "d'adresse. II. ― L'article L. 12 est abrogé."
    )
    assert o.ratifiees(texte) == ["2005-389", "2005-395"]


def test_liste_qui_cite_une_loi_d_habilitation():
    texte = (
        "Sont ratifiées les ordonnances suivantes, prises en application de la loi n° 99-899 du 25 octobre 1999 "
        "portant habilitation du Gouvernement à prendre, par ordonnances, les mesures : 1° Ordonnance n° 2000-371 "
        "du 26 avril 2000 ; 2° Ordonnances nos 2000-372 et 2000-373 du 26 avril 2000."
    )
    assert o.ratifiees(texte) == ["2000-371", "2000-372", "2000-373"]


def test_habilitation_sans_ratification():
    texte = (
        "Dans les conditions prévues à l'article 38 de la Constitution, le Gouvernement est autorisé à prendre par "
        "voie d'ordonnance toute mesure relevant du domaine de la loi. Un projet de loi de ratification est "
        "déposé devant le Parlement dans un délai de trois mois à compter de la publication de l'ordonnance."
    )
    assert o.ratifiees(texte) == []
    assert o.HABILITATION.search(texte)


ARTICLE = """<ARTICLE><META><META_COMMUN><ID>JORFARTI000048242312</ID></META_COMMUN><META_SPEC><META_ARTICLE>
<NUM>40</NUM></META_ARTICLE></META_SPEC></META><CONTEXTE>
<TEXTE cid="JORFTEXT000048242288" date_publi="2023-10-24" date_signature="2023-10-23" nature="LOI" nor="ECOX2310860L" num="2023-973" num_parution_jo="0247">
<TITRE_TXT c_titre_court="LOI n°2023-973 du 23 octobre 2023" debut="2999-01-01">LOI n° 2023-973 du 23 octobre 2023 relative à l'industrie verte (1)</TITRE_TXT>
</TEXTE></CONTEXTE><BLOC_TEXTUEL><CONTENU><p>L'ordonnance n° 2022-1611 du 22 décembre 2022 est ratifiée.</p></CONTENU></BLOC_TEXTUEL></ARTICLE>"""


def test_lire_article():
    a = o.lire_article(ARTICLE)
    assert a["loi_cid"] == "JORFTEXT000048242288" and a["loi_numero"] == "2023-973"
    assert a["loi_date"] == dt.date(2023, 10, 23) and a["article"] == "40"
    assert a["loi_titre"].startswith("LOI n° 2023-973")
    assert a["ratifiees"] == ["2022-1611"] and not a["habilite"]
    assert article_loi_ordonnances(ARTICLE)
    assert not article_loi_ordonnances(ARTICLE.replace('nature="LOI"', 'nature="DECRET"'))


def test_lire_ordonnance():
    xml = """<TEXTE_VERSION><META><META_COMMUN><ID>JORFTEXT000041746313</ID><NATURE>ORDONNANCE</NATURE></META_COMMUN>
<META_SPEC><META_TEXTE_CHRONICLE><CID>JORFTEXT000041746313</CID><NUM>2020-306</NUM><NOR>JUSC2008608R</NOR>
<DATE_PUBLI>2020-03-26</DATE_PUBLI><DATE_TEXTE>2020-03-25</DATE_TEXTE></META_TEXTE_CHRONICLE>
<META_TEXTE_VERSION><TITREFULL>Ordonnance n° 2020-306 du 25 mars 2020 relative à la prorogation des délais</TITREFULL>
</META_TEXTE_VERSION></META_SPEC></META><VISAS><CONTENU><p>Vu la Constitution, notamment son article 38 ;</p></CONTENU></VISAS></TEXTE_VERSION>"""
    assert o.lire_ordonnance(xml) == {
        "cid": "JORFTEXT000041746313", "numero": "2020-306", "nor": "JUSC2008608R",
        "date_texte": dt.date(2020, 3, 25), "date_publication": dt.date(2020, 3, 26),
        "titre": "Ordonnance n° 2020-306 du 25 mars 2020 relative à la prorogation des délais", "fondement": "38",
    }  # fmt: skip
    # numéro absent des métadonnées : lu dans le titre ; date 2999 : non renseignée
    sans = xml.replace("<NUM>2020-306</NUM>", "").replace("2020-03-25", "2999-01-01")
    assert o.lire_ordonnance(sans)["numero"] == "2020-306" and o.lire_ordonnance(sans)["date_texte"] is None
