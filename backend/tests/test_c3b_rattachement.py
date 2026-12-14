# ruff: noqa: E501  (extraits de décisions cités en entier)
"""C3b : loi de chaque article censuré et lois anciennes citées par leur seule date (14/11/2026)."""

import datetime as dt
from types import SimpleNamespace

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import lois_anciennes, qpc
from donnees.models import Loi
from donnees.transformation import Transformation
from donnees.transformation.outils import Rapport

SENAT = {"2014-08-15": ["2014-896"], "2011-08-10": ["2011-939"]}


def _texte(saisine, dispositif=""):
    return (
        f"Cette question est relative à la conformité aux droits et libertés que la Constitution garantit {saisine}. "
        f"LE CONSEIL CONSTITUTIONNEL DÉCIDE : {dispositif} Délibéré par le Conseil"
    )


def test_chaque_article_avec_sa_loi():
    """2017-694 : la loi de 2014 a modifié l'article 362, non le 365-1 censuré."""
    t = _texte(
        "de l'article 362 du code de procédure pénale, dans sa rédaction résultant de la loi du 15 août 2014 "
        "mentionnée ci-dessus, et de l'article 365-1 du même code, dans sa rédaction issue de la loi du 10 août 2011 "
        "mentionnée ci-dessus"
    )
    assert qpc.lois_par_article(t, SENAT) == {"362": {"2014-896"}, "365-1": {"2011-939"}}


def test_meme_loi_meme_redaction_et_liste_d_articles():
    t = _texte(
        "du quatrième alinéa de l'article L. 2232-12 du code du travail, dans sa rédaction résultant de la loi "
        "n° 2016-1088 du 8 août 2016 relative au travail, de l'article L. 514-3-1 du code rural, dans sa rédaction "
        "résultant de la même loi, des articles 707, 723-1 et 723-7 du code de procédure pénale, dans leur rédaction "
        "résultant de la loi n° 2019-222 du 23 mars 2019, et de l'article 728-22 du même code, dans la même rédaction"
    )
    assert qpc.lois_par_article(t, {}) == {
        "L2232-12": {"2016-1088"},
        "L514-3-1": {"2016-1088"},
        "707": {"2019-222"},
        "723-1": {"2019-222"},
        "723-7": {"2019-222"},
        "728-22": {"2019-222"},
    }


def test_loi_du_titre_ecartee_lois_enumerees_gardees():
    titre = "loi n° 91-1407 du 31 décembre 1991 modifiant et complétant les dispositions du code rural et de la loi n° 90-85 du 23 janvier 1990"
    assert "90-85" not in qpc.lois_de_la_redaction(titre)
    deux = "loi n° 2010-729 du 30 juin 2010 et de la loi du 21 décembre 2012 relative à la sécurité"
    assert qpc.lois_de_la_redaction(deux) == deux


def test_dispositif_prioritaire_et_mots_ignores():
    """2017-691 : le dispositif donne la loi de la rédaction ; un article cité entre guillemets n'est pas censuré."""
    t = _texte(
        "de l'article L. 228-2 du code de la sécurité intérieure et de la loi n° 55-385 du 3 avril 1955",
        "Article 1er. - Sont contraires à la Constitution : - les mots « sur le fondement de l'article L. 521-2 "
        "du code de justice administrative » figurant à l'article L. 228-2 du code de la sécurité intérieure, "
        "dans sa rédaction issue de la loi n° 2017-1510 du 30 octobre 2017 renforçant la sécurité intérieure. "
        "Article 2. - L'article 6 du même code, dans sa rédaction résultant de la loi n° 2015-1501 du "
        "20 novembre 2015, est conforme à la Constitution.",
    )
    assert qpc.lois_du_dispositif(t, {}) == {"L228-2": {"2017-1510"}}
    assert [a.numero for a in qpc.articles_dispositif(t)] == ["L228-2"]


def test_numero_d_article_du_cgi_et_redaction_non_tronquee():
    """2020-868 : « 150 VI » (et non « 150 V ») ; la seconde loi citée n'est plus coupée à 160 caractères."""
    t = _texte(
        "de l'article 150 UA du code général des impôts, dans sa rédaction résultant de la loi n° 2005-1720 du "
        "30 décembre 2005 de finances rectificative pour 2005, et de l'article 150 VI du même code, dans sa "
        "rédaction résultant de la loi n° 2013-1278 du 29 décembre 2013 de finances pour 2014",
        "Article 1er. - Le paragraphe II de l'article 150 VI du code général des impôts est contraire à la Constitution.",
    )
    assert [a.numero for a in qpc.articles_dispositif(t)] == ["150 VI"]
    assert qpc.lois_citees(t, {}) == {"2005-1720", "2013-1278"}
    assert qpc.lois_par_article(t, {})["150VI"] == {"2013-1278"}


def test_fichier_des_lois_anciennes():
    lignes = lois_anciennes.par_date()
    assert len(lignes) == 6 and all(len(x) == 1 for x in lignes.values())
    assert lignes["1881-07-29"][0]["cid_legifrance"] == "JORFTEXT000000877119"
    assert {j for j, x in lignes.items() if not x[0]["cid_legifrance"]} == {
        "1873-02-12",
        "1941-04-30",
        "1941-06-23",
    }
    assert (
        lois_anciennes.objet("Loi du 29 juillet 1881 sur la liberté de la presse")
        == "sur la liberté de la presse"
    )


def _transformation():
    t = object.__new__(Transformation)
    t.rapport, t.lois_par_numero, t.legs = Rapport(), {}, {}
    t.lois_anciennes = lois_anciennes.par_date()
    d = SimpleNamespace(
        numero="2014-426", identifiant_source="CONSTEXT9", url_cc="https://exemple.org/2014-426"
    )
    return t, d


def test_loi_ancienne_par_identifiant_ou_par_date(db):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.CONSTIT, identifiant_source="CONSTEXT9", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip
    t, d = _transformation()
    presse = t._loi_ancienne(
        "1881-07-29", d, brut, "de la loi du 29 juillet 1881 sur la liberté de la presse"
    )
    assert presse.cid_legifrance == "JORFTEXT000000877119" and presse.cle_date is None and presse.hors_periode
    vichy = t._loi_ancienne("1941-06-23", d, brut, "")
    assert vichy.cid_legifrance is None and vichy.cle_date == dt.date(1941, 6, 23)
    assert vichy.url_source == d.url_cc and vichy.epoque == Loi.Epoque.AVANT_1959
    # une seconde citation retrouve la même loi
    assert t._loi_ancienne("1941-06-23", d, brut, "") == vichy and Loi.objects.count() == 2
    # date absente du fichier : alerte ; après 1959, une date seule reste ambiguë
    assert t._loi_ancienne("1900-01-01", d, brut, "") is None and len(t.rapport.alertes) == 1
    assert t._loi_ancienne("1963-07-31", d, brut, "") is None and len(t.rapport.alertes) == 1
