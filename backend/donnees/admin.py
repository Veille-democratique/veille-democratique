"""Consultation et supervision des faits ; les corrections sont saisies et relues ici."""

from django.contrib import admin

from . import models as m

admin.site.register([m.Legislature, m.Session, m.ScrutinGroupe])


@admin.register(m.GroupePolitique)
class GroupePolitiqueAdmin(admin.ModelAdmin):
    list_display = ["uid", "libelle_abrege", "libelle", "date_debut", "date_fin"]
    search_fields = ["uid", "libelle", "libelle_abrege"]


@admin.register(m.AppartenanceGroupe)
class AppartenanceGroupeAdmin(admin.ModelAdmin):
    list_display = ["acteur", "groupe", "qualite", "date_debut", "date_fin"]
    list_filter = ["groupe"]


@admin.register(m.DossierLegislatif)
class DossierLegislatifAdmin(admin.ModelAdmin):
    list_display = ["uid", "procedure_libelle", "legislature", "titre"]
    list_filter = ["legislature", "procedure_libelle"]
    search_fields = ["uid", "titre"]


@admin.register(m.Loi)
class LoiAdmin(admin.ModelAdmin):
    list_display = ["numero", "date_promulgation", "nature", "presente_an", "presente_dole"]
    list_filter = ["nature", "presente_an", "presente_dole"]
    search_fields = ["numero", "titre"]


@admin.register(m.Scrutin)
class ScrutinAdmin(admin.ModelAdmin):
    list_display = ["uid", "date", "type_vote", "sort", "pour", "seuil", "session"]
    list_filter = ["type_vote", "legislature", "session__type"]
    search_fields = ["uid", "titre"]


@admin.register(m.Engagement493)
class Engagement493Admin(admin.ModelAdmin):
    list_display = ["date", "declaration", "budgetaire", "lecture", "session"]
    list_filter = ["budgetaire", "session__type"]


@admin.register(m.MotionCensure)
class MotionCensureAdmin(admin.ModelAdmin):
    list_display = [
        "identifiant",
        "date_depot",
        "alinea",
        "statut",
        "engagement",
        "mode_rattachement_engagement",
        "scrutin",
        "mode_rattachement_scrutin",
    ]
    list_filter = ["alinea", "statut", "mode_rattachement_engagement", "mode_rattachement_scrutin"]


@admin.register(m.DecisionCC)
class DecisionCCAdmin(admin.ModelAdmin):
    list_display = ["numero", "date", "nature_qualifiee", "issue_principale", "reserves", "annexe", "loi"]
    list_filter = ["nature_qualifiee", "issue_principale", "reserves", "legislature"]
    search_fields = ["numero", "ecli", "solution_brute"]


@admin.register(m.Correction)
class CorrectionAdmin(admin.ModelAdmin):
    list_display = ["date", "entite", "identifiant", "champ", "valeur_source", "valeur_retenue"]
    list_filter = ["entite"]
    search_fields = ["identifiant", "justification"]
