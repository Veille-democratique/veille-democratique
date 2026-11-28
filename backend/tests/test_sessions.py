"""Règle de session par la date (art. 28 C), cas relevés lors de l'inspection (tâche 7)."""

import datetime as dt

import pytest

from donnees.sessions import annee_parlementaire, type_session


@pytest.mark.parametrize(
    ("date", "attendu"),
    [
        (dt.date(2023, 10, 2), "ordinaire"),  # lundi 2 octobre 2023 : ouverture (codes « I2 » dans l'AN)
        (dt.date(2023, 9, 27), "extraordinaire"),  # engagement 49.3 du 27/09/2023
        (dt.date(2024, 12, 4), "ordinaire"),  # motion de censure adoptée
        (dt.date(2025, 7, 1), "extraordinaire"),  # scrutin SCR5A2025E1
        (dt.date(2026, 6, 30), "ordinaire"),  # mardi 30 juin 2026
        (dt.date(2024, 10, 1), "ordinaire"),  # mardi 1er octobre 2024
    ],
)
def test_type_session(date, attendu):
    assert type_session(date) == attendu


def test_fin_juin_week_end():
    # 30 juin 2024 = dimanche : la session ordinaire se termine le vendredi 28
    assert type_session(dt.date(2024, 6, 28)) == "ordinaire"
    assert type_session(dt.date(2024, 6, 29)) == "extraordinaire"


def test_annee_parlementaire():
    assert annee_parlementaire(dt.date(2024, 12, 4)) == "2024-2025"
    assert annee_parlementaire(dt.date(2025, 9, 15)) == "2024-2025"
