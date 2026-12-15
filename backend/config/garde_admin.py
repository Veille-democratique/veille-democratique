"""Administration réservée au tunnel SSH (audit du 14/12/2026, S1).

Apache ajoute toujours X-Forwarded-For aux requêtes qu'il relaie ; le tunnel SSH arrive directement sur
gunicorn, sans cet en-tête. Toute requête vers l'administration qui le porte vient donc d'Internet : réponse
404, quel que soit le chemin par lequel elle est arrivée (par exemple /api/admin/ avec un en-tête SCRIPT_NAME
forgé)."""

from django.http import HttpResponseNotFound


class GardeAdmin:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith("/admin") and "HTTP_X_FORWARDED_FOR" in request.META:
            return HttpResponseNotFound()
        return self.get_response(request)
