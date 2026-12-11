# ruff: noqa: E501
"""Révisions de la Constitution et référendums (étude du 11/12/2026,
docs/synthese/etude-revisions-constitution.md) : lecture des dossiers, filtre des décrets du Journal officiel,
décisions REF et RIP, transformation. Titres et visas repris des textes réels (stock JORF du 08/11/2026)."""

import datetime as dt
import xml.etree.ElementTree as ET

import pytest

from collecte import site_cc
from collecte.models import Collecte, EnregistrementBrut, Source
from collecte.service import collecter_textes_revision, textes_revision_a_lire
from donnees import revisions as r
from donnees.models import (
    DecisionCC,
    DecisionReferendumCC,
    DecretRevision,
    DossierLegislatif,
    Legislature,
    TexteRevision,
)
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


# ---------- PR 2 : articles de la Constitution modifiés par le texte déposé ----------
# Extraits des textes réels (pages lues le 11/12/2026)

MOTION_CONSTRUCTIVE = (  # PIONANR5L17B3395
    "EXPOSÉ DES MOTIFS La présente proposition modifie l’article 49. PROPOSITION DE LOI CONSTITUTIONNELLE "
    "Article 1 er Le premier alinéa de l’article 8 de la Constitution est complété par une phrase ainsi rédigée : "
    "« Lorsque l’Assemblée nationale adopte une motion de censure désignant une personne appelée à exercer les "
    "fonctions de Premier ministre dans les conditions prévues au deuxième alinéa de l’article 49, le Président "
    "de la République nomme cette personne Premier ministre. » Article 2 Le deuxième alinéa de l’article 49 de "
    "la Constitution est ainsi modifié : 1° Après la première phrase, est insérée une phrase ainsi rédigée : "
    "« Sauf dans le cas prévu à l’alinéa suivant, cette motion désigne la personne appelée à exercer les "
    "fonctions de Premier ministre en cas d’adoption. »"
)
CORSE = (  # PRJLANR5L17B3423
    "PROJET DE LOI CONSTITUTIONNELLE REJETÉ PAR LE SÉNAT EN PREMIÈRE LECTURE – 1 – Article unique Après "
    "l’article 72\u20114 de la Constitution, il est inséré un article 72\u20115 ainsi rédigé : « Art. 72\u20115. – La "
    "Corse est dotée d’un statut d’autonomie. « Une loi organique, adoptée après consultation de l’Assemblée de "
    "Corse, définit les conditions dans lesquelles l’article 73 s’applique. »"
)
OUTRE_MER = (  # ppl26-002 (Sénat) : « La Constitution est ainsi modifiée » puis « L'article 73 »
    "PROPOSITION DE LOI CONSTITUTIONNELLE visant à refonder le statut constitutionnel des outre-mer en "
    "substituant aux articles 73 et 74 un article 73 unique Article 1 er La Constitution est ainsi modifiée : "
    "1° L’article 73 est ainsi rédigé : « Art. 73. – Les collectivités d’outre-mer régies par le présent "
    "article… » ; 2° L’article 74 est abrogé. Les thèmes associés à ce texte Outre-mer article 12 du pied de page"
)
CHARTE = (  # PIONANR5L15B0498
    "PROPOSITION DE LOI CONSTITUTIONNELLE Article unique Après l’article 2 de la Charte de l’environnement, il "
    "est inséré un article 2-1 ainsi rédigé : « Art. 2-1. – Toute personne a le devoir… »"
)
CESE = "PROPOSITION DE LOI CONSTITUTIONNELLE Article unique Le titre XI de la Constitution est abrogé."
RIC = (  # PIONANR5L17B2081 : renvoi aux articles du texte lui-même
    "PROPOSITION DE LOI CONSTITUTIONNELLE Article 1 er I. - L’article 89 de la Constitution est ainsi modifié : "
    "1° À la fin du premier alinéa, les mots : « sur la proposition du Premier ministre » sont supprimés. "
    "Article 3 I. - Après l’article 72-1 de la Constitution, il est inséré un article 72-1-1 ainsi rédigé : "
    "« Art. 72-1-1. – … » II. - Les présentes dispositions entrent en vigueur le premier jour du mois suivant "
    "l’adoption de la loi organique mentionnée aux articles 1, 2 et 3."
)
NOUVELLE_CALEDONIE = (  # PRJLSNR5S479B0023 : article d'une loi organique
    "PROJET DE LOI CONSTITUTIONNELLE Article 1 er Le titre XIII de la Constitution est ainsi modifié. "
    "Article 2 Jusqu’à l’entrée en vigueur de la loi organique, l’article 218 de la loi organique n° 99-209 "
    "du 19 mars 1999 demeure applicable, selon les modalités définies aux articles 218-1, 218-2 et au I de "
    "l’article 219 de celle-ci et au II de l’article 189 de la même loi organique. Article 3 La présente loi "
    "entre en vigueur dans les conditions prévues à l’article 1 er , à compter de sa publication. Article 4 "
    "Ces dispositions ne peuvent être révisées que selon les procédures prévues à l’article 11 et aux deux "
    "premiers alinéas de l’article 89 de la Constitution."
)
ORGANIQUE_MAL_SAISIE = (  # PIONANR5L16B0377 : intitulé « ORGANIQUE » au-dessus d'un texte constitutionnel
    "PROPOSITION DE LOI CONSTITUTIONNELLE Exposé : cet article unique inscrit ce délai. proposition de loi "
    "ORGANIQUE Article unique L’article 37 de la Constitution est complété par un alinéa ainsi rédigé : « Le "
    "Gouvernement procède à la publication… » ( [1] ) Rapport sur l’article 21 de la Constitution, 2023."
)


