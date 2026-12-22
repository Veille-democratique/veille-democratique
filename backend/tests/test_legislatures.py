"""A3 (audit de qualité du 14/12/2026) : une seule règle pour la législature à une date."""

import datetime as dt

import pytest

from donnees.legislatures import Legislatures, a_la_date

# 16e : 22/06/2022 ; 17e : 18/07/2024 (dissolution du 09/06/2024, élections les 30/06 et 07/07)
DEBUTS = [(17, dt.date(2024, 7, 18)), (15, dt.date(2017, 6, 21)), (16, dt.date(2022, 6, 22))]


@pytest.mark.parametrize(
    "jour, attendue",
    [
        (dt.date(2017, 6, 20), None),  # avant la première connue
        (dt.date(2017, 6, 21), 15),  # jour du début
        (dt.date(2022, 6, 21), 15),  # veille du début de la suivante
        (dt.date(2022, 6, 22), 16),
        (dt.date(2024, 6, 30), 16),  # entre la dissolution et la nouvelle Assemblée : la sortante
        (dt.date(2024, 7, 18), 17),
        (dt.date(2030, 1, 1), 17),
    ],
)
def test_dates_charnieres(jour, attendue):
    assert Legislatures(DEBUTS).a_la_date(jour) == attendue
    assert a_la_date(DEBUTS, jour) == attendue


def test_aucune_legislature():
    assert Legislatures([]).a_la_date(dt.date(2024, 1, 1)) is None


def test_table_des_legislatures_par_defaut(db):
    from donnees.models import Legislature

    for numero, debut in DEBUTS:
        Legislature.objects.create(numero=numero, date_debut=debut)
    assert Legislatures().a_la_date(dt.date(2024, 6, 30)) == 16
