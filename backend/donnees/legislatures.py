"""Législature à une date : une seule règle pour tout le code (A3, audit de qualité du 14/12/2026).

La législature en cours est celle dont le début est le plus récent, ce jour-là ou avant. Entre la fin d'une
législature et le début de la suivante (élections après une dissolution, par exemple), c'est donc la
sortante. Avant la première législature connue : None.
"""

import bisect
import datetime as dt
from collections.abc import Iterable


class Legislatures:
    """Législatures (numéro, date de début), lues une fois ; par défaut, la table `Legislature`."""

    def __init__(self, debuts: Iterable[tuple[int, dt.date]] | None = None):
        if debuts is None:
            from .models import Legislature

            debuts = Legislature.objects.values_list("numero", "date_debut")
        paires = sorted((debut, numero) for numero, debut in debuts)
        self._debuts = [debut for debut, _ in paires]
        self._numeros = [numero for _, numero in paires]

    def a_la_date(self, jour: dt.date) -> int | None:
        i = bisect.bisect_right(self._debuts, jour)
        return self._numeros[i - 1] if i else None


def a_la_date(debuts: Iterable[tuple[int, dt.date]], jour: dt.date) -> int | None:
    """Même règle, pour un seul appel : `debuts` = (numéro, date de début)."""
    return Legislatures(debuts).a_la_date(jour)