@pytest.mark.parametrize(
    ("texte", "articles", "autres"),
    [
        (MOTION_CONSTRUCTIVE, ["8", "49"], []),
        (CORSE, ["72-4", "72-5"], []),
        (OUTRE_MER, ["73", "74"], []),
        (CHARTE, [], ["Charte de l'environnement"]),
        (CESE, [], ["titre XI"]),
        (RIC, ["72-1", "72-1-1", "89"], []),
        (NOUVELLE_CALEDONIE, ["11", "89"], ["titre XIII"]),
        (ORGANIQUE_MAL_SAISIE, ["37"], []),
        (
            "PROPOSITION DE LOI CONSTITUTIONNELLE Article unique L’article premier de la Constitution est complété.",
            ["1er"],
            [],
        ),
    ],
)
def test_articles_modifies(texte, articles, autres):
    lu = r.articles_modifies(r.dispositif(texte))
    assert (lu["articles"], lu["autres"]) == (articles, autres)


def test_dispositif():
    # l'exposé des motifs n'est pas lu ; notes et pied de page coupés
    assert r.dispositif(MOTION_CONSTRUCTIVE).startswith("Article 1 er Le premier alinéa")
    assert "pied de page" not in r.dispositif(OUTRE_MER)
    assert r.dispositif(ORGANIQUE_MAL_SAISIE).endswith("publication… »")
    # page publiée sans le texte (PIONANR5L15B1362)
    assert (
        r.dispositif("PROPOSITION DE LOI CONSTITUTIONNELLE visant à garantir les revenus des retraités") == ""
    )
    assert r.texte_page("<p>A<script>var x = 1;</script> &amp; <b>B</b></p>") == "A & B"


def _dossier_an(uid, texte, senat=""):
    return {
        "uid": uid,
        "legislature": "17",
        "procedureParlementaire": {"code": "7"},
        "titreDossier": {"titre": "Titre", "senatChemin": senat},
        "actesLegislatifs": {
            "acteLegislatif": [
                {
                    "codeActe": "AN1",
                    "actesLegislatifs": {"acteLegislatif": {"codeActe": "AN1-DEPOT", "texteAssocie": texte}},
                }
            ]
        },
    }


