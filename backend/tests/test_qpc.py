# ruff: noqa: E501  (extraits de décisions cités en entier)
"""QPC : loi citée, date de saisine, articles du dispositif et rattachement (donnees/qpc.py)."""

import datetime as dt

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import qpc
from donnees.models import DecisionCC, DispositionCensuree, Legislature, Loi, LoiCiteeQPC, SaisineDC
from donnees.transformation import Transformation

# Construit sur le modèle de 2015-480 QPC (deux lois citées dans la saisine) et de 2011-174 QPC (mots censurés)
SAISINE = (
    "Le Conseil constitutionnel a été saisi le 3 juin 2015 par le Conseil d'État d'une question prioritaire de "
    "constitutionnalité. Cette question est relative à la conformité aux droits et libertés que la Constitution "
    "garantit de l'article L. 3213-2 du code de la santé publique, dans sa rédaction résultant de la loi "
    "n° 2010-729 du 30 juin 2010 et de la loi du 21 décembre 2012 relative à la sécurité. "
    "Au vu des textes suivants : la loi n° 2012-1442 du 21 décembre 2012 relative à la sécurité ; "
)
MOTIFS = (
    "1. Le Conseil constitutionnel est saisi de l'article L. 3213-2 du code de la santé publique. "
    "8. Par suite, les mots « ou, à défaut, par la notoriété publique » figurant à l'article L. 3213-2 sont "
    "contraires à la Constitution. "
    "9. L'article L. 3213-21 méconnaît le droit au recours. Il est donc contraire à la Constitution. "
)
DISPOSITIF = (
    "LE CONSEIL CONSTITUTIONNEL DÉCIDE : Article 1er.- Les mots « ou, à défaut, par la notoriété publique » "
    "figurant à l'article L. 3213-2 du code de la santé publique sont contraires à la Constitution. "
    "Article 2.- L'article L. 3213-21 du même code est contraire à la Constitution. "
    "Article 3.- Cette décision sera publiée au Journal officiel. Délibéré par le Conseil"
)
TEXTE = SAISINE + MOTIFS + DISPOSITIF


def test_lois_citees_redaction_et_date():
    par_date = {"2012-12-21": ["2012-1442"], "2010-06-30": ["2010-729"]}
    assert qpc.lois_citees(TEXTE, par_date) == {"2010-729", "2012-1442"}
    # date ambiguë sans visa : « loi du … » ; écartée quand une autre loi est citée par son numéro (règle de
    # l'exploration : une loi citée par sa date et par son numéro ne compte qu'une fois)
    sans_visa = TEXTE.replace("Au vu des textes suivants : la loi n° 2012-1442", "Au vu")
    assert qpc.lois_citees(sans_visa, {}) == {"2010-729"}
    assert qpc.lois_citees(sans_visa.replace("loi n° 2010-729 du 30 juin 2010 et de la ", ""), {}) == {
        "loi du 2012-12-21"
    }
    assert qpc.cite_numero(TEXTE, "2010-729") and not qpc.cite_numero(TEXTE, "2012-1442")


def test_numero_canonique_et_saisine():
    assert qpc.num("1985", "677") == "85-677" and qpc.num("2009", "1437") == "2009-1437"
    assert qpc.date_saisine(TEXTE) == "2015-06-03"
    assert not qpc.changement_circonstances("sauf changement des circonstances")
    assert qpc.changement_circonstances("constitue un changement des circonstances justifiant le réexamen")


def test_articles_du_dispositif():
    arts = qpc.articles_dispositif(TEXTE)
    assert [(a.code, a.numero, a.mots) for a in arts] == [
        ("code de la santé publique", "L3213-2", ["ou, à défaut, par la notoriété publique"]),
        ("code de la santé publique", "L3213-21", []),
    ]
    assert arts[0].libelle == "article L3213-2 du code de la santé publique"


def test_rang_censure():
    segments = [
        (1, "les mots figurant à l'article L. 3213-2 sont contraires"),
        (2, "L'article L. 3213-21 est"),
    ]
    arts = qpc.articles_dispositif(TEXTE)
    assert [qpc.rang_censure(a, segments) for a in arts] == [1, 2]
    # article cité nulle part : première censure au fond
    assert qpc.rang_censure(qpc.ArticleCensure(None, "L9999-1"), segments) == 1
    assert qpc.rang_censure(arts[0], []) is None


def _brut(c, source, ident, contenu):
    return EnregistrementBrut.objects.create(
        source=source,
        identifiant_source=ident,
        empreinte=ident.ljust(64, "0")[:64],
        contenu=contenu,
        premiere_collecte=c,
        derniere_collecte=c,
    )


