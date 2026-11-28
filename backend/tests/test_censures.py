# ruff: noqa: E501  (extraits de décisions cités en entier)
"""Repérage des censures (donnees/censures.py), sur des extraits réels de décisions du Conseil constitutionnel."""

import datetime as dt

import pytest
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.censures import REGLES_VERSION, censures
from donnees.models import Censure, DecisionCC, DispositionCensuree, Legislature
from donnees.transformation import Transformation

DISPOSITIF = " LE CONSEIL CONSTITUTIONNEL DÉCIDE : Article 1er. - Sont contraires à la Constitution les articles 12 et 22."

# 2025-878 DC, paragraphes 158 à 163
CAVALIER = (
    "158. L'article 12 prévoit la mise en place d'un numéro téléphonique national. 159. Introduites en première "
    "lecture, ces dispositions ne présentent pas de lien, même indirect, avec celles de l'article 7 de la proposition "
    "de loi initiale. 163. Sans que le Conseil constitutionnel ne préjuge de la conformité du contenu de ces "
    "dispositions aux autres exigences constitutionnelles, il y a lieu de constater qu'elles ont été adoptées selon "
    "une procédure contraire à la Constitution. "
)
# 2022-845 DC, paragraphe 84
FINANCIER = (
    "84. L'article 45 vise à préciser certaines dispositions transitoires. Ces dispositions n'ont pas d'effet ou ont "
    "un effet trop indirect sur les dépenses des régimes obligatoires de base. Dès lors, elles ne trouvent pas leur "
    "place dans une loi de financement de la sécurité sociale. Elles sont donc contraires à la Constitution. "
)
FOND = (
    "28. Le législateur a donc permis de fixer des règles qui relèvent de la loi et, par conséquent, a méconnu "
    "l'étendue de sa compétence. Dès lors, les mots « et le respect des engagements » figurant à l'article 44 sont "
    "contraires à la Constitution. "
)
CONSEQUENCE = "29. Il en va de même, par voie de conséquence, des mots « homologuée » qui en sont inséparables, qui sont contraires à la Constitution. "
GRIEF_ECARTE = (
    "10. Le grief tiré de ce que cet article a été adopté selon une procédure contraire à la Constitution doit être "
    "écarté. "
)
GRIEF = "5. Les requérants soutiennent que l'article 3 aurait été adopté selon une procédure contraire à la Constitution. "
PRINCIPE = "3. Il appartient au Conseil constitutionnel de déclarer contraires à la Constitution les dispositions adoptées en méconnaissance de cette règle. "


@pytest.mark.parametrize(
    ("texte", "motifs"),
    [
        (CAVALIER, ["cavalier"]),
        (FINANCIER, ["cavalier financier"]),
        (FOND, ["fond"]),
        (FOND + CONSEQUENCE, ["fond", "fond"]),
        (GRIEF_ECARTE, []),
        (GRIEF, []),
        (PRINCIPE, []),
        (GRIEF + CAVALIER, ["cavalier"]),
    ],
)
def test_motifs(texte, motifs):
    assert [c.motif for c in censures(texte + DISPOSITIF)] == motifs


