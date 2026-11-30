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


@pytest.mark.parametrize(
    "texte",
    [
        "le Gouvernement est autorisé à prendre, par ordonnance, les mesures",
        "à légiférer par voie d'ordonnance",
    ],
)
def test_habilitation_avec_virgules(texte):
    assert o.HABILITATION.search(texte)


# ---------- indicateur OR (code public G5) ----------

from django.utils import timezone  # noqa: E402

from collecte.models import Collecte, EnregistrementBrut, Source  # noqa: E402
from donnees.models import ArticleLoiOrdonnances, Ordonnance  # noqa: E402
from indicateurs import ordonnances as ind  # noqa: E402


@pytest.fixture
def trace(db):
    c = Collecte.objects.create(source=Source.JORF_ORDONNANCES, url="https://x", nom_fichier="x", statut="ok")
    brut = EnregistrementBrut.objects.create(
        source=Source.JORF_ORDONNANCES, identifiant_source="x", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip
    return {"enregistrement_brut": brut, "date_verification": timezone.now()}


def _article(trace, ident, jour, habilite=False, ratifie=True, loi="L1"):
    return ArticleLoiOrdonnances.objects.create(
        identifiant_source=ident, loi_cid=loi, loi_numero=loi, loi_date=jour, article="1",
        habilite=habilite, ratifie=ratifie, **trace,
    )  # fmt: skip


def _ordonnance(trace, numero, jour, fondement="38", ratification=None):
    return Ordonnance.objects.create(
        identifiant_source=numero, numero=numero, date=jour, titre=numero, fondement=fondement,
        ratification=ratification, **trace,
    )  # fmt: skip


def test_echeance():
    assert ind.echeance(dt.date(2020, 2, 29)) == dt.date(2023, 2, 28)
    assert ind.echeance(dt.date(2020, 3, 25)) == dt.date(2023, 3, 25)


def test_resultats(trace):
    dans_delai = _article(trace, "A1", dt.date(2023, 3, 25))
    trop_tard = _article(trace, "A2", dt.date(2024, 1, 10))
    _ordonnance(trace, "2020-306", dt.date(2020, 3, 25), ratification=dans_delai)
    _ordonnance(trace, "2020-307", dt.date(2020, 3, 25), ratification=trop_tard)
    _ordonnance(trace, "2020-308", dt.date(2020, 4, 1))
    _ordonnance(trace, "2020-309", dt.date(2020, 5, 1), fondement="74-1", ratification=dans_delai)
    _ordonnance(trace, "1999-1", dt.date(1999, 5, 1))  # avant 2000 : hors série
    _article(trace, "H1", dt.date(2024, 6, 1), habilite=True, ratifie=False, loi="L2")
    _article(trace, "H2", dt.date(2024, 6, 1), habilite=True, ratifie=False, loi="L2")
    lignes = ind.resultats(*ind.charger(), dt.date(2025, 6, 1))
    v = {(x["periode"], x["ventilation"]): x for x in lignes}
    assert v[("2020", "ordonnances")]["numerateur"] == 3
    assert (v[("2020", "ratifiees_3_ans")]["numerateur"], v[("2020", "ratifiees_3_ans")]["denominateur"]) == (
        1,
        3,
    )
    assert v[("2020", "ratifiees")]["numerateur"] == 2
    assert not v[("2020", "ratifiees_3_ans")]["incomplet"]
    # 2022 : délai de 3 ans encore ouvert le 1er juin 2025 ; 2025 : année en cours
    assert v[("2022", "ratifiees_3_ans")]["incomplet"] and v[("2025", "ordonnances")]["incomplet"]
    assert (
        v[("2020", "ordonnances_74_1")]["numerateur"],
        v[("2020", "ratifiees_3_ans_74_1")]["numerateur"],
    ) == (1, 1)
    assert (v[("2024", "habilitations")]["numerateur"], v[("2024", "lois_habilitation")]["numerateur"]) == (
        2,
        1,
    )
    assert ("1999", "ordonnances") not in v


def test_api_ordonnances(client, trace):
    loi = _article(trace, "A1", dt.date(2023, 3, 25))
    _ordonnance(trace, "2020-306", dt.date(2020, 3, 25), ratification=loi)
    _ordonnance(trace, "2021-1", dt.date(2021, 1, 6))
    _article(trace, "H1", dt.date(2024, 6, 1), habilite=True, ratifie=False, loi="L2")
    r = client.get("/api/ordonnances", {"annee": 2020}).json()
    assert [x["numero"] for x in r] == ["2020-306"]
    assert r[0]["ratifiee_dans_le_delai"] and r[0]["ratification"]["loi_numero"] == "L1"
    assert [x["loi_numero"] for x in client.get("/api/ordonnances/habilitations").json()] == ["L2"]
    csv = client.get("/api/export/ordonnances.csv").content.decode("utf-8-sig")
    assert csv.splitlines()[0].startswith("numero;date;fondement") and "2021-1" in csv
