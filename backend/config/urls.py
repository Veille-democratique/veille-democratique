import os

from django.conf import settings
from django.contrib import admin
from django.urls import path, re_path
from django.views.static import serve

from api.api import api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api.urls),
]

# Fichiers statiques en production (Gunicorn ne les sert pas) : feuilles de style de l'administration
# (tunnel SSH) et Swagger UI de /api/docs (public, via Apache qui transmet /api/ à Django). Volume et trafic
# négligeables : Django les sert lui-même (fichiers rassemblés par collectstatic dans STATIC_ROOT).
if os.environ.get("DJANGO_SERVIR_STATIQUES") == "1":
    urlpatterns += [re_path(r"^api/static/(?P<path>.*)$", serve, {"document_root": settings.STATIC_ROOT})]
