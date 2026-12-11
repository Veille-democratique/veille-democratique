# ruff: noqa: E501
"""Révisions de la Constitution et référendums (étude du 11/12/2026,
docs/synthese/etude-revisions-constitution.md) : lecture des dossiers, filtre des décrets du Journal officiel,
décisions REF et RIP, transformation. Titres et visas repris des textes réels (stock JORF du 08/11/2026)."""

import datetime as dt
import xml.etree.ElementTree as ET

import pytest

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import revisions as r
from donnees.models import DecisionCC, DecisionReferendumCC, DecretRevision
from donnees.transformation import Transformation


def _decret(
    titre,
    visas="",
    ident="JORFTEXT000049210412",
    nature="DECRET",
    publi="2024-03-01",
    texte="2024-02-29",
    num="",
):
    return (
        f"<TEXTE_VERSION><META><META_COMMUN><ID>{ident}</ID><NATURE>{nature}</NATURE></META_COMMUN>"
        f"<META_SPEC><META_TEXTE_CHRONICLE><NUM>{num}</NUM><DATE_PUBLI>{publi}</DATE_PUBLI>"
        f"<DATE_TEXTE>{texte}</DATE_TEXTE></META_TEXTE_CHRONICLE><META_TEXTE_VERSION><TITREFULL>{titre}</TITREFULL>"
        f"</META_TEXTE_VERSION></META_SPEC></META><VISAS><CONTENU><p>{visas}</p></CONTENU></VISAS></TEXTE_VERSION>"
    )


CONGRES_2024 = "Décret du 29 février 2024 tendant à soumettre un projet de loi constitutionnelle au Parlement réuni en Congrès"
VISAS_2024 = (
    "Le Président de la République, Sur le rapport du Premier ministre, Vu l'article 89 de la Constitution,"
)
REF_2000 = "Décret n° 2000-655 du 12 juillet 2000 décidant de soumettre un projet de révision de la Constitution au référendum"
VISAS_2000 = (
    "Le Président de la République, Vu la Constitution, notamment ses articles 3, 60 et 89 ; Vu le projet de loi "
    "constitutionnelle relatif à la durée du mandat du Président de la République, adopté en termes identiques par "
    "l'Assemblée nationale et le Sénat ; Le Conseil constitutionnel consulté dans les conditions prévues par "
    "l'article 46 de l'ordonnance no 58-1067 portant loi organique du 7 novembre 1958 ;"
)
REF_2005 = "Décret n° 2005-218 du 9 mars 2005 décidant de soumettre un projet de loi au référendum"
VISAS_2005 = (
    "Le Président de la République, Sur proposition du Gouvernement, Vu la Constitution, notamment ses articles 3, "
    "11, 19, 52, 53 et 60 ; Le Conseil constitutionnel consulté dans les conditions prévues par l'article 46 de "
    "l'ordonnance n° 58-1067 portant loi organique du 7 novembre 1958 ; Vu la décision du Conseil constitutionnel "
    "n° 2004-505 DC du 19 novembre 2004, Décrète :"
)
ABROGATION_2000 = "Décret du 19 janvier 2000 abrogeant le décret du 3 novembre 1999 tendant à soumettre deux projets de loi constitutionnelle au Parlement réuni en Congrès"


# ---------- décrets du Journal officiel ----------


def test_filtre_des_decrets():
    assert r.garder_decret(_decret(CONGRES_2024))
    assert r.garder_decret(_decret(REF_2005))
    assert r.garder_decret(_decret(ABROGATION_2000))
    assert r.garder_decret(
        _decret(
            "DÉCRET DU 13 JUILLET 1993 TENDANT A SOUMETTRE UN PROJET DE LOI CONSTITUTIONNELLE AU PARLEMENT CONVOQUÉ EN CONGRÈS"
        )
    )
    # rectificatif, autre nature, décret sans rapport (congrès de Nouvelle-Calédonie, Congrès de l'article 18)
    assert not r.garder_decret(_decret(REF_2005 + " (rectificatif)"))
    assert not r.garder_decret(_decret(CONGRES_2024, nature="LOI"))
    assert not r.garder_decret(
        _decret(
            "Décret n° 2026-416 du 29 mai 2026 portant convocation des électeurs pour le renouvellement intégral des membres du congrès et des assemblées de province de la Nouvelle-Calédonie"
        )
    )
    assert not r.garder_decret(
        _decret(
            "Décret du 28 juin 2017 réunissant le Congrès par application de l'article 18 de la Constitution"
        )
    )
    assert not r.garder_decret(_decret(CONGRES_2024, ident="JORFARTI000049210413"))