def test_transformation_rattache_les_qpc(db):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    xml = (
        "<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>CONSTEXT1</ID><NATURE>QPC</NATURE></META_COMMUN>"
        "<META_SPEC><META_JURI><NUMERO>2015-480</NUMERO><DATE_DEC>2015-09-17</DATE_DEC>"
        "<SOLUTION>Non conformité partielle</SOLUTION><ECLI>ECLI:FR:CC:2015:2015.480.QPC</ECLI>"
        "</META_JURI></META_SPEC></META>"
        f"<TEXTE><BLOC_TEXTUEL><CONTENU><p>{TEXTE}</p></CONTENU></BLOC_TEXTUEL></TEXTE></TEXTE_JURI_CONSTIT>"
    )
    _brut(c, Source.CONSTIT, "CONSTEXT1", {"xml": xml})
    for numero, date, titre in (
        ("2010-729", "30/06/2010", "projet de loi relatif à la santé"),
        ("2012-1442", "21/12/2012", "projet de loi relatif à la sécurité"),
    ):
        senat = {"Date de promulgation": date, "Titre": titre}
        if numero == "2012-1442":
            senat |= {"Décision du CC": "partiellement conforme", "Date de la décision": "13/12/2012"}
        _brut(c, Source.SENAT_PROMULGUEES, numero, senat)
    # décision DC hors des législatures connues (date fictive) : ne sert qu'aux lois déférées (C3a, C3b)
    dc = (
        "<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>CONSTEXT2</ID><NATURE>DC</NATURE></META_COMMUN>"
        "<META_SPEC><META_JURI><NUMERO>98-400</NUMERO><DATE_DEC>1998-05-20</DATE_DEC>"
        "<SOLUTION>Conformité</SOLUTION><ECLI>ECLI:FR:CC:1998:98.400.DC</ECLI></META_JURI>"
        '<META_JURI_CONSTIT><LOI_DEF num="2010-729" date="2010-06-30">Loi relative à la santé</LOI_DEF>'
        "</META_JURI_CONSTIT></META_SPEC></META><TEXTE/></TEXTE_JURI_CONSTIT>"
    )
    _brut(c, Source.CONSTIT, "CONSTEXT2", {"xml": dc})
    Legislature.objects.create(numero=14, date_debut=dt.date(2012, 6, 20))
    Legislature.objects.create(numero=15, date_debut=dt.date(2017, 6, 21))
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.dos, t.dossiers_json = {}, {}
    t.lois()
    t.decisions()

    d = DecisionCC.objects.get(nature="QPC")
    assert d.date_saisine == dt.date(2015, 6, 3) and not d.changement_circonstances
    lignes = (
        DispositionCensuree.objects.all()
    )  # tri en Python : la collation de PostgreSQL ignore les espaces
    assert sorted(
        lignes.values_list("article", "censure__rang", "loi_origine__numero", "mode_rattachement")
    ) == [
        ("article L3213-2 du code de la santé publique", 1, "2010-729", "decision_numero"),
        ("article L3213-2 du code de la santé publique", 1, "2012-1442", "decision_date"),
        ("article L3213-21 du code de la santé publique", 2, "2010-729", "decision_numero"),
        ("article L3213-21 du code de la santé publique", 2, "2012-1442", "decision_date"),
    ]
    assert lignes.filter(censure__rang=1).first().mots == "ou, à défaut, par la notoriété publique"
    # lois absentes de l'AN et de DOLE, antérieures à la 15e : créées depuis la liste du Sénat
    loi = Loi.objects.get(numero="2012-1442")
    assert loi.presente_senat and not loi.hors_periode and loi.titre.startswith("projet de loi")
    assert t.rapport.comptes["lois_ajoutees_par_les_qpc"] == 2 and t.rapport.comptes["qpc_loi_citee"] == 1
    # C3a : lois citées par la QPC (numéro, date) ; C3b : lois déférées selon CONSTIT (même hors des
    # législatures connues) et selon le Sénat (14/11/2026)
    assert sorted(LoiCiteeQPC.objects.values_list("loi__numero", "mode")) == [
        ("2010-729", "decision_numero"),
        ("2012-1442", "decision_date"),
    ]
    assert sorted(SaisineDC.objects.values_list("loi__numero", "origine", "decision", "solution")) == [
        ("2010-729", "constit", "98-400", "Conformité"),
        ("2012-1442", "senat", "", "partiellement conforme"),
    ]
    assert DecisionCC.objects.filter(nature="DC").count() == 0


# Dispositifs réels réduits (2025-1136 QPC et 2026-1190 QPC), décision du porteur du 13/11/2026
DATE_A_DATE = (
    "LE CONSEIL CONSTITUTIONNEL DÉCIDE : Article 1er. - Le mot « interrogées » figurant au premier alinéa de "
    "l'article 114 du code de procédure pénale était contraire à la Constitution jusqu'au 28 février 2022. "
    "Article 2. - Le mot « interrogées » figurant au premier alinéa de l'article 114 du code de procédure pénale, "
    "dans la même rédaction, est conforme à la Constitution à compter du 1er mars 2022. Article 3. - La "
    "déclaration d'inconstitutionnalité de l'article 1er prend effet dans les conditions fixées aux paragraphes "
    "19 et 20 de cette décision. Article 4. - Cette décision sera publiée au Journal officiel."
)
AUTRE_CONFORME = (
    "Article 3. - Le troisième alinéa de l'article 96 du code de procédure pénale, dans sa rédaction résultant "
    "de la loi n° 2016-731 du 3 juin 2016, est conforme à la Constitution. "
)


def test_date_a_date_totale_si_seule_la_meme_disposition_est_conforme_sur_l_autre_periode():
    assert not qpc.date_a_date_partielle(DATE_A_DATE)
    avant = DATE_A_DATE.replace("à compter du 1er mars 2022", "avant le 3 mars 2005")
    assert not qpc.date_a_date_partielle(avant)


def test_date_a_date_partielle_si_une_autre_disposition_est_conforme():
    assert qpc.date_a_date_partielle(
        DATE_A_DATE.replace("Article 3. - La", AUTRE_CONFORME + "Article 4. - La")
    )


def test_date_a_date_motifs_ignores():
    """Une conformité dans les motifs, avant le dispositif, ne compte pas."""
    assert not qpc.date_a_date_partielle("8. L'article 96 est conforme à la Constitution. " + DATE_A_DATE)
