# ruff: noqa: E501  (intitulés des tables cités en entier)
"""C1 : famille d'une censure d'après les tables du Conseil (donnees/correspondance.py)."""

import pytest

from donnees.correspondance import (
    FICHIER,
    charger,
    famille,
    familles_comptees,
    principale_departagee,
)

REGLES = charger(FICHIER)


@pytest.mark.parametrize(
    ("chemin", "attendue"),
    [
        ("Principes de droit pénal et de procédure pénale › Principe de légalité", "2"),
        (
            "Principes généraux applicables aux droits et libertés › Garantie des droits › Sécurité juridique",
            "4",
        ),
    ],
)
def test_famille_des_rubriques(chemin, attendue):
    assert famille(chemin, REGLES)[0] == attendue


@pytest.mark.parametrize(
    ("familles", "regle", "attendu"),
    [
        ({"3", "6"}, "6", ("3", "un droit")),  # un droit l'emporte sur l'organisation
        ({"6"}, "3", ("6", "organisation")),
        ({"2", "4"}, "4", ("4", "plusieurs droits, départage par les règles")),
        ({"2", "4"}, "7", ("2", "plusieurs droits, départage par défaut")),
        (set(), "5", ("5", "aucune famille, règles de lecture")),
    ],
)
def test_principale_departagee(familles, regle, attendu):
    assert principale_departagee(familles, regle) == attendu


def test_familles_comptees():
    # tables : chaque droit compte ; la famille 6 n'est qu'indiquée
    assert familles_comptees(2, [4, 6], "tables") == {2, 4}
    assert familles_comptees(6, [], "tables") == {6}
    # règles de lecture : la famille principale seule
    assert familles_comptees(3, [1, 5], "provisoire") == {3}
