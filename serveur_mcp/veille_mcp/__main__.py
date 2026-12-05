"""Lancement du serveur MCP : python -m veille_mcp (unité systemd observatoire-mcp.service).

HTTP « streamable », sans état et en JSON (aucune session gardée en mémoire), sur 127.0.0.1 seulement ; Apache
relaie https://veille-democratique.fr/mcp.
"""

import os

import uvicorn
from mcp.server.transport_security import TransportSecuritySettings

from .debit import Debit, SeulementPost
from .serveur import creer_serveur

HOTE = "127.0.0.1"
PORT = int(os.environ.get("VEILLE_MCP_PORT", "8100"))


def application():
    securite = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["veille-democratique.fr", f"127.0.0.1:{PORT}", f"localhost:{PORT}"],
        allowed_origins=["https://veille-democratique.fr"],
    )
    app = creer_serveur().streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        max_request_body_size=64 * 1024,
        transport_security=securite,
        host=HOTE,
    )
    return Debit(SeulementPost(app))


if __name__ == "__main__":
    # Pas de journal d'accès (les adresses des visiteurs restent dans le journal d'Apache, déjà encadré)
    uvicorn.run(
        application(),
        host=HOTE,
        port=PORT,
        access_log=False,
        server_header=False,
        proxy_headers=False,
        limit_concurrency=32,
        log_level="warning",
    )
