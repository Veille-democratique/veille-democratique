"""API publique en lecture de l'observatoire (Django Ninja). Documentation OpenAPI : /api/docs.

Toutes les réponses sont sourcées : identifiant et lien vers la source primaire quand ils existent,
date de dernière vérification, méthode et lot de calcul pour les indicateurs.

Un routeur par domaine dans `api/routes/` (découpage du 14/12/2026, audit A3) ; schémas partagés dans
`api/schemas.py`, fonctions partagées dans `api/commun.py`.
"""

from ninja import NinjaAPI

from api.commun import VERSION
from api.routes import (
    accueil,
    cedh,
    conseil,
    contexte,
    droits_libertes,
    exports,
    faits,
    general,
    procedures,
    themes,
    transparence,
)


class _Api(NinjaAPI):
    def get_openapi_operation_id(self, operation) -> str:
        """`operationId` d'avant le découpage (« api_api_<fonction> ») : les clients générés depuis la spec
        OpenAPI continuent de fonctionner."""
        if operation.view_func.__module__.startswith("api.routes."):
            return f"api_api_{operation.view_func.__name__}"
        return super().get_openapi_operation_id(operation)


api = _Api(
    title="Veille démocratique — API",
    version=VERSION,
    description="Données publiques et sourcées sur les décisions de l'Assemblée nationale et du Conseil "
    "constitutionnel, et sur les mots des débats de l'Assemblée et du Sénat. Licence des données : "
    "voir la page de méthodologie (DILA, Assemblée nationale, Sénat).",
)

api.add_router("/listes", "listes.api.router")
api.add_router("/listes/propositions", "listes.propositions.router")
for module in (
    general,
    accueil,
    conseil,
    cedh,
    droits_libertes,
    procedures,
    faits,
    themes,
    contexte,
    transparence,
    exports,
):
    api.add_router("", module.router)
