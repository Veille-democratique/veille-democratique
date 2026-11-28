"""Supervision des collectes et des versions brutes (lecture seule pour le brut)."""

from django.contrib import admin

from .models import Collecte, EnregistrementBrut


@admin.register(Collecte)
class CollecteAdmin(admin.ModelAdmin):
    list_display = ["date_collecte", "source", "legislature", "nom_fichier", "statut", "md5_calcule"]
    list_filter = ["source", "statut"]


@admin.register(EnregistrementBrut)
class EnregistrementBrutAdmin(admin.ModelAdmin):
    list_display = ["source", "identifiant_source", "empreinte", "est_courant", "derniere_collecte"]
    list_filter = ["source", "est_courant"]
    search_fields = ["identifiant_source"]

    def has_change_permission(self, request, obj=None):
        return False  # le brut n'est jamais modifié à la main
