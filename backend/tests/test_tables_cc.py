"""Tables analytiques du Conseil : liste des PDF, découpage des entrées, rubriques (donnees/tables_cc.py)."""

import datetime as dt

from collecte.models import Collecte, EnregistrementBrut, Source
from collecte.site_cc import tables_des_actualites
from donnees import tables_cc
from donnees.models import ClassementTable, DecisionCC, Legislature, RubriqueTable
from donnees.transformation import Transformation

# Liens relevés sur la page des tables du Conseil le 11/11/2026 (mêmes liens sur les pages « actualités »)
PAGE = """
<a href="/sites/default/files/2018-07/2010_tables.pdf">2010</a>
<a href="/sites/default/files/2021-11/201810_tables.pdf">2018</a>
<a href="/sites/default/files/2023-04/2022_tables_analytiques-v2.pdf">2022</a>
<a href="/sites/default/files/2024-04/2023tables.pdf">2023</a>
<a href="/sites/default/files/2018-12/2009_tables.pdf">2009</a>
<a href="/sites/default/files/2026-01/1958-202412_tables.pdf">cumulée</a>
<a href="/sites/default/files/2026-01/202412_tables.pdf">2024</a>
"""

# Mise en page de `pdftotext -layout` (table 2024), raccourcie
TABLE = """
 4      DROITS ET LIBERTÉS
     4.14         PRINCIPES DE DROIT PÉNAL ET DE PROCÉDURE PÉNALE
        4.14.6      Présomption d'innocence
            4.14.6.1 Droit de se taire
Les dispositions contestées méconnaissent les exigences de l'article 9 de la Déclaration de 1789. Par
conséquent, elles doivent être déclarées contraires à la Constitution. (2024-1108 QPC, 18 octobre 2024,
paragr. 7 à 12, JORF n°0249 du 19 octobre 2024, texte n° 68)
                                                               91 / 258
L'élection est annulée. (2024-6000 AN, 3 octobre 2024, cons. 2, JORF n°0236 du 4 octobre 2024)
"""


def test_tables_des_actualites():
    annees = sorted(tables_des_actualites(PAGE, 2010))
    assert annees == [2010, 2018, 2022, 2023, 2024]


def test_entrees():
    (e, autre) = tables_cc.entrees(TABLE)
    numero, nature, reference, num, chemin, texte = e
    assert (numero, nature, num) == ("2024-1108", "QPC", "4.14.6.1")
    assert chemin.endswith("Présomption d'innocence › Droit de se taire")
    assert texte.endswith("doivent être déclarées contraires à la Constitution.")
    assert tables_cc.paragraphes(reference) == "7-12"
    assert autre[1] == "AN" and tables_cc.paragraphes(autre[2]) == "2"


def test_rubrique_sans_premier_niveau_ni_lettres_espacees():
    """Certains PDF espacent les lettres des intitulés ; le titre de premier niveau est lu irrégulièrement."""
    a = tables_cc.niveaux("DROITS ET LIBERTÉS › PRINCIPES DE DROIT PÉNAL › Droit de se taire")
    b = tables_cc.niveaux("PR I NC I PE S DE DR OI T PÉ NA L › Droit de se taire")
    assert a[0] == "PRINCIPES DE DROIT PÉNAL" and tables_cc.cle_rubrique(a) == tables_cc.cle_rubrique(b)


def test_transformation_tables(db):
    c = Collecte.objects.create(
        source=Source.CC_TABLES, url="https://exemple.org/t.pdf", nom_fichier="t", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.CC_TABLES,
        identifiant_source="tables-2024",
        empreinte="a" * 64,
        contenu={"annee": 2024, "url": c.url, "texte": TABLE},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    DecisionCC.objects.create(
        ecli="ECLI:FR:CC:2024:2024.1108.QPC",
        numero="2024-1108",
        nature=DecisionCC.Nature.QPC,
        date=dt.date(2024, 10, 18),
        solution_brute="Non conformité totale - effet différé",
        issue_principale=DecisionCC.Issue.NC_TOTALE,
        legislature=leg,
        identifiant_source="x",
        enregistrement_brut=brut,
        date_verification=c.date_collecte,
    )
    t = Transformation()
    for _ in range(2):  # reconstruction répétée : les rubriques sont supprimées puis recréées
        ClassementTable.objects.all().delete()
        RubriqueTable.objects.all().delete()
        t.tables_cc()
    (ct,) = ClassementTable.objects.select_related("rubrique__parent")
    assert ct.paragraphes == "7-12" and ct.annee_table == 2024 and ct.brut == brut
    assert ct.rubrique.chemin.endswith("Droit de se taire") and ct.rubrique.numero_annee == "4.14.6.1"
    assert ct.rubrique.parent.chemin.endswith("Présomption d'innocence")
    assert t.rapport.comptes["tables_cc_passages_hors_decisions"] == 1  # décision électorale
