"""Couche INDICATEURS : définitions versionnées et résultats figés (docs/modele_donnees.md, § 3.4)."""

import uuid

from django.db import models

from collecte.models import Collecte


class DefinitionIndicateur(models.Model):
    """Une définition modifiée = une nouvelle version, jamais une réécriture."""

    code = models.CharField(max_length=10, help_text="I1, I2, I3 ; C1, C3a, C3b, C5, H (jalon 2)")
    version = models.PositiveSmallIntegerField()
    date = models.DateField()
    intitule = models.CharField(max_length=255)
    texte_methode = models.TextField(help_text="Texte publié dans la méthodologie")
    reference_journal = models.CharField(max_length=255, blank=True, help_text="Cadrage, section 9")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["code", "version"], name="definition_version_unique")]
        ordering = ["code", "-version"]

    def __str__(self):
        return f"{self.code} v{self.version}"


class ResultatIndicateur(models.Model):
    class PeriodeType(models.TextChoices):
        LEGISLATURE = "legislature", "Législature"
        ANNEE_PARLEMENTAIRE = "annee_parlementaire", "Année parlementaire"
        SESSION = "session", "Session"
        # Année parlementaire DANS une législature (« 17/2023-2024 ») : une année à cheval sur deux
        # législatures (2021-2022, 2023-2024) n'y compte que la part de la législature
        # (drill-down du Conseil constitutionnel, 05/11/2026)
        LEGISLATURE_ANNEE = "legislature_annee", "Année parlementaire dans une législature"
        # Session dans une législature (« 17/2024-2025/ordinaire ») : niveau année du drill-down (06/11/2026)
        LEGISLATURE_SESSION = "legislature_session", "Session dans une législature"
        # jalon 2 (11/11/2026) : C3a par année de promulgation, C3b par époque de la loi
        ANNEE_PROMULGATION = "annee_promulgation", "Année de promulgation"
        EPOQUE_LOI = "epoque_loi", "Époque de la loi"
        # dissolutions administratives (DS, code public G4, 29/11/2026) : année civile du décret
        ANNEE = "annee", "Année civile"

    class Serie(models.TextChoices):
        # QPC qui ne citent qu'un article de code : deux séries côte à côte (décision du 10/11/2026)
        UNIQUE = "", "Série unique"
        DECISION_CITE_LOI = "decision_cite_loi", "QPC dont la décision cite la loi"
        AVEC_PROBABLES = "avec_rattachements_probables", "Avec les rattachements probables"
        # C3a : écart de la borne haute, toute loi visée par une QPC comptée comme examinée (14/11/2026)
        AVEC_VISEES = "avec_lois_visees", "Avec les lois seulement visées par la décision"

    definition = models.ForeignKey(DefinitionIndicateur, on_delete=models.PROTECT, related_name="resultats")
    periode_type = models.CharField(max_length=20, choices=PeriodeType.choices)
    periode = models.CharField(
        max_length=30, help_text="ex. 17, 2024-2025, 2024-2025/ordinaire, 17/2024-2025"
    )
    ventilation = models.CharField(max_length=60, blank=True, help_text="ex. budgetaire, alinea_3, DC04")
    valeur = models.DecimalField(max_digits=12, decimal_places=4)
    numerateur = models.IntegerField(null=True, blank=True)
    denominateur = models.IntegerField(null=True, blank=True)
    # marge à 95 % par la méthode de Wilson (décision du porteur du 10/11/2026)
    borne_basse = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    borne_haute = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    serie = models.CharField(max_length=30, choices=Serie.choices, blank=True, default="")
    incomplet = models.BooleanField(default=False, help_text="Partie QPC tronquée (lois de moins de 5 ans)")
    date_calcul = models.DateTimeField(auto_now_add=True)
    lot = models.UUIDField(
        db_index=True,
        default=uuid.uuid4,
        help_text="Identifie une exécution du calcul (résultats figés ensemble)",
    )
    collectes = models.ManyToManyField(Collecte, related_name="+", help_text="Collectes utilisées")

    @classmethod
    def dernier(cls, code):
        """Résultat le plus récent d'un indicateur, toutes versions de sa définition (None s'il n'y en a pas).
        Une requête par version, filtrée sur la définition elle-même : l'index « resultat_dernier » sert
        alors le tri (avec une jointure sur le code, PostgreSQL trie tous les résultats ; audit du 13/12/2026,
        P1)."""
        ids = DefinitionIndicateur.objects.filter(code=code).values_list("id", flat=True)
        derniers = [cls.objects.filter(definition_id=i).order_by("-date_calcul").first() for i in ids]
        return max(filter(None, derniers), key=lambda r: r.date_calcul, default=None)

    class Meta:
        indexes = [
            models.Index(fields=["definition", "periode_type", "periode"]),
            # dernier lot d'un indicateur (filtre sur la définition, tri par date décroissant) : sans lui,
            # la recherche trie tous les résultats de l'indicateur et ralentit chaque nuit (audit, P1)
            models.Index(fields=["definition", "-date_calcul"], name="resultat_dernier"),
        ]

    def __str__(self):
        return f"{self.definition} {self.periode} {self.ventilation} = {self.valeur}"