# Règles du 11/11/2026 (docs/sources/censures_reperage.md) : extraits réels qui ne sont pas des censures
NEGATION = "Cette différence de traitement est en rapport direct avec l'objet de la loi. Elle n'entraîne donc pas de rupture d'égalité contraire à la Constitution. "  # 2016-739 DC
AUCUNE = "7. Considérant qu'aucune de ces dispositions n'est contraire à la Constitution ; "  # 2010-610 DC
GRIEF_ESTIMENT = "70. Ils estiment également contraire à la Constitution le taux de 8 %. "  # 2019-796 DC
DEMANDE = "qu'en conséquence, il demande au Conseil constitutionnel de déclarer contraires à la Constitution les articles L. 3213-1 et L. 3213-4 ; "  # 2011-133 QPC
RAPPEL_DONC = "que le Conseil constitutionnel a donc déclaré les dispositions de l'article 100 de la loi de finances pour 2014 contraires à la Constitution ; "  # 2015-726 DC
CITATION = "« … ou tendant à autoriser la ratification d'un traité qui, sans être contraire à la Constitution, aurait des incidences » ; "  # 2013-681 DC
# Doublons : la phrase qui suit un cavalier ou un récapitulatif bref redit la censure précédente
CAVALIER_PUIS_REDITE = (
    "50. Introduites en première lecture, ces dispositions ne présentent pas de lien, même indirect, avec les "
    "dispositions qui figuraient dans le projet de loi. Elles ont donc été adoptées selon une procédure contraire à la "
    "Constitution. Par conséquent, sans qu'il soit besoin d'examiner le grief soulevé par les sénateurs, l'article 30 "
    "de la loi déférée est contraire à la Constitution. "
)  # 2016-741 DC
RECAPITULATIF = (
    "que, dès lors, les dispositions des e et h du 5° du E du paragraphe I de l'article 9 doivent être déclarées "
    "contraires à la Constitution ; 52. Considérant qu'il résulte de ce qui précède que les e et h du 5° du E du "
    "paragraphe I doivent être déclarés contraires à la Constitution ; "
)  # 2012-662 DC
# Vraie censure malgré un conditionnel dans la phrase, loin de la conclusion (2025-875 DC)
LOISIBLE = (
    "le législateur a privé de garanties légales les exigences constitutionnelles découlant du onzième alinéa du "
    "Préambule de la Constitution de 1946. 43. Dès lors, s'il serait loisible au législateur d'instituer un dispositif "
    "visant à inciter les patients à honorer les rendez-vous médicaux, et sans qu'il soit besoin de se prononcer sur "
    "les autres griefs, l'article 52 est contraire à la Constitution. "
)


@pytest.mark.parametrize("texte", [NEGATION, AUCUNE, GRIEF_ESTIMENT, DEMANDE, RAPPEL_DONC, CITATION])
def test_pas_une_censure(texte):
    assert censures(texte + DISPOSITIF) == []


def test_doublons():
    assert [c.motif for c in censures(CAVALIER_PUIS_REDITE + DISPOSITIF)] == ["cavalier"]
    assert len(censures(RECAPITULATIF + DISPOSITIF)) == 1


def test_censure_avec_conditionnel_eloigne():
    assert [c.motif for c in censures(LOISIBLE + DISPOSITIF)] == ["fond"]


def test_par_consequence():
    lues = censures(FOND + CONSEQUENCE + DISPOSITIF)
    assert [c.par_consequence for c in lues] == [False, True]


def test_dispositif_ignore():
    """Le dispositif répète « contraires à la Constitution » : ce n'est pas une censure de plus."""
    assert len(censures(CAVALIER + DISPOSITIF)) == 1


def _xml(nature, numero, nq, jour, contenu):
    return (
        f"<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>CONSTEXT{numero}</ID><NATURE>{nature}</NATURE></META_COMMUN>"
        f"<META_SPEC><META_JURI><NUMERO>{numero}</NUMERO><DATE_DEC>{jour}</DATE_DEC>"
        f"<SOLUTION>Non conformité partielle</SOLUTION><ECLI>ECLI:FR:CC:{numero}.{nature}</ECLI>"
        f"<NATURE_QUALIFIEE>{nq}</NATURE_QUALIFIEE></META_JURI></META_SPEC></META>"
        f"<TEXTE><BLOC_TEXTUEL><CONTENU><p>{contenu}</p></CONTENU></BLOC_TEXTUEL></TEXTE></TEXTE_JURI_CONSTIT>"
    )


