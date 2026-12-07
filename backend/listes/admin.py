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
    """Propositions du formulaire « Proposer un mot ». Le porteur les traite ici (07/12/2026) : statut
    « ajouté » ou « refusé » (les deux valent « traité » : ni comptés dans les 100 qui ferment le formulaire,
    ni signalés par la revue de nuit), dans la fiche ou par les actions de la liste ; précision libre dans
    `decision`. Le texte envoyé par le visiteur n'est pas modifiable ; la suppression reste possible (spam).
    L'inscription d'un mot sur le site se fait toujours dans le registre versionné
    (docs/jalon3/registre.json), pas ici : « ajouté » ne publie rien."""

    list_display = ("recue", "expression", "liste", "motif", "statut", "decision")
    list_filter = ("statut", "liste")
    list_editable = ("statut",)
    fields = ("recue", "expression", "liste", "motif", "statut", "decision")
    readonly_fields = ("recue", "expression", "liste", "motif")
    search_fields = ("expression", "motif")
    date_hierarchy = "recue"
    actions = ["marquer_ajoutees", "marquer_refusees", "remettre_proposees"]

    def _statut(self, request, queryset, statut, decision):
        n = queryset.update(statut=statut, decision=decision)
        self.message_user(request, f"{n} proposition(s) : {PropositionMot.Statut(statut).label}.")

    @admin.action(description="Marquer « ajouté »")
    def marquer_ajoutees(self, request, queryset):
        self._statut(request, queryset, PropositionMot.Statut.AJOUTE, "ajoutée (administration)")

    @admin.action(description="Marquer « refusé »")
    def marquer_refusees(self, request, queryset):
        self._statut(request, queryset, PropositionMot.Statut.REFUSE, "refusée (administration)")

    @admin.action(description="Remettre à « proposé »")
    def remettre_proposees(self, request, queryset):
        self._statut(request, queryset, PropositionMot.Statut.PROPOSE, "")

    def has_add_permission(self, request):
        return False
