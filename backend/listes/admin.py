from django.contrib import admin

from listes.models import (
    Classement,
    Expression,
    ImportListes,
    Occurrence,
    PropositionMot,
    Seance,
    VolumeMensuel,
)

admin.site.register([Expression, Seance, Occurrence, Classement, VolumeMensuel, ImportListes])


@admin.register(PropositionMot)
class PropositionMotAdmin(admin.ModelAdmin):
    """Propositions du formulaire « Proposer un mot », en lecture seule (la suppression reste possible,
    pour le spam). L'inscription d'un mot se fait dans le registre versionné
    (docs/jalon3/registre.json), pas ici."""

    list_display = ("recue", "expression", "liste", "motif", "traitee", "decision")
    list_filter = ("traitee", "liste")
    actions = ["marquer_traitees"]

    @admin.action(description="Marquer comme traitées (écartées)")
    def marquer_traitees(self, request, queryset):
        queryset.filter(traitee=False).update(traitee=True, decision="écartée (administration)")

    search_fields = ("expression", "motif")
    date_hierarchy = "recue"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
