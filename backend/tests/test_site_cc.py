# ruff: noqa: E501  (pages simulées)
"""Site du Conseil constitutionnel : plan du site, pages de décisions absentes de CONSTIT (décision du
porteur du 12/11/2026 ; collecte/site_cc.py, donnees/site_cc.py). Aucun accès réseau : le site est simulé."""

import datetime as dt

import pytest

from collecte import service, site_cc
from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import site_cc as lecture
from donnees.models import Censure, Correction, DecisionCC, Legislature, Loi
from donnees.transformation import Transformation

NS = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
INDEX = f"<sitemapindex {NS}><sitemap><loc>{site_cc.PLAN}?page=1</loc></sitemap></sitemapindex>"
URL_QPC = f"{site_cc.SITE_CC}/decision/2017/2017663QPC.htm"
URL_DC = f"{site_cc.SITE_CC}/decision/2022/2022847DC.htm"
URL_CONNUE = f"{site_cc.SITE_CC}/decision/2017/2017627QPC.htm"
PLAN_1 = (
    f"<urlset {NS}><url><loc>{URL_QPC}</loc></url><url><loc>{URL_DC}</loc></url>"
    f"<url><loc>{URL_CONNUE}</loc></url><url><loc>{site_cc.SITE_CC}/decision/2009/2009599DC.htm</loc></url>"
    "</urlset>"
)


def page(numero, nature, date, solution, titre, texte, ecli):
    """Page de décision réduite à la structure relevée sur le site le 12/11/2026."""
    return (
        '<aside><div class="field field--name-field-solution-normalisee"><p>Conformité</p></div></aside>'
        f'<h1 class="title">Décision n° {numero} {nature} du {date}</h1>'
        f'<div class="field field--name-field-titre-complet field__item"><p>{titre}</p></div>'
        f'<div class="field field--name-field-solution-normalisee field__item"><p>{solution}</p></div>'
        '<div class="clearfix text-formatted field field--name-field-contenu-original field__item">'
        f"{texte}<p>ECLI&nbsp;: FR&nbsp;: CC&nbsp;: {ecli}</p></blockquote>\n</div>"
        '<div class="wrapper-abstrats" id="wrapper-abstrats"></div>'
    )


TEXTE_QPC = (
    "<p>LE CONSEIL CONSTITUTIONNEL A ÉTÉ SAISI le 19 juillet 2017 par le Conseil d'État.</p>"
    "<p>8. Ces dispositions méconnaissent le principe d'égalité devant les charges publiques. Par conséquent, "
    "les mots « par un nouvel agent » figurant à l'article 151 septies A du code général des impôts doivent "
    "être déclarés contraires à la Constitution.</p>"
    "<p>LE CONSEIL CONSTITUTIONNEL DÉCIDE :</p><p>Article 1er. - Les mots « par un nouvel agent » figurant au "
    "c du 1 du paragraphe V de l'article 151 septies A du code général des impôts sont contraires à la "
    "Constitution.</p>"
)
QPC = page(
    "2017-663",
    "QPC",
    "19 octobre 2017",
    "Non conformité totale",
    "Époux T. [Exonération]",
    TEXTE_QPC,
    "2017&nbsp;: 2017.663.QPC",
)
DC = page(
    "2022-847",
    "DC",
    "29 décembre 2022",
    "Non conformité partielle",
    "Loi de finances pour 2023",
    "<p>LE CONSEIL CONSTITUTIONNEL A ÉTÉ SAISI de la loi de finances pour 2023.</p>"
    "<p>LE CONSEIL CONSTITUTIONNEL DÉCIDE :</p>",
    "2022&nbsp;: 2022.847.DC",
)


def test_lire_une_page():
    p = lecture.lire(QPC)
    assert (p.numero, p.nature, p.date, p.solution) == (
        "2017-663",
        "QPC",
        "2017-10-19",
        "Non conformité totale",
    )
    assert p.ecli == "ECLI:FR:CC:2017:2017.663.QPC" and p.titre == "Époux T. [Exonération]"
    assert "151 septies A" in p.contenu and lecture.lire("<html>Page non trouvée</html>") is None
    assert lecture.nature_qualifiee("Loi organique relative…") == "DC03"
    assert lecture.nature_qualifiee("Loi de finances pour 2023") == "DC04"


