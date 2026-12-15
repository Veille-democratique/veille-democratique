"""Cache des réponses GET de l'API, dans chaque processus (audit de qualité du 13/12/2026, S4 et P3).

Les données ne changent qu'une fois par nuit (collecte, calcul, import des listes) : une réponse est gardée
DUREE secondes, dans la limite de PLAFOND octets par processus (les plus anciennes sortent d'abord). La clé
comprend le dernier lot de calcul et le dernier import des listes : un nouveau calcul ou un nouvel import
rend aussitôt les réponses gardées caduques (deux petites requêtes par appel). Une même
adresse qui répète des requêtes coûteuses ne mobilise plus les processus de Django ; la règle fail2ban
« observatoire-api » borne le reste (adresses différentes à chaque requête).

Hors cache : tout ce qui n'est pas un GET réussi de /api/, la santé du service et l'état du formulaire
« Proposer un mot » (il change à chaque proposition).
"""

import threading
import time
from collections import OrderedDict

from django.http import HttpResponse

DUREE = 600
PLAFOND = 16 * 1024 * 1024  # par processus Gunicorn (audit du 14/12/2026, P1)
EXCLUS = ("/api/sante", "/api/listes/propositions", "/api/docs", "/api/openapi.json")
ENTETE = "public, max-age=600"


class _Cache:
    def __init__(self):
        self.verrou = threading.Lock()
        self.entrees: OrderedDict[str, tuple[float, int, tuple[bytes, dict]]] = OrderedDict()
        self.taille = 0

    def lire(self, cle):
        with self.verrou:
            e = self.entrees.get(cle)
            if e is None:
                return None
            if time.monotonic() - e[0] > DUREE:
                self._retirer(cle)
                return None
            return e[2]

    def ecrire(self, cle, reponse, taille):
        if taille > PLAFOND // 8:
            return
        with self.verrou:
            if cle in self.entrees:
                self._retirer(cle)
            self.entrees[cle] = (time.monotonic(), taille, reponse)
            self.taille += taille
            while self.taille > PLAFOND and self.entrees:
                self._retirer(next(iter(self.entrees)))

    def _retirer(self, cle):
        self.taille -= self.entrees.pop(cle)[1]

    def vider(self):
        with self.verrou:
            self.entrees.clear()
            self.taille = 0


CACHE = _Cache()


def _version():
    from indicateurs.models import LotCalcul
    from listes.models import ImportListes

    lot = LotCalcul.objects.order_by("-date_calcul").values_list("pk", flat=True).first()
    imp = ImportListes.objects.order_by("-date").values_list("pk", flat=True).first()
    return f"{lot}|{imp}"


def _cachable(request):
    return (
        request.method == "GET" and request.path.startswith("/api/") and not request.path.startswith(EXCLUS)
    )


class CacheReponsesApi:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not _cachable(request):
            return self.get_response(request)
        cle = f"{_version()}|{request.get_full_path()}"
        garde = CACHE.lire(cle)
        if garde is not None:  # réponse neuve à chaque fois : jamais d'objet partagé entre deux requêtes
            contenu, entetes = garde
            reponse = HttpResponse(contenu, headers=entetes)
            reponse["X-Cache-Api"] = "garde"
            return reponse
        reponse = self.get_response(request)
        if reponse.status_code == 200 and not reponse.streaming and not reponse.has_header("Cache-Control"):
            reponse["Cache-Control"] = ENTETE
            CACHE.ecrire(cle, (reponse.content, dict(reponse.items())), len(reponse.content))
        return reponse