def test_transformation_charge_qpc_et_censures(db):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    for i, (nature, numero, nq, jour, contenu) in enumerate(
        [
            ("DC", "2025-878", "DC04", "2025-04-24", CAVALIER + DISPOSITIF),
            ("QPC", "2020-1", "", "2020-05-15", FOND + CONSEQUENCE + DISPOSITIF),
            ("QPC", "2009-1", "", "2009-12-30", FOND + DISPOSITIF),  # avant 2010 : hors période
        ]
    ):
        EnregistrementBrut.objects.create(
            source=Source.CONSTIT,
            identifiant_source=f"CONSTEXT{i}",
            empreinte=str(i) * 64,
            contenu={"xml": _xml(nature, numero, nq, jour, contenu)},
            premiere_collecte=c,
            derniere_collecte=c,
        )
    Legislature.objects.create(numero=13, date_debut=dt.date(2007, 6, 20))
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.lois_par_numero = {}
    t.decisions()
    assert sorted(DecisionCC.objects.values_list("numero", "nature")) == [
        ("2020-1", "QPC"),
        ("2025-878", "DC"),
    ]
    assert DecisionCC.objects.get(nature="QPC").nature_qualifiee == ""
    assert sorted(Censure.objects.values_list("decision__numero", "rang", "motif", "par_consequence")) == [
        ("2020-1", 1, "fond", False),
        ("2020-1", 2, "fond", True),
        ("2025-878", 1, "cavalier", False),
    ]
    assert t.rapport.comptes["decisions_qpc"] == 1 and t.rapport.comptes["censures_fond"] == 2
    # C5 : article 12 retenu (au dispositif), loi déférée introuvable dans ce test : non rattaché
    dc = DispositionCensuree.objects.filter(censure__decision__nature="DC")
    assert list(dc.values_list("article", "au_dispositif", "mode_rattachement")) == [
        ("12", True, "non_rattache")
    ]
    # QPC : articles du dispositif, sans loi citée : non rattachés (tests/test_qpc.py pour le rattachement)
    qpc = DispositionCensuree.objects.filter(censure__decision__nature="QPC").order_by("article")
    assert list(qpc.values_list("article", "censure__rang", "mode_rattachement")) == [
        ("article 12", 1, "non_rattache"),
        ("article 22", 1, "non_rattache"),
    ]
    assert Censure.objects.get(decision__nature="DC").regles_version.startswith(f"{REGLES_VERSION}+c5:")
    assert all(x.date_verification <= timezone.now() for x in Censure.objects.all())


DATE_A_DATE = (
    "<p>8. Durant cette période, les dispositions contestées méconnaissaient le principe de participation du "
    "public.</p><p>10. Il résulte de tout ce qui précède que le premier alinéa de l'article L. 541-22 du code de "
    "l'environnement doit être déclaré conforme à la Constitution avant le 3 mars 2005, puis contraire à celle-ci "
    "à compter de cette date et jusqu'au 13 juillet 2010.</p>"
)


def test_non_conformite_de_date_a_date():
    """2016-595 QPC (règle du 12/11/2026) : une censure, dont le raisonnement n'est pas borné par la moitié
    « conforme » de la même phrase."""
    (c,) = censures(DATE_A_DATE + DISPOSITIF)
    assert c.motif == "fond" and "principe de participation" in c.segment


def test_decision_publiee_deux_fois_dans_constit(db):
    """2022-5813 AN QPC : deux identifiants CONSTIT, deux ECLI écrits différemment ; comptée une fois."""
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    xml = _xml("QPC", "2022-5813 AN /", "", "2022-07-29", FOND + DISPOSITIF)
    for i, (ident, ecli) in enumerate([("CONSTEXT2", "2022.5813.AN.QPC"), ("CONSTEXT1", "2022.5813AN.QPC")]):
        contenu = xml.replace("CONSTEXT2022-5813 AN /", ident).replace("2022-5813 AN /.QPC", ecli)
        EnregistrementBrut.objects.create(
            source=Source.CONSTIT,
            identifiant_source=ident,
            empreinte=str(i) * 64,
            contenu={"xml": contenu},
            premiere_collecte=c,
            derniere_collecte=c,
        )
    Legislature.objects.create(numero=16, date_debut=dt.date(2022, 6, 28))
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.lois_par_numero = {}
    t.decisions()
    (d,) = DecisionCC.objects.all()
    assert d.identifiant_source == "CONSTEXT1" and d.ecli.endswith("2022.5813AN.QPC")
    assert t.rapport.comptes["decisions_doublons_constit"] == 1 and Censure.objects.count() == 1


# Règle du 15/11/2026 (revue de nuit n° 13) : « irrecevable » dans la disposition examinée ne fait pas une censure
# pour un motif de procédure (2021-900 QPC, droit à un recours effectif)
IRRECEVABLE_DECRIT = (
    "8. Le mécanisme de purge des nullités prévu par les dispositions contestées rend irrecevable, une fois "
    "l'ordonnance de mise en accusation devenue définitive, l'exception de nullité. Ces dispositions méconnaissent le "
    "droit à un recours juridictionnel effectif et les droits de la défense. 9. Par conséquent, elles doivent être "
    "déclarées contraires à la Constitution. "
)


def test_irrecevable_dans_la_disposition_examinee():
    assert [c.motif for c in censures(IRRECEVABLE_DECRIT + DISPOSITIF)] == ["fond"]
