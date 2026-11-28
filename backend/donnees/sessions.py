"""Règle de session parlementaire par la date (article 28 de la Constitution).

Décision du 01/11/2026 (docs/sources/sessions_composition.md) : session ordinaire du premier
jour ouvrable d'octobre au dernier jour ouvrable de juin ; en dehors, session extraordinaire.
"""

import datetime as dt


def _premier_jour_ouvrable(annee: int, mois: int) -> dt.date:
    jour = dt.date(annee, mois, 1)
    while jour.weekday() >= 5:
        jour += dt.timedelta(days=1)
    return jour


def _dernier_jour_ouvrable_juin(annee: int) -> dt.date:
    jour = dt.date(annee, 6, 30)
    while jour.weekday() >= 5:
        jour -= dt.timedelta(days=1)
    return jour


def annee_parlementaire(date: dt.date) -> str:
    """Année parlementaire (octobre à septembre), ex. « 2024-2025 »."""
    debut = date.year if date.month >= 10 else date.year - 1
    return f"{debut}-{debut + 1}"


def bornes_session_ordinaire(annee_parl: str) -> tuple[dt.date, dt.date]:
    debut = int(annee_parl[:4])
    return _premier_jour_ouvrable(debut, 10), _dernier_jour_ouvrable_juin(debut + 1)


def type_session(date: dt.date) -> str:
    """« ordinaire » ou « extraordinaire »."""
    debut, fin = bornes_session_ordinaire(annee_parlementaire(date))
    return "ordinaire" if debut <= date <= fin else "extraordinaire"
