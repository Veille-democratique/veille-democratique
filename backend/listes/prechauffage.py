"""Export CSV des occurrences préparé d'avance (revue de nuit n° 52, F2).

Le fichier est gardé en mémoire par chaque processus (`calculs._memo`), mais son premier calcul prend une
dizaine de secondes : après un redémarrage ou un import, data.gouv.fr abandonnait et le notait indisponible.
Un fil par processus Gunicorn le calcule donc peu après le démarrage, puis après chaque nouvel import.
"""

import logging
import threading
import time

from django.db import connection

journal = logging.getLogger(__name__)
PAUSE = 300  # secondes entre deux passages ; sans nouvel import, un passage ne lit que le dernier import


def preparer() -> bool:
    """Un passage ; une erreur (base arrêtée, aucun import) est notée et n'arrête pas le fil."""
    from . import api, calculs

    try:
        if calculs.dernier_import() is None:
            return False
        api.export_compresse()
        return True
    except Exception:  # noqa: BLE001
        journal.exception("Export CSV des listes non préparé")
        return False
    finally:
        connection.close()  # connexion propre à ce fil : pas gardée pendant la pause


def _boucle(attente: float) -> None:
    time.sleep(attente)  # laisse passer les premières demandes et les contrôles de deployer.sh
    while True:
        preparer()
        time.sleep(PAUSE)


def demarrer(attente: float) -> threading.Thread:
    fil = threading.Thread(target=_boucle, args=(attente,), name="prechauffage-export", daemon=True)
    fil.start()
    return fil
