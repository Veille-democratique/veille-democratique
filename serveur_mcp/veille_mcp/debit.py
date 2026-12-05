"""Limite de débit du serveur MCP (ASGI), indépendante de fail2ban (règle observatoire-debit d'Apache).

Fenêtre glissante par client et pour l'ensemble : au-delà, réponse 429 avec Retry-After, sans appel à l'API.
Le serveur n'écoute que sur 127.0.0.1, derrière Apache : l'adresse du client est la dernière de
X-Forwarded-For (ajoutée par mod_proxy, la seule à laquelle on puisse se fier).
"""

import time
from collections import deque
from collections.abc import Callable

PAR_CLIENT = 30  # requêtes par minute et par adresse
GLOBAL = 240  # requêtes par minute, tous clients
FENETRE = 60.0
MAX_CLIENTS = 10_000  # garde-fou mémoire : au-delà, les fenêtres expirées sont purgées


class Debit:
    def __init__(
        self,
        app,
        par_client: int = PAR_CLIENT,
        total: int = GLOBAL,
        fenetre: float = FENETRE,
        horloge: Callable[[], float] = time.monotonic,
    ):
        self.app, self.par_client, self.total, self.fenetre, self.horloge = (
            app,
            par_client,
            total,
            fenetre,
            horloge,
        )
        self.clients: dict[str, deque[float]] = {}
        self.tous: deque[float] = deque()

    @staticmethod
    def adresse(scope) -> str:
        for nom, valeur in scope.get("headers", []):
            if nom == b"x-forwarded-for":
                return valeur.decode("latin-1").split(",")[-1].strip()
        client = scope.get("client")
        return client[0] if client else "?"

    def _purger(self, file: deque[float], maintenant: float) -> None:
        while file and file[0] <= maintenant - self.fenetre:
            file.popleft()

    def autoriser(self, adresse: str) -> bool:
        maintenant = self.horloge()
        self._purger(self.tous, maintenant)
        if len(self.clients) > MAX_CLIENTS:
            for a in list(self.clients):
                self._purger(self.clients[a], maintenant)
                if not self.clients[a]:
                    del self.clients[a]
        file = self.clients.setdefault(adresse, deque())
        self._purger(file, maintenant)
        if len(file) >= self.par_client or len(self.tous) >= self.total:
            return False
        file.append(maintenant)
        self.tous.append(maintenant)
        return True

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and not self.autoriser(self.adresse(scope)):
            await send(
                {
                    "type": "http.response.start",
                    "status": 429,
                    "headers": [
                        (b"content-type", b"text/plain; charset=utf-8"),
                        (b"retry-after", str(int(self.fenetre)).encode()),
                    ],
                }
            )
            await send(
                {
                    "type": "http.response.body",
                    "body": "Trop de requêtes : réessayer dans une minute.".encode(),
                }
            )
            return
        await self.app(scope, receive, send)


class SeulementPost:
    """Refuse toute méthode autre que POST (405). En mode sans état et JSON, GET ouvrirait un flux SSE qui ne
    se ferme jamais : chaque flux occuperait une connexion (limit_concurrency) sans rien demander à l'API."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] != "POST":
            await send(
                {
                    "type": "http.response.start",
                    "status": 405,
                    "headers": [(b"allow", b"POST"), (b"content-type", b"text/plain; charset=utf-8")],
                }
            )
            await send(
                {"type": "http.response.body", "body": "Méthode non admise : POST seulement.".encode()}
            )
            return
        await self.app(scope, receive, send)