def test_lire_titre_avec_espaces_insecables():
    """Titre de la page de la décision 2026-916 DC (relevé le 19/12/2026) : « Décision\u00a0n°\u00a0… »."""
    p = lecture.lire(QPC.replace("Décision n° ", "Décision\u00a0n°\u00a0"))
    assert p is not None and (p.numero, p.nature, p.date) == ("2017-663", "QPC", "2017-10-19")


def test_numeros_connus_decisions_jointes():
    assert site_cc.numeros_connus([("2017-627/628", "QPC")]) == {("QPC", "2017-627"), ("QPC", "2017-628")}


def _decision_constit():
    leg = Legislature.objects.create(numero=15, date_debut=dt.date(2017, 6, 21))
    c = Collecte.objects.create(source=Source.CONSTIT, url="https://x", nom_fichier="x", statut="ok")
    b = EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="X",
        empreinte="0" * 64,
        contenu={},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    DecisionCC.objects.create(
        ecli="E",
        numero="2017-627/628",
        nature="QPC",
        date=dt.date(2017, 4, 28),
        legislature=leg,
        solution_brute="Conformité",
        issue_principale="conformite",
        identifiant_source="X",
        enregistrement_brut=b,
        date_verification=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
    )


def test_collecte_des_pages_absentes(db):
    _decision_constit()
    pages = {site_cc.PLAN: INDEX, f"{site_cc.PLAN}?page=1": PLAN_1, URL_QPC: QPC, URL_DC: DC}
    attentes = []
    lecteur = site_cc.Lecteur(obtenir=lambda url: pages[url], dormir=attentes.append)
    (c,) = service.collecter_site_cc(Source.CC_DECISIONS, lecteur)
    assert c.statut == "ok" and "2 absentes de la base, 2 pages gardées ; 4 requêtes" in c.message
    assert sorted(
        EnregistrementBrut.objects.filter(source=Source.CC_DECISIONS).values_list(
            "identifiant_source", flat=True
        )
    ) == [URL_QPC, URL_DC]
    assert attentes and all(0 < a <= site_cc.INTERVALLE for a in attentes)
    # la nuit suivante : seulement le plan du site
    lecteur = site_cc.Lecteur(obtenir=lambda url: pages[url], dormir=lambda s: None)
    (c,) = service.collecter_site_cc(Source.CC_DECISIONS, lecteur)
    assert "0 absentes de la base" in c.message and lecteur.requetes == 2


def test_page_illisible_non_gardee(db):
    _decision_constit()
    pages = {site_cc.PLAN: PLAN_1, URL_QPC: "<html>Page non trouvée</html>", URL_DC: DC}
    (c,) = service.collecter_site_cc(
        Source.CC_DECISIONS, site_cc.Lecteur(obtenir=pages.get, dormir=lambda s: None)
    )
    assert c.statut == "echec" and URL_QPC in c.message
    assert EnregistrementBrut.objects.filter(source=Source.CC_DECISIONS).count() == 1


def test_plan_illisible_alerte_sans_bloquer_les_tables(db, monkeypatch):
    monkeypatch.setattr(site_cc, "TABLES_CONNUES", {})

    def panne(url):
        raise OSError("site injoignable")

    (c,) = service.collecter_site_cc(None, site_cc.Lecteur(obtenir=panne, dormir=lambda s: None))
    assert c.nom_fichier == "plan-du-site" and c.statut == "echec"


def _brut_site(url, html, i):
    c = Collecte.objects.create(
        source=Source.CC_DECISIONS, url=site_cc.PLAN, nom_fichier="decisions", statut="ok"
    )
    EnregistrementBrut.objects.create(
        source=Source.CC_DECISIONS,
        identifiant_source=url,
        empreinte=str(i) * 64,
        contenu={"url": url, "html": html},
        premiere_collecte=c,
        derniere_collecte=c,
    )


