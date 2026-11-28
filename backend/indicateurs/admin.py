from django.contrib import admin

from .models import DefinitionIndicateur, ResultatIndicateur


@admin.register(DefinitionIndicateur)
class DefinitionIndicateurAdmin(admin.ModelAdmin):
    list_display = ["code", "version", "date", "intitule"]


@admin.register(ResultatIndicateur)
class ResultatIndicateurAdmin(admin.ModelAdmin):
    list_display = ["definition", "periode_type", "periode", "ventilation", "valeur", "date_calcul"]
    list_filter = ["definition", "periode_type"]

    def has_change_permission(self, request, obj=None):
        return False  # résultats figés
