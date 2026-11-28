# ruff: noqa: E501  (extraits de décisions cités en entier)
"""C5 : articles visés par une censure pour cavalier ou entonnoir (donnees/c5.py), sur des extraits réels."""

import pytest

from donnees import c5
from donnees.censures import censures

DISPOSITIF = " LE CONSEIL CONSTITUTIONNEL DÉCIDE : Article 1er. - Sont contraires à la Constitution les articles 12 et 22. Article 2. - Sont conformes à la Constitution les articles 3 et 4. Jugé par le Conseil constitutionnel"

# 2025-878 DC : deux cavaliers désignés avant une seule conclusion, articles du texte initial cités pour comparaison
ENCHAINES = (
    "158. L'article 12 prévoit la mise en place d'un numéro téléphonique national. 159. Introduites en première "
    "lecture, ces dispositions ne présentent pas de lien, même indirect, avec celles de l'article 7 de la proposition "
    "de loi initiale. 160. L'article 22 permet à l'employeur de déposer plainte au nom de la victime. 161. Introduites "
    "en première lecture, ces dispositions ne présentent pas de lien, même indirect, avec celles de l'article 13 de la "
    "proposition de loi initiale. 163. Sans que le Conseil constitutionnel ne préjuge de la conformité du contenu de "
    "ces dispositions aux autres exigences constitutionnelles, il y a lieu de constater qu'elles ont été adoptées "
    "selon une procédure contraire à la Constitution. "
)


@pytest.mark.parametrize(
    ("liste", "attendu"),
    [
        ("3, 5 à 7 et 12 bis", ["3", "5", "6", "7", "12 bis"]),
        ("1er et 2", ["1", "2"]),
        ("155, 174 ainsi que 176", ["155", "174", "176"]),
    ],
)
def test_numeros(liste, attendu):
    assert c5.numeros(liste) == attendu


def test_dispositif():
    assert c5.censures_dispositif(ENCHAINES + DISPOSITIF) == {"12", "22"}


def test_cavaliers_enchaines_tous_lus():
    """Erreur corrigée le 11/11/2026 : tous les articles désignés avant la conclusion unique sont lus ; les articles
    du texte initial cités pour comparaison (« avec celles de l'article 7 ») ne sont pas retenus."""
    texte = ENCHAINES + DISPOSITIF
    (c,) = censures(texte)
    motif, cites, retenus = c5.articles(texte, c.segment, c.motif, c5.censures_dispositif(texte))
    assert motif == "cavalier" and retenus == ["12", "22"] and "7" not in cites and "13" not in cites


def test_article_de_la_constitution_ignore():
    assert c5.articles_cites("l'article 45 de la Constitution et l'article 9 de la loi déférée") == ["9"]


def test_description_du_projet_initial_ignoree():
    """2019-794 : « Enfin, les articles 31 à 50, composant le titre V, rassemblaient … »."""
    assert (
        c5.articles_designes("Enfin, les articles 31 à 50, composant le titre V, rassemblaient des mesures.")
        == []
    )


def test_liste_de_comparaison_coupee_par_des_virgules():
    """2023-863, paragraphe 85 : les articles 11 et 14 sont ceux du projet de loi initial (règle du 15/11/2026)."""
    texte = (
        "Elles ne présentent ainsi pas de lien, même indirect, avec celles précitées de l'article 9 du projet de loi "
        "initial, celles de l'article 11 qui autorisait le recours à la coercition et celles de l'article 14 qui "
        "visait à aggraver les peines."
    )
    assert c5.articles_cites(texte) == []
    assert c5.articles_cites("L'article 17 ne présente pas de lien, même indirect, avec le texte.") == ["17"]
