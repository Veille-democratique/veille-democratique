"""Jalon 3 : listes de mots (docs/modele_donnees.md, § 7 ; décisions du porteur du 19/11/2026).

Toute la chaîne tourne sur le poste du porteur (extraction, classement par l'API) ; le VPS importe des
fichiers (`listes/importation.py`). Le registre public (docs/jalon3/registre.json) fait foi pour les
expressions. Seule la version en vigueur du classement est gardée. Les autres orateurs que les députés et les
membres du Gouvernement ne sont désignés que par leur qualité.
"""

from django.db import models

from donnees.models import GroupePolitique, Legislature


class Expression(models.Model):
    class Statut(models.TextChoices):
        ACTIVE = "active", "Active"
        RETIREE = "retiree", "Retirée"
        HORS_LISTE = "hors_liste", "Hors liste (jeu d'essai)"
        # Liste d'attente (décision du porteur du 26/11/2026) : mot jamais employé en séance, inscrit avec
        # la liste où il entrera ; il y passe (statut « active », champ `entree`) à son premier emploi.
        EN_ATTENTE = "en_attente", "En attente (jamais employé)"

    liste = models.CharField(max_length=80)
    expression = models.CharField(max_length=80)
    variantes = models.JSONField(default=list)
    # sans longueur maximale depuis le 26/11/2026 : les motifs de la liste I9 dépassent 900 caractères
    motif = models.TextField(help_text="Expression régulière")
    voie = models.CharField(max_length=300)
    inscription = models.DateField()
    retrospective = models.BooleanField()
    statut = models.CharField(max_length=10, choices=Statut.choices)
    date_retrait = models.DateField(null=True, blank=True)
    raison_retrait = models.TextField(blank=True)
    limites = models.TextField(blank=True)
    entree = models.DateField(
        null=True,
        blank=True,
        help_text="Liste d'attente : jour de la séance du premier emploi, qui fait entrer le mot dans sa "
        "liste (calculé à chaque import)",
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["liste", "expression"], name="expression_unique")]

    def __str__(self):
        return f"{self.expression} ({self.liste})"


class Chambre(models.TextChoices):
    """Jalon 5 (décision du porteur du 22/11/2026) : Sénat ajouté, chiffres toujours séparés par chambre."""

    AN = "an", "Assemblée nationale"
    SENAT = "senat", "Sénat"


class Seance(models.Model):
    uid = models.CharField(
        max_length=40, unique=True, help_text="ex. CRSANR5L17S2025O1N225 ; Sénat : SEN20230316 (jour)"
    )
    chambre = models.CharField(max_length=5, choices=Chambre.choices, default=Chambre.AN)
    legislature = models.ForeignKey(
        Legislature, on_delete=models.PROTECT, null=True, blank=True, help_text="Assemblée seulement"
    )
    jour = models.DateField()
    url_compte_rendu = models.URLField(max_length=300)

    def __str__(self):
        return self.uid


class Occurrence(models.Model):
    class Categorie(models.TextChoices):
        DEPUTE = "depute", "Député"
        SENATEUR = "senateur", "Sénateur"
        GOUVERNEMENT = "gouvernement", "Membre du Gouvernement"
        AUTRE = "autre", "Autre orateur"

    uid = models.CharField(max_length=60, unique=True, help_text="séance-paragraphe-position")
    seance = models.ForeignKey(Seance, on_delete=models.CASCADE, related_name="occurrences")
    forme = models.CharField(max_length=120)
    extrait = models.TextField()
    debut = models.PositiveIntegerField()
    fin = models.PositiveIntegerField()
    categorie = models.CharField(max_length=12, choices=Categorie.choices)
    qualite = models.CharField(max_length=300, blank=True)
    orateur = models.CharField(
        max_length=150, blank=True, help_text="Parlementaires et membres du Gouvernement seulement"
    )
    groupe_sigle = models.CharField(
        max_length=20, blank=True, help_text="Sénat : code du groupe à la date (ODSEN_HISTOGROUPES)"
    )
    groupe = models.ForeignKey(GroupePolitique, on_delete=models.PROTECT, null=True, blank=True)
    acteur = models.CharField(
        max_length=20,
        blank=True,
        help_text="uid AN du député (PA…) ou matricule du sénateur : lien vers sa fiche (27/11/2026)",
    )
    interruption = models.BooleanField()
    expressions = models.ManyToManyField(
        Expression, through="OccurrenceExpression", related_name="occurrences"
    )

    def __str__(self):
        return self.uid