def test_texte_initial():
    assert r.texte_initial(_dossier_an("D1", "PIONANR5L17B3395")) == (
        "PIONANR5L17B3395",
        "https://www.assemblee-nationale.fr/dyn/docs/PIONANR5L17B3395.raw",
    )
    senat = _dossier_an("D2", "PIONSNR5S499B0002", "http://www.senat.fr/dossier-legislatif/ppl26-002.html")
    assert r.texte_initial(senat) == ("PIONSNR5S499B0002", "https://www.senat.fr/leg/ppl26-002.html")
    assert r.texte_initial(_dossier_an("D3", "PIONSNR5S499B0002")) is None
    assert r.texte_initial({"uid": "D4"}) is None


def test_collecte_et_transformation_des_textes(brut):
    url = "https://www.assemblee-nationale.fr/dyn/docs/PIONANR5L17B3395.raw"
    brut(Source.AN_DOSSIERS, "D1", {"dossierParlementaire": _dossier_an("D1", "PIONANR5L17B3395")})
    autre = _dossier_an("D9", "PIONANR5L17B0001") | {"procedureParlementaire": {"code": "1"}}
    brut(Source.AN_DOSSIERS, "D9", {"dossierParlementaire": autre})  # loi ordinaire : pas lue
    assert textes_revision_a_lire() == [("PIONANR5L17B3395", url, "D1")]

    pages = {url: f"<html><body><p>{MOTION_CONSTRUCTIVE}</p></body></html>"}
    lecteur = site_cc.Lecteur(obtenir=pages.get, dormir=lambda s: None)
    collecte = collecter_textes_revision(lecteur)
    assert collecte.statut == Collecte.Statut.OK
    assert textes_revision_a_lire() == []  # lu une seule fois
    garde = EnregistrementBrut.objects.get(source=Source.TEXTES_REVISION)
    assert (garde.identifiant_source, garde.contenu["dossier"]) == ("PIONANR5L17B3395", "D1")

    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    dossier = DossierLegislatif.objects.create(
        uid="D1", titre="Motion de censure constructive", procedure_code="7", procedure_libelle="x",
        legislature=leg, identifiant_source="D1", enregistrement_brut=garde, date_verification=garde.derniere_collecte.date_collecte,
    )  # fmt: skip
    tr = Transformation()
    tr.dos = {"D1": dossier}
    tr.textes_revision()
    t = TexteRevision.objects.get()
    assert (t.dossier, t.articles, t.autres, t.dispositif_lu, t.url_source) == (
        dossier,
        ["8", "49"],
        [],
        True,
        url,
    )


def test_collecte_des_textes_page_illisible(brut):
    """Page sans intitulé (site changé) : rien n'est gardé, la collecte est en échec, le texte sera redemandé."""
    url = "https://www.assemblee-nationale.fr/dyn/docs/PIONANR5L17B3395.raw"
    brut(Source.AN_DOSSIERS, "D1", {"dossierParlementaire": _dossier_an("D1", "PIONANR5L17B3395")})
    lecteur = site_cc.Lecteur(obtenir={url: "<p>Page en maintenance</p>"}.get, dormir=lambda s: None)
    collecte = collecter_textes_revision(lecteur)
    assert collecte.statut == Collecte.Statut.ECHEC
    assert url in collecte.message
    assert textes_revision_a_lire() != []


def test_collecte_des_textes_page_absente(brut):
    """Texte jamais mis en ligne (404) : noté et redemandé, sans échec (pas d'alerte chaque nuit)."""
    import requests

    brut(Source.AN_DOSSIERS, "D1", {"dossierParlementaire": _dossier_an("D1", "PIONANR5L15B0551")})

    def absent(url):
        reponse = requests.Response()
        reponse.status_code = 404
        raise requests.HTTPError(response=reponse)

    collecte = collecter_textes_revision(site_cc.Lecteur(obtenir=absent, dormir=lambda s: None))
    assert collecte.statut == Collecte.Statut.OK
    assert "pages absentes (404)" in collecte.message
    assert textes_revision_a_lire() != []