def test_transformation_decisions_du_site(db):
    Legislature.objects.create(numero=15, date_debut=dt.date(2017, 6, 21))
    Legislature.objects.create(numero=16, date_debut=dt.date(2022, 6, 22))
    _brut_site(URL_QPC, QPC, 1)
    brut = EnregistrementBrut.objects.get()
    loi = Loi.objects.create(
        numero="2022-1726",
        titre="Loi de finances pour 2023",
        date_promulgation=dt.date(2022, 12, 30),
        nature="ordinaire",
        identifiant_source="2022-1726",
        enregistrement_brut=brut,
        date_verification=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
    )
    _brut_site(URL_DC, DC, 2)
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.lois_par_numero = {loi.numero: loi}
    t.decisions()
    qpc, dc = DecisionCC.objects.order_by("date")
    assert (qpc.numero, qpc.issue_principale, qpc.date_saisine) == (
        "2017-663",
        "nc_totale",
        dt.date(2017, 7, 19),
    )
    assert qpc.enregistrement_brut.source == Source.CC_DECISIONS and qpc.url_cc == URL_QPC
    assert list(Censure.objects.values_list("decision__numero", "motif")) == [("2017-663", "fond")]
    assert (dc.nature_qualifiee, dc.loi) == ("DC04", loi)
    assert Correction.objects.get(identifiant="2022-847").valeur_retenue == "2022-1726"
    assert t.rapport.comptes["decisions_site_cc"] == 2


def test_constit_remplace_la_page_du_site(db):
    """Quand la DILA publie la décision, CONSTIT fait foi : la page du site n'est plus lue."""
    from tests.test_censures import DISPOSITIF, FOND, _xml

    Legislature.objects.create(numero=15, date_debut=dt.date(2017, 6, 21))
    c = Collecte.objects.create(source=Source.CONSTIT, url="https://x", nom_fichier="c", statut="ok")
    EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="CONSTEXT1",
        empreinte="1" * 64,
        contenu={"xml": _xml("QPC", "2017-663", "", "2017-10-19", FOND + DISPOSITIF)},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    _brut_site(URL_QPC, QPC, 2)
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.lois_par_numero = {}
    t.decisions()
    (d,) = DecisionCC.objects.all()
    assert d.enregistrement_brut.source == Source.CONSTIT
    assert t.rapport.comptes["decisions_site_cc_publiees_depuis_par_constit"] == 1


@pytest.mark.parametrize("url", [URL_QPC, URL_DC])
def test_decisions_du_plan(url):
    assert url in site_cc.decisions_du_plan([url, f"{site_cc.SITE_CC}/decision/2009/2009599DC.htm"]).values()


def test_decisions_du_plan_jointes():
    """Décision jointe : adresse « 20261230_1231QPC.htm », numéro « 2026-1230/1231 » (revue n° 11, I1)."""
    url = f"{site_cc.SITE_CC}/decision/2026/20261230_1231QPC.htm"
    assert site_cc.decisions_du_plan([url]) == {("QPC", "2026-1230/1231"): url}


def test_decision_jointe_connue_par_un_seul_numero():
    connues = site_cc.numeros_connus([("2017-627", "QPC")])
    assert site_cc.est_connue(("QPC", "2017-627/628"), connues)
    assert not site_cc.est_connue(("QPC", "2026-1230/1231"), connues)
    assert not site_cc.est_connue(("DC", "2017-627/628"), connues)


def test_lire_titre_decision_jointe():
    p = lecture.lire(QPC.replace("2017-663 QPC", "2026-1230/1231 QPC"))
    assert (p.numero, p.nature) == ("2026-1230/1231", "QPC")


def test_plan_du_site_limite_au_site_du_conseil():
    """S4 (audit du 14/12/2026) : une page du plan sur un autre hôte, ou en HTTP, n'est ni lue ni suivie."""
    autre = "https://ailleurs.example/sitemap.xml"
    index = (
        f"<sitemapindex {NS}><sitemap><loc>{site_cc.PLAN}?page=1</loc></sitemap>"
        f"<sitemap><loc>{autre}</loc></sitemap></sitemapindex>"
    )
    page = (
        f"<urlset {NS}><url><loc>{URL_QPC}</loc></url><url><loc>http://www.conseil-constitutionnel.fr/x</loc></url>"
        f"<url><loc>https://www.conseil-constitutionnel.fr.ailleurs.example/y</loc></url></urlset>"
    )
    lues = []

    def obtenir(url):
        lues.append(url)
        return index if url == site_cc.PLAN else page

    assert site_cc.plan_du_site(site_cc.Lecteur(obtenir=obtenir, dormir=lambda s: None)) == [URL_QPC]
    assert autre not in lues