def test_type_et_fondement():
    d = r.lire_decret(_decret(CONGRES_2024, VISAS_2024))
    assert (d["type"], d["articles_visas"], d["fondement"]) == ("congrès", ["89"], "89")
    assert (d["date"], d["date_publication"]) == (dt.date(2024, 2, 29), dt.date(2024, 3, 1))
    d = r.lire_decret(_decret(REF_2000, VISAS_2000))
    # l'article 46 de l'ordonnance n'est pas un article de la Constitution
    assert (d["type"], d["articles_visas"], d["fondement"]) == (
        "référendum (révision)",
        ["3", "60", "89"],
        "89",
    )
    d = r.lire_decret(_decret(REF_2005, VISAS_2005))
    assert (d["type"], d["articles_visas"], d["fondement"]) == (
        "référendum (loi)",
        ["3", "11", "19", "52", "53", "60"],
        "11",
    )
    assert r.lire_decret(_decret(ABROGATION_2000))["type"] == "abrogation"
    # visas vides dans les versions anciennes : voie non déduite
    d = r.lire_decret(
        _decret(
            "Décret du 5 octobre 1988 DECIDANT DE SOUMETTRE UN PROJET DE LOI AU REFERENDUM",
            texte="2999-01-01",
        )
    )
    assert (d["fondement"], d["date"]) == ("", None)


# ---------- dossiers de l'Assemblée ----------

ACTES_IVG = [
    {"codeActe": "AN1"},
    {
        "codeActe": "AN1-DEPOT",
        "dateActe": "2023-12-12T00:00:00.000+01:00",
        "texteAssocie": "PRJLANR5L16B1983",
    },
    {"codeActe": "AN1-COM-FOND-RAPPORT", "dateActe": "2024-01-17", "texteAssocie": "RAPPANR5L16B2070"},
    {
        "codeActe": "AN1-DEBATS-DEC",
        "dateActe": "2024-01-30",
        "statutConclusion": {"libelle": "adopté"},
        "voteRefs": {"voteRef": "VTANR5L16V3289"},
    },
    {"codeActe": "SN1-DEPOT", "dateActe": "2024-01-31", "texteAssocie": "PRJLSNR5S419B0299"},
    {"codeActe": "SN1-DEBATS-DEC", "dateActe": "2024-02-28", "statutConclusion": {"libelle": "modifié"}},
    {"codeActe": "CG22-CONV", "dateActe": "2024-02-29"},
    {"codeActe": "CG22-DEBATS-SEANCE", "dateActe": "2024-03-04"},
    {"codeActe": "CG22-DEBATS-DEC", "dateActe": "2024-03-04", "statutConclusion": {"libelle": "adopté"}},
    {"codeActe": "PROM"},
    {
        "codeActe": "PROM-PUB",
        "dateActe": "2024-03-08",
        "infoJO": {"urlLegifrance": "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000049252321"},
    },
]


def test_etapes_et_nature():
    assert r.nature_texte(ACTES_IVG) == "projet"
    e = r.etapes(ACTES_IVG)
    assert [(x["chambre"], x["type"], x["issue"]) for x in e] == [
        ("Assemblée nationale", "dépôt", ""),
        ("Assemblée nationale", "décision", "adopté"),
        ("Sénat", "dépôt", ""),
        ("Sénat", "décision", "modifié"),
        ("Congrès", "réunion du Congrès", ""),
        ("Congrès", "décision", "adopté"),
        ("Président de la République", "promulgation", ""),
    ]
    assert e[1]["scrutin"] == "VTANR5L16V3289"
    assert e[0]["date"] == dt.date(2023, 12, 12)
    assert e[-1]["url_legifrance"].endswith("JORFTEXT000049252321")
    assert r.vivant("projet", e)


def test_proposition_vivante_ou_non():
    deposee = [{"codeActe": "AN1-DEPOT", "dateActe": "2025-01-07", "texteAssocie": "PIONANR5L17B0712"}]
    assert r.nature_texte(deposee) == "proposition"
    assert not r.vivant("proposition", r.etapes(deposee))
    adoptee = deposee + [
        {"codeActe": "AN1-DEBATS-DEC", "dateActe": "2025-02-01", "statutConclusion": {"libelle": "adoptée"}}
    ]
    assert r.vivant("proposition", r.etapes(adoptee))
    rejetee = deposee + [
        {"codeActe": "AN1-DEBATS-DEC", "dateActe": "2025-02-01", "statutConclusion": {"libelle": "rejetée"}}
    ]
    assert not r.vivant("proposition", r.etapes(rejetee))
    assert r.nature_texte([{"codeActe": "AN1"}]) == ""


# ---------- décisions REF et RIP ----------