class OccurrenceExpression(models.Model):
    occurrence = models.ForeignKey(Occurrence, on_delete=models.CASCADE)
    expression = models.ForeignKey(Expression, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["occurrence", "expression"], name="occurrence_expression_unique")
        ]


class Classement(models.Model):
    class Classe(models.TextChoices):
        EMPLOI = "emploi", "Emploi"
        MISE_A_DISTANCE = "mise_a_distance", "Mise à distance"
        HORS_SUJET = "hors_sujet", "Hors sujet"
        INDECIS = "indecis", "Indécis"

    occurrence = models.OneToOneField(Occurrence, on_delete=models.CASCADE, related_name="classement")
    classe = models.CharField(max_length=16, choices=Classe.choices)
    justification = models.TextField()
    consignes = models.CharField(max_length=10, help_text="ex. v7")
    empreinte_consignes = models.CharField(max_length=64)
    modele = models.CharField(max_length=60)
    effort = models.CharField(max_length=10)
    corrige = models.BooleanField(default=False, help_text="Classe corrigée par la relecture de l'agent")
    motif_correction = models.TextField(blank=True)


class VolumeMensuel(models.Model):
    chambre = models.CharField(max_length=5, choices=Chambre.choices, default=Chambre.AN)
    legislature = models.ForeignKey(
        Legislature, on_delete=models.PROTECT, null=True, blank=True, help_text="Assemblée seulement"
    )
    mois = models.DateField(help_text="Premier jour du mois")
    mots = models.PositiveIntegerField()
    amendement = models.PositiveIntegerField()
    commission = models.PositiveIntegerField()
    article = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chambre", "legislature", "mois"], name="volume_mensuel_unique", nulls_distinct=False
            )
        ]


class ImportListes(models.Model):
    date = models.DateTimeField(auto_now_add=True)
    consignes = models.CharField(max_length=10)
    occurrences = models.PositiveIntegerField()
    fichiers = models.JSONField(help_text="{nom : empreinte SHA-256}")
    commit = models.CharField(max_length=40, blank=True)
    sources = models.JSONField(
        default=list,
        blank=True,
        help_text="Archives utilisées (Assemblée, Sénat) : adresse, date, MD5 publié et calculé",
    )
    reception = models.JSONField(
        default=dict,
        blank=True,
        help_text="Taux de base de la réception en séance, par législature de l'Assemblée (jalon 5) : "
        "mots tirés, suivis d'applaudissements, de protestations ou exclamations",
    )


class PropositionMot(models.Model):
    """Mot ou expression proposé par un visiteur pour la liste d'attente (formulaire du site, 28/11/2026).

    Jamais publié tel quel : le porteur seul inscrit un mot au registre (docs/jalon3/registre.json).
    Aucune donnée personnelle : ni nom, ni courriel, ni adresse IP (limite de débit : `CompteurPropositions`).
    """

    recue = models.DateTimeField(auto_now_add=True)
    expression = models.CharField(max_length=80)
    liste = models.CharField(max_length=80, help_text="Liste visée, choisie parmi les listes publiées")
    motif = models.TextField(blank=True, max_length=500)

    class Statut(models.TextChoices):
        """« Ajouté » et « refusé » valent « traité » : ni comptés dans les 100 qui ferment le formulaire, ni
        signalés par la revue de nuit (décision du porteur du 07/12/2026 ; avant : booléen `traitee`)."""

        PROPOSE = "propose", "proposé"
        AJOUTE = "ajoute", "ajouté"
        REFUSE = "refuse", "refusé"

    # Statut : changé par le porteur dans l'administration, ou à l'import (mot au registre : « ajouté » ;
    # proposition écartée dans docs/jalon3/propositions-traitees.csv : « refusé »). Au-delà de 100
    # propositions « proposé », le formulaire est fermé (décision du porteur du 28/11/2026).
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.PROPOSE, db_index=True)
    decision = models.CharField(
        max_length=200, blank=True, help_text="précision libre : inscrite, déjà au registre, motif du refus…"
    )

    class Meta:
        ordering = ["-recue"]
        verbose_name = "proposition de mot"
        verbose_name_plural = "propositions de mots"

    def __str__(self):
        return f"{self.expression} ({self.liste})"


class CompteurPropositions(models.Model):
    """Limite de débit du formulaire : envois du jour par empreinte (HMAC de l'adresse et du jour).

    L'empreinte change chaque jour et ne permet pas de retrouver l'adresse ; les lignes des jours passés sont
    effacées au premier envoi du jour. Rien n'est relié aux propositions.
    """

    empreinte = models.CharField(max_length=64)
    jour = models.DateField()
    envois = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["empreinte", "jour"], name="compteur_unique")]
