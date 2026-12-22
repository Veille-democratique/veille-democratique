"""Décisions DC du Conseil constitutionnel antérieures à la 12e législature (phase E, fiche 7 de
docs/synthese/sources.md ; réponses du porteur du 01/12/2026).

La table des législatures (données ouvertes de l'Assemblée) commence à la 12e : les décisions DC de 1959 au
18/06/2002 vont dans une table à part (`DecisionHistoriqueCC`), que les indicateurs C1, C3a, C5, H et FC
ne lisent pas. Elles servent à la série longue des censures en DC (section « Depuis 1959 » de la page C1).
"""

import datetime as dt

from .legislatures import Legislatures

# Début de chaque législature de la Ve République avant la 12e (Assemblée nationale, « Les législatures de la
# Ve République ») ; vérifié contre les 49.3 et les motions de l'historique (législature lue dans les pages
# de l'Assemblée), tests/test_decisions_historiques.py
DEBUTS_LEGISLATURES = {
    1: dt.date(1958, 12, 9),
    2: dt.date(1962, 12, 6),
    3: dt.date(1967, 4, 3),
    4: dt.date(1968, 7, 11),
    5: dt.date(1973, 4, 2),
    6: dt.date(1978, 4, 3),
    7: dt.date(1981, 7, 2),
    8: dt.date(1986, 4, 2),
    9: dt.date(1988, 6, 23),
    10: dt.date(1993, 4, 2),
    11: dt.date(1997, 6, 12),
}

_ANCIENNES = Legislatures(DEBUTS_LEGISLATURES.items())


def legislature(jour: dt.date) -> int | None:
    """Législature en cours à cette date (entre deux législatures : la sortante, comme
    `Transformation.legislature_a_la_date`) ; None avant la 1re."""
    return _ANCIENNES.a_la_date(jour)