def test_type_decision():
    assert (
        r.type_decision(
            "REF", "Proclamation des résultats du référendum du 28 octobre 1962 relatif au projet de loi"
        )
        == "proclamation des résultats"
    )
    assert (
        r.type_decision(
            "REF", "Décision du 25 juillet 2000 sur une requête présentée par Monsieur Stéphane HAUCHEMAILLE"
        )
        == "requête"
    )
    assert (
        r.type_decision(
            "REF", "Décision du 17 mars 2005 portant nomination des délégués du Conseil constitutionnel"
        )
        == "désignation des délégués"
    )
    assert (
        r.type_decision(
            "REF", "Observations du Conseil constitutionnel relatives au référendum du 20 septembre 1992"
        )
        == "observations"
    )
    assert (
        r.type_decision(
            "RIP",
            "Proposition de loi visant à affirmer que l’âge légal de départ à la retraite ne peut être fixé au-delà de 62 ans",
        )
        == "contrôle d'une proposition (RIP)"
    )


# ---------- transformation ----------


@pytest.fixture
def brut(db):
    collectes = {}

    def creer(source, ident, contenu):
        c = collectes.setdefault(
            source, Collecte.objects.create(source=source, url="https://x", nom_fichier="x", statut="ok")
        )
        return EnregistrementBrut.objects.create(
            source=source, identifiant_source=ident, empreinte=ident.ljust(64, "0")[:64],
            contenu=contenu, premiere_collecte=c, derniere_collecte=c,
        )  # fmt: skip

    return creer


def test_transformation_decrets(brut):
    brut(Source.JORF_REVISIONS, "JORFTEXT000049210412", {"xml": _decret(CONGRES_2024, VISAS_2024)})
    brut(
        Source.JORF_REVISIONS,
        "JORFTEXT000000766148",
        {
            "xml": _decret(
                REF_2000,
                VISAS_2000,
                ident="JORFTEXT000000766148",
                publi="2000-07-13",
                texte="2000-07-12",
                num="2000-655",
            )
        },
    )
    tr = Transformation()
    tr.decrets_revision()
    assert DecretRevision.objects.count() == 2
    d = DecretRevision.objects.get(identifiant_source="JORFTEXT000000766148")
    assert (d.type, d.fondement, d.numero, d.articles_visas) == (
        "référendum (révision)",
        "89",
        "2000-655",
        ["3", "60", "89"],
    )
    assert d.url_source == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000766148"
    assert tr.rapport.comptes["decrets_revision"] == 2


def _constit(nature, numero, date, titre, solution=""):
    return (
        f"<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>CONSTEXT{numero}</ID><URL>x</URL><NATURE>{nature}</NATURE></META_COMMUN>"
        f"<META_SPEC><META_JURI><TITRE>{titre}</TITRE><DATE_DEC>{date}</DATE_DEC><NUMERO>{numero}</NUMERO>"
        f"<SOLUTION>{solution}</SOLUTION><ECLI>ECLI:FR:CC:{numero}</ECLI><URL_CC>https://www.conseil-constitutionnel.fr/decision/{numero}</URL_CC></META_JURI></META_SPEC></META></TEXTE_JURI_CONSTIT>"
    )


def test_transformation_decisions_ref_a_part(brut):
    """Les décisions REF et RIP vont dans leur table : DecisionCC, que lisent les indicateurs, n'en reçoit pas."""
    tr = Transformation()
    objets, textes = [], {}
    tr.decisions_referendum = {}
    for nature, numero, jour, titre, solution in [
        ("REF", "62-9", "1962-11-06", "Proclamation des résultats du référendum du 28 octobre 1962", ""),
        (
            "REF",
            "2000-21",
            "2000-07-25",
            "Décision du 25 juillet 2000 sur une requête présentée par Monsieur Stéphane HAUCHEMAILLE",
            "Rejet",
        ),
        (
            "RIP",
            "2023-4",
            "2023-04-14",
            "Proposition de loi visant à affirmer que l’âge légal de départ à la retraite ne peut être fixé au-delà de 62 ans",
            "Non conformité",
        ),
    ]:
        b = brut(
            Source.CONSTIT, f"CONSTEXT{numero}", {"xml": _constit(nature, numero, jour, titre, solution)}
        )
        tr._decision(b, ET.fromstring(b.contenu["xml"]), objets, textes)
    assert objets == []
    DecisionReferendumCC.objects.bulk_create(tr.decisions_referendum.values())
    assert DecisionCC.objects.count() == 0
    ref = DecisionReferendumCC.objects.get(numero="2000-21")
    assert (ref.nature, ref.type, ref.solution, ref.date) == ("REF", "requête", "Rejet", dt.date(2000, 7, 25))
    assert DecisionReferendumCC.objects.get(numero="62-9").type == "proclamation des résultats"
    assert DecisionReferendumCC.objects.get(numero="2023-4").type == "contrôle d'une proposition (RIP)"
