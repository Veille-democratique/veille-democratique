"""Couche FAITS : entités normalisées (docs/modele_donnees.md, § 3.2 et 3.3).

Chaque fait garde sa traçabilité (`FaitSource`) : identifiant et lien dans la source primaire,
version brute utilisée, date de dernière vérification. Les liens déduits (et non lus dans la
source) portent leur mode de rattachement.
"""

from datetime import date

from django.db import models

from collecte.models import EnregistrementBrut


class FaitSource(models.Model):
    identifiant_source = models.CharField(max_length=100)
    url_source = models.URLField(max_length=500, blank=True)
    enregistrement_brut = models.ForeignKey(EnregistrementBrut, on_delete=models.PROTECT, related_name="+")
    date_verification = models.DateTimeField()

    class Meta:
        abstract = True


# ---------- Référentiels ----------


class Legislature(models.Model):
    numero = models.PositiveSmallIntegerField(primary_key=True)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.numero}e législature"


class Session(models.Model):
    """Session parlementaire, calculée par la date (donnees/sessions.py)."""

    class Type(models.TextChoices):
        ORDINAIRE = "ordinaire", "Ordinaire"
        EXTRAORDINAIRE = "extraordinaire", "Extraordinaire"

    annee_parlementaire = models.CharField(max_length=9, help_text="ex. 2024-2025")
    type = models.CharField(max_length=15, choices=Type.choices)
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["annee_parlementaire", "type"], name="session_unique")]

    def __str__(self):
        return f"{self.annee_parlementaire} ({self.type})"


class GroupePolitique(FaitSource):
    uid = models.CharField(max_length=20, unique=True, help_text="Organe AN, ex. PO845413")
    libelle = models.CharField(max_length=255)
    libelle_abrege = models.CharField(max_length=40, blank=True)
    couleur = models.CharField(
        max_length=7, blank=True, help_text="Couleur publiée par l'AN (couleurAssociee)"
    )
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    legislature = models.ForeignKey(Legislature, on_delete=models.PROTECT, null=True, blank=True)
    position = models.CharField(
        max_length=20,
        blank=True,
        help_text="Position déclarée publiée par l'AN (positionPolitique : Majoritaire, Minoritaire, "
        "Opposition ; article 19 du règlement), vide si non publiée (17e législature)",
    )

    def __str__(self):
        return self.libelle_abrege or self.libelle


class Gouvernement(FaitSource):
    """Gouvernement (organe AMO30 de type GOUVERNEMENT), nommé comme l'AN le publie (« LECORNU II ») ;
    phase C du plan du 29/11/2026 : contexte des 49.3 et des motions."""

    uid = models.CharField(max_length=20, unique=True, help_text="Organe AN, ex. PO873634")
    nom = models.CharField(max_length=60, help_text="libelleAbrege de l'AN, ex. LECORNU II")
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["date_debut"]

    def __str__(self):
        return self.nom


class Depute(FaitSource):
    """Identité d'un député (AMO30, etatCivil) : liste nominative de la page Composition (05/11/2026)."""

    uid = models.CharField(max_length=20, unique=True, help_text="uid AN de l'acteur, ex. PA793432")
    civilite = models.CharField(max_length=10, blank=True)
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=150)
    nom_tri = models.CharField(max_length=150, blank=True, help_text="Nom de tri publié par l'AN (alpha)")

    def __str__(self):
        return f"{self.prenom} {self.nom}"


class AppartenanceGroupe(FaitSource):
    class Qualite(models.TextChoices):
        MEMBRE = "membre", "Membre"
        APPARENTE = "apparente", "Membre apparenté"
        NON_INSCRIT = "non_inscrit", "Député non-inscrit"

    acteur = models.CharField(max_length=20, help_text="uid AN du député, ex. PA793432")
    groupe = models.ForeignKey(GroupePolitique, on_delete=models.PROTECT, related_name="appartenances")
    qualite = models.CharField(max_length=15, choices=Qualite.choices)
    place_hemicycle = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Numéro de siège du député (mandat AN en cours au début de l'appartenance)",
    )
    circonscription = models.CharField(
        max_length=120, blank=True, help_text="Ex. « Meurthe-et-Moselle (4e) », même mandat que le siège"
    )
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["groupe", "date_debut", "date_fin"])]


# ---------- Composition du Sénat (base des sénateurs, data.senat.fr ; 23/11/2026) ----------


class GroupeSenat(FaitSource):
    """Groupe politique du Sénat, repéré par son code, stable quand le groupe change de nom (UMP = « Les
    Républicains » depuis 2015). Ni couleur ni place dans l'hémicycle : le Sénat n'en publie pas."""

    code = models.CharField(max_length=10, unique=True, help_text="Code du Sénat (grppolcod), ex. SOC")
    abrege = models.CharField(max_length=40, blank=True, help_text="Libellé court actuel, ex. SER")
    libelle = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.abrege or self.code


class LibelleGroupeSenat(FaitSource):
    """Nom d'un groupe du Sénat sur une période (table libgrppol) : le nom à la date choisie est affiché."""

    groupe = models.ForeignKey(GroupeSenat, on_delete=models.CASCADE, related_name="libelles")
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    abrege = models.CharField(max_length=40, blank=True)
    libelle = models.CharField(max_length=255, blank=True)


class Senateur(FaitSource):
    """Identité d'un sénateur (table sen) : liste nominative de la page Composition."""

    matricule = models.CharField(max_length=10, unique=True, help_text="Matricule du Sénat, ex. 86034E")
    civilite = models.CharField(max_length=10, blank=True)
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=150)
    nom_tri = models.CharField(max_length=150, blank=True, help_text="Nom en capitales publié par le Sénat")

    def __str__(self):
        return f"{self.prenom} {self.nom}"


class AppartenanceGroupeSenat(FaitSource):
    """Appartenance datée d'un sénateur à un groupe (table memgrppol), depuis le 21/06/2017."""

    class Qualite(models.TextChoices):
        MEMBRE = "membre", "Membre"
        APPARENTE = "apparente", "Membre apparenté"
        RATTACHE = "rattache", "Membre rattaché"

    senateur = models.ForeignKey(Senateur, on_delete=models.CASCADE, related_name="appartenances")
    groupe = models.ForeignKey(GroupeSenat, on_delete=models.PROTECT, related_name="appartenances")
    qualite = models.CharField(max_length=10, choices=Qualite.choices)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["groupe", "date_debut", "date_fin"])]


# ---------- Travail législatif ----------


class DossierLegislatif(FaitSource):
    uid = models.CharField(max_length=30, unique=True, help_text="ex. DLR5L17N50975")
    titre = models.TextField()
    procedure_code = models.CharField(max_length=10)
    procedure_libelle = models.CharField(max_length=255)
    legislature = models.ForeignKey(Legislature, on_delete=models.PROTECT)
    # G7 (étude des autres procédures, 04/12/2026) : premier acte « le gouvernement déclare l'urgence /
    # engage la procédure accélérée » (AN1-PROCACC ou SN1-PROCACC) ; vide si le dossier n'en a pas
    date_procedure_acceleree = models.DateField(
        null=True, blank=True, help_text="Engagement de la procédure accélérée (article 45, alinéa 2)"
    )
    # révisions de la Constitution (étude du 11/12/2026) : procédure 7 seulement ; lue dans le premier dépôt
    nature_texte = models.CharField(
        max_length=12, blank=True, help_text="Procédure 7 : « projet » (Gouvernement) ou « proposition »"
    )

    def __str__(self):
        return self.uid


class Loi(FaitSource):
    class Nature(models.TextChoices):
        ORDINAIRE = "ordinaire", "Loi ordinaire"
        ORGANIQUE = "organique", "Loi organique"
        FINANCES = "finances", "Loi de finances"
        FINANCEMENT_SS = "financement_ss", "Loi de financement de la sécurité sociale"
        TRAITE = "traite", "Loi autorisant la ratification ou l'approbation d'un traité"
        CONSTITUTIONNELLE = "constitutionnelle", "Loi constitutionnelle"

    class Epoque(models.TextChoices):
        # ventilation de C3b (décision du porteur du 10/11/2026) ; saisine par l'opposition : 29/10/1974
        AVANT_1959 = "avant_1959", "Avant 1959"
        CINQUIEME_AVANT_1974 = "1959_1974", "1959 – 29 octobre 1974"
        DE_1974_A_2009 = "1974_2009", "1974 – 2009"
        DEPUIS_2010 = "depuis_2010", "Depuis 2010"

    # numéro facultatif depuis le jalon 2 : une loi ancienne atteinte en QPC peut n'avoir qu'une date
    # (« loi du 29 juillet 1881 ») ; l'unicité passe alors par cid_legifrance (décision du 11/11/2026)
    numero = models.CharField(max_length=20, unique=True, null=True, blank=True, help_text="ex. 2019-486")
    cid_legifrance = models.CharField(
        max_length=30, unique=True, null=True, blank=True, help_text="ex. JORFTEXT000000877119"
    )
    # loi ancienne absente de Légifrance (loi d'Empire de 1873, lois de 1941) : identifiée par sa date et
    # sourcée par la décision qui la cite (décision du porteur du 14/11/2026, referentiels/lois_anciennes.csv)
    cle_date = models.DateField(
        unique=True, null=True, blank=True, help_text="Loi sans numéro ni identifiant Légifrance : sa date"
    )
    date_promulgation = models.DateField()
    date_publication = models.DateField(null=True, blank=True, help_text="Publication au Journal officiel")
    titre = models.TextField()
    nature = models.CharField(max_length=20, choices=Nature.choices)
    dossier = models.ForeignKey(DossierLegislatif, on_delete=models.PROTECT, null=True, blank=True)
    nor = models.CharField(max_length=20, blank=True)
    url_legifrance = models.URLField(max_length=500, blank=True)
    presente_an = models.BooleanField(default=False)
    presente_dole = models.BooleanField(default=False)
    presente_senat = models.BooleanField(default=False, help_text="Dans promulguees.csv du Sénat")
    hors_periode = models.BooleanField(
        default=False, help_text="Loi antérieure à la période, atteinte en QPC : exclue des dénominateurs"
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(numero__isnull=False)
                | models.Q(cid_legifrance__isnull=False)
                | models.Q(cle_date__isnull=False),
                name="loi_identifiee",
            )
        ]

    @property
    def epoque(self):
        d = self.date_promulgation
        if d.year < 1959:
            return self.Epoque.AVANT_1959
        if d < date(1974, 10, 29):
            return self.Epoque.CINQUIEME_AVANT_1974
        if d.year < 2010:
            return self.Epoque.DE_1974_A_2009
        return self.Epoque.DEPUIS_2010

    def __str__(self):
        return f"Loi n° {self.numero}" if self.numero else f"Loi du {self.date_promulgation:%d/%m/%Y}"


class Theme(models.Model):
    """Thème attribué aux lois par le Sénat (data.senat.fr, promulguees.csv ; 06/11/2026)."""

    libelle = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        ordering = ["libelle"]

    def __str__(self):
        return self.libelle


class LoiTheme(FaitSource):
    """Rattachement d'une loi à un thème du Sénat (par numéro de loi) ; url_source : dossier au Sénat."""

    loi = models.ForeignKey(Loi, on_delete=models.CASCADE, related_name="themes_senat")
    theme = models.ForeignKey(Theme, on_delete=models.PROTECT, related_name="lois")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["loi", "theme"], name="loi_theme_unique")]


class Scrutin(FaitSource):
    uid = models.CharField(max_length=30, unique=True, help_text="ex. VTANR5L17V519")
    numero = models.PositiveIntegerField()
    legislature = models.ForeignKey(Legislature, on_delete=models.PROTECT)
    date = models.DateField()
    session = models.ForeignKey(Session, on_delete=models.PROTECT)
    session_ref_source = models.CharField(
        max_length=20, blank=True, help_text="sessionRef de l'AN (contrôle)"
    )
    type_vote = models.CharField(max_length=10, help_text="MOC, SPO, SPS…")
    titre = models.TextField()
    sort = models.CharField(max_length=20)
    pour = models.PositiveIntegerField()
    contre = models.PositiveIntegerField()
    abstentions = models.PositiveIntegerField()
    seuil = models.PositiveIntegerField(null=True, blank=True, help_text="nbrSuffragesRequis")

    class Meta:
        indexes = [models.Index(fields=["type_vote", "date"])]

    def __str__(self):
        return self.uid


class ScrutinGroupe(models.Model):
    scrutin = models.ForeignKey(Scrutin, on_delete=models.CASCADE, related_name="groupes")
    groupe = models.ForeignKey(GroupePolitique, on_delete=models.PROTECT, related_name="+")
    nombre_membres = models.PositiveIntegerField()
    pour = models.PositiveIntegerField()
    contre = models.PositiveIntegerField()
    abstentions = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["scrutin", "groupe"], name="scrutin_groupe_unique")]


class Engagement493(FaitSource):
    """Engagement de la responsabilité du Gouvernement (article 49, alinéa 3)."""

    uid = models.CharField(max_length=30, unique=True, help_text="uid de l'acte AN, ex. L17-VD222534")
    date = models.DateField()
    declaration = models.CharField(max_length=40, help_text="ex. DECLANR5L17B0638-N0")
    dossier_engagement = models.ForeignKey(
        DossierLegislatif, on_delete=models.PROTECT, related_name="engagements"
    )
    dossier_texte = models.ForeignKey(
        DossierLegislatif,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="engagements_sur_texte",
    )
    lecture = models.CharField(max_length=20, blank=True, help_text="CMP, ANNLEC, ANLDEF…")
    budgetaire = models.BooleanField()
    session = models.ForeignKey(Session, on_delete=models.PROTECT)

    def __str__(self):
        return f"49.3 du {self.date} ({self.declaration})"


class ModeRattachement(models.TextChoices):
    STRUCTUREL = "structurel", "Structurel (imbrication dans la source)"
    VOTE_REF = "vote_ref", "Référence de scrutin dans la source"
    SEQUENTIEL = "sequentiel", "Ordre chronologique (méthode publiée)"
    DOSSIER_DATE = "dossier_date", "Dossier et date (15e législature)"
    SANS_OBJET = "sans_objet", "Sans objet"


class MotionCensure(FaitSource):
    class Statut(models.TextChoices):
        VOTEE = "votee", "Votée"
        NON_VOTEE = "non_votee", "Non votée"
        RETIREE = "retiree", "Retirée"

    identifiant = models.CharField(max_length=40, blank=True, help_text="Vide en 15e législature")
    dossier = models.ForeignKey(DossierLegislatif, on_delete=models.PROTECT, related_name="motions")
    date_depot = models.DateField()
    alinea = models.PositiveSmallIntegerField(
        choices=[(2, "Article 49, alinéa 2"), (3, "Article 49, alinéa 3")]
    )
    statut = models.CharField(max_length=10, choices=Statut.choices)
    engagement = models.ForeignKey(
        Engagement493, on_delete=models.PROTECT, null=True, blank=True, related_name="motions"
    )
    mode_rattachement_engagement = models.CharField(max_length=15, choices=ModeRattachement.choices)
    scrutin = models.OneToOneField(
        Scrutin, on_delete=models.PROTECT, null=True, blank=True, related_name="motion"
    )
    mode_rattachement_scrutin = models.CharField(max_length=15, choices=ModeRattachement.choices)

    def __str__(self):
        return self.identifiant or f"Motion du {self.date_depot}"


class DecisionCC(FaitSource):
    class Issue(models.TextChoices):
        CONFORMITE = "conformite", "Conformité"
        NC_PARTIELLE = "nc_partielle", "Non-conformité partielle"
        NC_TOTALE = "nc_totale", "Non-conformité totale"
        AUTRE = "autre", "Autre (rejet, irrecevabilité, non-lieu…)"

    class NatureQualifiee(models.TextChoices):
        DC01 = "DC01", "Traité (art. 54)"
        DC02 = "DC02", "Règlement d'une assemblée"
        DC03 = "DC03", "Loi organique"
        DC04 = "DC04", "Loi ordinaire"

    class Nature(models.TextChoices):
        DC = "DC", "Contrôle a priori (DC)"
        QPC = "QPC", "Question prioritaire de constitutionnalité"

    ecli = models.CharField(max_length=60, unique=True)
    # 60 caractères : QPC jointes (« 2018-720/721/722/723/724/725/726 », 11/11/2026)
    numero = models.CharField(max_length=60, help_text="Non unique : partagé avec des QPC")
    # QPC dans la même table depuis le jalon 2 (décision du porteur du 11/11/2026)
    nature = models.CharField(max_length=3, choices=Nature.choices, default=Nature.DC)
    nature_qualifiee = models.CharField(
        max_length=4, choices=NatureQualifiee.choices, blank=True, help_text="DC seulement"
    )
    date_saisine = models.DateField(
        null=True, blank=True, help_text="QPC : version de départ du rattachement à la loi d'origine"
    )
    changement_circonstances = models.BooleanField(
        default=False, help_text="QPC : formule « changement des circonstances » repérée (C3b, catégorie 3)"
    )
    date = models.DateField()
    titre = models.TextField(
        blank=True, help_text="Titre de la décision (CONSTIT), ex. intitulé de la loi ou du traité"
    )
    solution_brute = models.CharField(max_length=255)
    issue_principale = models.CharField(max_length=15, choices=Issue.choices)
    reserves = models.BooleanField(default=False)
    declassement_organique = models.BooleanField(default=False)
    effet_differe = models.BooleanField(default=False)
    annexe = models.CharField(
        max_length=40, blank=True, help_text="Décision annexe (récusation, irrecevabilité…), exclue des taux"
    )
    loi = models.ForeignKey(
        Loi,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="decisions",
        help_text="Loi déférée (DC)",
    )
    url_cc = models.URLField(max_length=500, blank=True)
    legislature = models.ForeignKey(Legislature, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.numero} {self.nature_qualifiee or self.nature}"


class Correction(models.Model):
    """Écart justifié entre la valeur publiée par la source et la valeur retenue (publié)."""

    entite = models.CharField(max_length=50, help_text="Nom du modèle, ex. DecisionCC")
    identifiant = models.CharField(max_length=100)
    champ = models.CharField(max_length=50)
    valeur_source = models.TextField()
    valeur_retenue = models.TextField()
    justification = models.TextField()
    preuve = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["entite", "identifiant"])]

    def __str__(self):
        return f"{self.entite} {self.identifiant}.{self.champ}"


# ---------- Jalon 2 : censures, normes, composition du Conseil (docs/modele_donnees.md, § 6) ----------


class Censure(FaitSource):
    """Une conclusion de censure dans les motifs d'une décision (explorations/axe_c_censures.py)."""

    class Motif(models.TextChoices):
        FOND = "fond", "Au fond"
        CAVALIER = "cavalier", "Cavalier législatif"
        CAVALIER_FINANCIER = "cavalier_financier", "Cavalier financier ou social"
        ENTONNOIR = "entonnoir", "Règle de l'entonnoir"
        PROCEDURE = "procedure", "Autre vice de procédure"

    decision = models.ForeignKey(DecisionCC, on_delete=models.CASCADE, related_name="censures")
    rang = models.PositiveSmallIntegerField(help_text="Ordre de la conclusion dans la décision")
    paragraphes = models.CharField(
        max_length=40, blank=True, help_text="Paragraphes du raisonnement, ex. 58-63"
    )
    motif = models.CharField(max_length=20, choices=Motif.choices)
    par_consequence = models.BooleanField(default=False, help_text="Censure « par voie de conséquence »")
    extrait = models.TextField(help_text="Conclusion (900 derniers caractères du raisonnement)")
    regles_version = models.CharField(
        max_length=40, help_text="Version des règles de lecture (repérage, et C5 pour les cavaliers)"
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["decision", "rang"], name="censure_rang_unique")]

    def __str__(self):
        return f"{self.decision.numero} n° {self.rang} ({self.motif})"


class DispositionCensuree(models.Model):
    """Ce que vise une censure : unité de C5 (l'article de la loi déférée) et maillon vers la loi d'origine
    (C1, C3b). Les liens déduits portent leur mode de rattachement."""

    class Rattachement(models.TextChoices):
        DEFEREE = "deferee", "Loi déférée (DC)"
        DECISION_NUMERO = "decision_numero", "Numéro de la loi cité par la décision"
        DECISION_DATE = "decision_date", "Date de la loi citée par la décision"
        HISTORIQUE_LEGIFRANCE = "historique_legifrance", "Historique des versions (rattachement probable)"
        NON_RATTACHE = "non_rattache", "Non rattachée (exclue des ratios)"

    censure = models.ForeignKey(Censure, on_delete=models.CASCADE, related_name="dispositions")
    article = models.CharField(
        max_length=255,
        help_text="DC : numéro dans la loi déférée ; QPC : article tel que la décision le cite",
    )
    mots = models.TextField(blank=True, help_text="Mots censurés, quand la décision les cite")
    au_dispositif = models.BooleanField(help_text="Seules les dispositions au dispositif sont comptées")
    loi_origine = models.ForeignKey(
        Loi, on_delete=models.PROTECT, null=True, blank=True, related_name="dispositions_censurees"
    )
    mode_rattachement = models.CharField(max_length=25, choices=Rattachement.choices)
    ordonnance = models.BooleanField(
        default=False, help_text="Mots issus d'une ordonnance : catégorie à part"
    )
    loi_ratification = models.ForeignKey(
        Loi, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    brut_legifrance = models.ForeignKey(
        EnregistrementBrut,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        help_text="Réponse de l'API Légifrance qui justifie un rattachement par l'historique",
    )

    def __str__(self):
        return f"{self.censure} : article {self.article}"


class SaisineDC(FaitSource):
    """Loi déférée au Conseil avant sa promulgation (C3a, C3b ; décision du porteur du 14/11/2026). Toutes
    les décisions DC de CONSTIT depuis 1959 (élément LOI_DEF, et la loi rattachée des décisions de la
    période), et la colonne « Décision du CC » de la liste des lois promulguées du Sénat : les deux sources
    se complètent."""

    class Origine(models.TextChoices):
        CONSTIT = "constit", "CONSTIT (DILA) ou site du Conseil"
        SENAT = "senat", "Liste des lois promulguées du Sénat"

    loi = models.ForeignKey(Loi, on_delete=models.CASCADE, related_name="saisines_dc")
    origine = models.CharField(max_length=10, choices=Origine.choices)
    decision = models.CharField(
        max_length=60, blank=True, help_text="Numéro de la décision DC ; Sénat : vide (non publié)"
    )
    date_decision = models.DateField(null=True, blank=True)
    solution = models.CharField(max_length=255, blank=True, help_text="Telle que la source la publie")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["loi", "origine", "decision"], name="saisine_dc_unique")
        ]

    def __str__(self):
        return f"{self.loi} déférée ({self.decision or self.origine})"


class LoiCiteeQPC(FaitSource):
    """Loi que désigne une décision QPC depuis 2010, avec ou sans censure (C3a : loi examinée en QPC)."""

    class Mode(models.TextChoices):
        DECISION_NUMERO = "decision_numero", "Citée par son numéro (saisine ou début des motifs)"
        DECISION_DATE = "decision_date", "Citée par sa date (saisine ou début des motifs)"
        VISA = "visa", "Seulement visée par la décision (« Vu la loi n° … »)"

    decision = models.ForeignKey(DecisionCC, on_delete=models.CASCADE, related_name="lois_citees")
    loi = models.ForeignKey(Loi, on_delete=models.CASCADE, related_name="citations_qpc")
    mode = models.CharField(max_length=20, choices=Mode.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["decision", "loi"], name="loi_citee_qpc_unique")]

    def __str__(self):
        return f"{self.decision} cite {self.loi} ({self.mode})"


class FamilleNorme(models.Model):
    """Familles de normes de C1 (docs/jalon2/jalon2-definitions.md, § 2)."""

    numero = models.PositiveSmallIntegerField(primary_key=True)
    libelle = models.CharField(max_length=100)
    dans_h = models.BooleanField(help_text="Familles 1, 2, 3 et 5")

    def __str__(self):
        return f"{self.numero}. {self.libelle}"


class RubriqueTable(models.Model):
    """Rubrique des tables analytiques du Conseil, identifiée par son chemin d'intitulés.

    `cle` : intitulés sans accents, espaces ni ponctuation, sans le titre de premier niveau (certains PDF
    espacent les lettres, et le premier niveau est lu de façon irrégulière ; 11/11/2026). `chemin` : intitulés
    affichés, tels que la table la plus récente les donne. Reconstruite à chaque transformation."""

    cle = models.TextField(unique=True)
    chemin = models.TextField(help_text="Intitulés affichés, du niveau 2 vers le bas, séparés par « › »")
    numero_annee = models.CharField(max_length=40, blank=True, help_text="Numéro dans la dernière table lue")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="enfants"
    )

    def __str__(self):
        return self.chemin


class CorrespondanceRubrique(models.Model):
    """Copie en base de la table de correspondance versionnée du dépôt, qui fait foi (décision du 11/11)."""

    class Origine(models.TextChoices):
        ECRITE = "ecrite", "Écrite dans la table de correspondance"
        DEDUITE = "deduite_du_parent", "Déduite du niveau supérieur (signalée)"

    rubrique = models.OneToOneField(RubriqueTable, on_delete=models.CASCADE, related_name="correspondance")
    famille = models.ForeignKey(FamilleNorme, on_delete=models.PROTECT, related_name="+")
    origine = models.CharField(max_length=20, choices=Origine.choices)
    version = models.CharField(max_length=20)
    date = models.DateField()


class ClassementTable(models.Model):
    """Un passage d'une décision rangé par le Conseil sous une rubrique de ses tables analytiques.

    L'extrait est reproduit sans altération, avec citation du site du Conseil à chaque affichage
    (décision du porteur du 11/11/2026)."""

    decision = models.ForeignKey(DecisionCC, on_delete=models.CASCADE, related_name="classements_tables")
    paragraphes = models.CharField(max_length=40, blank=True)
    rubrique = models.ForeignKey(RubriqueTable, on_delete=models.PROTECT, related_name="classements")
    annee_table = models.PositiveSmallIntegerField()
    extrait = models.TextField()
    brut = models.ForeignKey(EnregistrementBrut, on_delete=models.PROTECT, related_name="+")


class ClassementCensure(models.Model):
    """Famille retenue pour une censure au fond (C1, H)."""

    class Origine(models.TextChoices):
        TABLES = "tables", "Tables analytiques du Conseil"
        PROVISOIRE = "provisoire", "Classement provisoire (règles de lecture)"

    class Departage(models.TextChoices):
        AUCUN = "aucun", "Aucun"
        REGLES = "regles", "Départage par les règles de lecture"
        PAR_DEFAUT = "par_defaut", "Départage par défaut"

    censure = models.OneToOneField(Censure, on_delete=models.CASCADE, related_name="classement")
    famille_principale = models.ForeignKey(FamilleNorme, on_delete=models.PROTECT, related_name="+")
    familles_secondaires = models.ManyToManyField(FamilleNorme, blank=True, related_name="+")
    origine = models.CharField(max_length=15, choices=Origine.choices)
    departage = models.CharField(max_length=15, choices=Departage.choices, default=Departage.AUCUN)
    norme_lue = models.CharField(
        max_length=255, blank=True, help_text="Norme nommée par les règles de lecture"
    )
    regles_version = models.CharField(max_length=20)


class MembreConseil(models.Model):
    """Membre du Conseil constitutionnel (facteur confondant : composition)."""

    class Qualite(models.TextChoices):
        NOMME = "nomme", "Membre nommé"
        DE_DROIT = "de_droit", "Membre de droit"

    nom = models.CharField(max_length=150, unique=True)
    qualite = models.CharField(max_length=10, choices=Qualite.choices)
    autorite_nomination = models.CharField(max_length=60, blank=True)
    date_debut_officielle = models.DateField(null=True, blank=True)
    date_fin_officielle = models.DateField(null=True, blank=True)
    source_officielle = models.URLField(max_length=500)

    def __str__(self):
        return self.nom


class PresenceDecision(models.Model):
    """Membre qui a siégé, lu dans la formule « où siégeaient » de la décision."""

    class Role(models.TextChoices):
        MEMBRE = "", "Membre"
        PRESIDENT = "president", "Président"
        FAISANT_FONCTION = "faisant_fonction", "Exerçant les fonctions de président"

    decision = models.ForeignKey(DecisionCC, on_delete=models.CASCADE, related_name="presences")
    membre = models.ForeignKey(MembreConseil, on_delete=models.PROTECT, related_name="presences")
    # président de la séance, lu dans la même formule (14/11/2026)
    role = models.CharField(max_length=20, choices=Role.choices, blank=True, default="")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["decision", "membre"], name="presence_unique")]


class NominationConseil(FaitSource):
    """Membre du Conseil constitutionnel depuis 1959, lu sur le site du Conseil : page « Les membres depuis
    1959 » (nomination, fonctions) et fiche du membre (parcours, rubriques telles que le Conseil les écrit).
    Étude des nominations du 05/12/2026 (docs/synthese/etude-nominations-conseil.md). `identifiant_source` =
    chemin de la fiche (« /membres/jacques-mezard »)."""

    nom = models.CharField(max_length=150)
    qualite = models.CharField(max_length=10, choices=MembreConseil.Qualite.choices)
    autorite = models.CharField(
        max_length=60,
        blank=True,
        help_text="Autorité de nomination, telle que le Conseil l'écrit ; vide : de droit",
    )
    titulaire = models.CharField(
        max_length=100, blank=True, help_text="Personne qui exerçait l'autorité à la date de nomination"
    )
    date_nomination = models.DateField(null=True, blank=True)
    date_debut = models.DateField(null=True, blank=True, help_text="Entrée en fonction")
    date_fin = models.DateField(null=True, blank=True, help_text="Fin de fonction ; vide : en fonction")
    texte_fonction = models.CharField(max_length=200, help_text="« En fonction du … au … », tel quel")
    texte_nomination = models.CharField(
        max_length=300, blank=True, help_text="« Nommé le … par … », tel quel"
    )
    observation = models.CharField(max_length=300, blank=True)
    fiche = models.JSONField(
        default=list,
        help_text="Rubriques de la fiche : [{rubrique, sous_rubrique, lignes}], dans l'ordre du Conseil",
    )

    class Meta:
        ordering = ["date_debut", "nom"]
        constraints = [
            models.UniqueConstraint(fields=["identifiant_source"], name="nomination_conseil_unique")
        ]

    def __str__(self):
        return self.nom


class VoteCommissionNomination(models.Model):
    """Vote d'une commission des lois sur une nomination au Conseil constitutionnel (article 13, dernier
    alinéa, et article 56 de la Constitution), relevé à la main dans son compte rendu
    (`donnees/referentiels/votes_nominations_conseil.csv`, 05/12/2026). Pas d'enregistrement brut : la
    source est le compte rendu (`url_source`). Nombres vides : audition sans vote (février 2010)."""

    class Chambre(models.TextChoices):
        AN = "an", "Assemblée nationale"
        SENAT = "senat", "Sénat"

    nomination = models.ForeignKey(
        NominationConseil,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="votes_commissions",
        help_text="Nomination que le vote précède ; vide : nouveau mandat que le Conseil ne distingue pas",
    )
    nom = models.CharField(max_length=150, help_text="Personne proposée, telle que le compte rendu l'écrit")
    autorite = models.CharField(max_length=60, help_text="Autorité qui propose la nomination")
    chambre = models.CharField(max_length=5, choices=Chambre.choices)
    date = models.DateField(help_text="Date du vote (ou de l'audition sans vote)")
    votants = models.PositiveSmallIntegerField(null=True, blank=True)
    blancs_nuls = models.PositiveSmallIntegerField(null=True, blank=True)
    exprimes = models.PositiveSmallIntegerField(null=True, blank=True)
    pour = models.PositiveSmallIntegerField(null=True, blank=True)
    contre = models.PositiveSmallIntegerField(null=True, blank=True)
    url_source = models.URLField(max_length=500)
    remarque = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["date", "nom", "chambre"]
        constraints = [
            models.UniqueConstraint(fields=["nom", "date", "chambre"], name="vote_commission_unique")
        ]

    def __str__(self):
        return f"{self.nom} ({self.get_chambre_display()}, {self.date})"


# ---------- Dissolutions administratives (phase D, 29/11/2026 ; docs/synthese/sources.md, fiche 1) ----------


class DecretDissolution(FaitSource):
    """Décret de dissolution d'associations ou de groupements de fait publié au Journal officiel (fonds
    JORF de
    la DILA), depuis 1990. `identifiant_source` = identifiant du texte (JORFTEXT…)."""

    class Fondement(models.TextChoices):
        CSI = "csi", "article L. 212-1 du code de la sécurité intérieure"
        LOI_1936 = "loi_1936", "loi du 10 janvier 1936"
        SPORT = "sport", "article L. 332-18 du code du sport (supporters)"

    nor = models.CharField(max_length=20, blank=True)
    date = models.DateField(help_text="Date du décret")
    date_publication = models.DateField(null=True, blank=True)
    titre = models.TextField()
    fondement = models.CharField(max_length=10, choices=Fondement.choices, help_text="Lu dans les visas")
    alineas = models.CharField(
        max_length=20, blank=True,
        help_text="Alinéas de l'article L. 212-1 invoqués (motifs), ex. « 1,6 » ; vide hors de ce code",
    )  # fmt: skip
    noms_lus = models.BooleanField(
        default=True,
        help_text="Faux si aucun article ne nomme les groupements (décrets anciens) : un seul compté",
    )

    class Meta:
        ordering = ["date", "identifiant_source"]
        constraints = [
            models.UniqueConstraint(fields=["identifiant_source"], name="decret_dissolution_unique")
        ]

    def __str__(self):
        return self.titre


class GroupementDissous(models.Model):
    """Association ou groupement de fait dissous par un décret (unité principale de la série, réponse 1 du
    porteur du 29/11/2026), lu dans l'article qui dit « … est (sont) dissous »."""

    class Nature(models.TextChoices):
        ASSOCIATION = "association", "Association"
        GROUPEMENT = "groupement de fait", "Groupement de fait"
        INCONNUE = "", "Non lue"

    decret = models.ForeignKey(DecretDissolution, on_delete=models.CASCADE, related_name="groupements")
    ordre = models.PositiveSmallIntegerField()
    nom = models.CharField(
        max_length=300, blank=True, help_text="Vide si le décret ne le nomme pas dans un article"
    )
    nature = models.CharField(max_length=20, choices=Nature.choices, blank=True)

    class Meta:
        ordering = ["decret", "ordre"]
        constraints = [models.UniqueConstraint(fields=["decret", "ordre"], name="groupement_dissous_unique")]

    def __str__(self):
        return self.nom or f"groupement non nommé ({self.decret})"


class RecoursDissolution(FaitSource):
    """Décision du Conseil d'État sur un décret de dissolution (open data de la justice administrative, depuis
    le 30/09/2021). Solution lue dans les métadonnées, jamais déduite du texte. `identifiant_source` = nom du
    fichier (DCE_<numéro>_<date>)."""

    class Rattachement(models.TextChoices):
        DATE = "date", "par la date du décret attaqué"
        NOM = "nom", "par la date et le nom du groupement"
        AMBIGU = "ambigu", "plusieurs décrets le même jour, non départagés"

    numero = models.CharField(max_length=20)
    date_lecture = models.DateField()
    formation = models.CharField(max_length=100)
    refere = models.BooleanField(help_text="Décision du juge des référés")
    type_recours = models.CharField(max_length=60, blank=True)
    solution = models.CharField(
        max_length=100, blank=True, help_text="Telle que publiée ; vide si non renseignée"
    )
    ecli = models.CharField(max_length=60, blank=True)
    decrets = models.ManyToManyField(DecretDissolution, related_name="recours")
    rattachement = models.CharField(max_length=10, choices=Rattachement.choices)

    class Meta:
        ordering = ["date_lecture", "numero"]
        constraints = [
            models.UniqueConstraint(fields=["identifiant_source"], name="recours_dissolution_unique")
        ]

    def __str__(self):
        return f"CE n° {self.numero} du {self.date_lecture:%d/%m/%Y}"


# ---------- Ordonnances de l'article 38 (phase D, docs/synthese/sources.md, fiche 2, 29/11/2026) ----------


class ArticleLoiOrdonnances(FaitSource):
    """Article d'une loi publiée au Journal officiel qui ratifie des ordonnances ou habilite le Gouvernement à
    en prendre (fonds JORF de la DILA). `identifiant_source` = identifiant de l'article (JORFARTI…)."""

    loi_cid = models.CharField(max_length=20, help_text="Identifiant de la loi au JO (JORFTEXT…)")
    loi_numero = models.CharField(max_length=20, blank=True)
    loi_date = models.DateField(null=True, blank=True, help_text="Date de la loi (signature)")
    loi_titre = models.TextField(blank=True)
    article = models.CharField(max_length=20, blank=True, help_text="Numéro de l'article")
    habilite = models.BooleanField(
        help_text="L'article autorise le Gouvernement à « prendre par ordonnances » des mesures"
    )
    ratifie = models.BooleanField(
        help_text="Une phrase de l'article dit « est ratifiée » ou « sont ratifiées »"
    )

    class Meta:
        ordering = ["loi_date", "loi_cid", "identifiant_source"]
        constraints = [
            models.UniqueConstraint(fields=["identifiant_source"], name="article_loi_ordonnances_unique")
        ]

    def __str__(self):
        return f"article {self.article} de la loi n° {self.loi_numero}"


class Ordonnance(FaitSource):
    """Ordonnance publiée au Journal officiel (fonds JORF de la DILA), avec sa première ratification expresse
    lue dans un article de loi. `identifiant_source` = identifiant du texte (JORFTEXT…)."""

    class Fondement(models.TextChoices):
        ARTICLE_38 = "38", "article 38 de la Constitution"
        ARTICLE_74_1 = "74-1", "article 74-1 de la Constitution (outre-mer, série à part)"
        AUTRE = "", "autre ou non lu (jamais compté)"

    numero = models.CharField(max_length=20)
    nor = models.CharField(max_length=20, blank=True)
    date = models.DateField(help_text="Date de l'ordonnance")
    date_publication = models.DateField(null=True, blank=True)
    titre = models.TextField()
    fondement = models.CharField(
        max_length=5, choices=Fondement.choices, blank=True, help_text="Lu dans le visa de la Constitution"
    )
    ratification = models.ForeignKey(
        ArticleLoiOrdonnances, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="ordonnances_ratifiees",
        help_text="Premier article de loi qui la ratifie expressément ; vide si non ratifiée",
    )  # fmt: skip

    class Meta:
        ordering = ["date", "numero"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="ordonnance_unique")]

    def __str__(self):
        return f"ordonnance n° {self.numero}"


class ActeRegimeException(FaitSource):
    """Déclaration, prorogation ou fin d'un état d'urgence (loi n° 55-385 du 3 avril 1955) ou d'un état
    d'urgence sanitaire (code de la santé publique), lue dans une phrase d'un article de loi ou de décret du
    fonds JORF (donnees/regimes.py ; docs/synthese/sources.md, fiche 3). `identifiant_source` = identifiant de
    l'article (JORFARTI…), suivi de « #n » pour la n-ième phrase qui porte un acte."""

    class Acte(models.TextChoices):
        DECLARATION = "declaration", "déclaration"
        PROROGATION = "prorogation", "prorogation"
        FIN = "fin", "fin"

    class Regime(models.TextChoices):
        URGENCE = "urgence", "état d'urgence (loi du 3 avril 1955)"
        SANITAIRE = "sanitaire", "état d'urgence sanitaire (série à part)"

    texte_cid = models.CharField(max_length=20, help_text="Identifiant du texte au JO (JORFTEXT…)")
    nature = models.CharField(max_length=20, help_text="LOI ou DECRET")
    numero = models.CharField(max_length=20, blank=True)
    date = models.DateField(null=True, blank=True, help_text="Date du texte (signature)")
    date_publication = models.DateField(null=True, blank=True)
    titre = models.TextField(blank=True)
    article = models.CharField(max_length=20, blank=True, help_text="Numéro de l'article")
    acte = models.CharField(max_length=12, choices=Acte.choices)
    regime = models.CharField(max_length=10, choices=Regime.choices)
    debut = models.DateField(null=True, blank=True, help_text="« à compter du … » (ou la publication)")
    fin = models.DateField(null=True, blank=True, help_text="« jusqu'au … » ou fin de la durée écrite")
    territoire = models.TextField(blank=True, help_text="Complément « sur le territoire … » de la phrase")
    cites = models.JSONField(default=list, help_text="Numéros des décrets et lois cités dans la phrase")
    phrase = models.TextField()

    class Meta:
        ordering = ["date", "texte_cid", "identifiant_source"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="acte_regime_unique")]

    def __str__(self):
        texte = f"{self.nature.lower()} n° {self.numero}"
        return f"{self.get_acte_display()} ({self.get_regime_display()}), {texte}"


# ---------- Registre des actes structurants (étude du 05/12/2026, etude-registre-actes.md) ----------


class ActeStructurant(FaitSource):
    """Loi constitutionnelle ou organique, ou loi ou ordonnance dont un article modifie un texte de la liste
    fixée le 05/12/2026 (donnees/actes.py), publiée au Journal officiel depuis 1990 (fonds JORF de la DILA).
    `identifiant_source` = identifiant du texte (JORFTEXT…)."""

    class Nature(models.TextChoices):
        LOI_CONSTIT = "LOI_CONSTIT", "loi constitutionnelle"
        LOI_ORGANIQUE = "LOI_ORGANIQUE", "loi organique"
        LOI = "LOI", "loi"
        ORDONNANCE = "ORDONNANCE", "ordonnance"

    nature = models.CharField(max_length=15, choices=Nature.choices)
    numero = models.CharField(max_length=20, blank=True)
    date = models.DateField(null=True, blank=True, help_text="Date du texte (signature)")
    date_publication = models.DateField(null=True, blank=True)
    titre = models.TextField(blank=True)

    class Meta:
        ordering = ["date_publication", "numero"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="acte_structurant_unique")]

    def __str__(self):
        return f"{self.get_nature_display()} n° {self.numero}"


class ModificationActe(FaitSource):
    """Texte de la liste modifié par un article d'un acte du registre, avec la proposition qui le modifie,
    citée telle quelle. `identifiant_source` = identifiant de l'article (JORFARTI…), « # », clé du texte."""

    class Cible(models.TextChoices):
        ORD_58_1067 = "58-1067", "ordonnance n° 58-1067 (Conseil constitutionnel)"
        LO_2011_333 = "2011-333", "loi organique n° 2011-333 (Défenseur des droits)"
        LOI_2017_55 = "2017-55", "loi n° 2017-55 (autorités administratives et publiques indépendantes)"
        CODE_ELECTORAL = "code-electoral", "code électoral"
        LOI_88_227 = "88-227", "loi n° 88-227 (transparence financière de la vie politique)"
        CSI = "csi", "code de la sécurité intérieure"
        LOI_55_385 = "55-385", "loi n° 55-385 (état d'urgence)"
        LOI_1901 = "1901", "loi du 1er juillet 1901 (contrat d'association)"
        REUNIONS_1881 = "1881-reunions", "loi du 30 juin 1881 (liberté de réunion)"
        PRESSE_1881 = "1881-presse", "loi du 29 juillet 1881 (liberté de la presse)"
        LOI_86_1067 = "86-1067", "loi n° 86-1067 (liberté de communication)"
        LOI_78_17 = "78-17", "loi n° 78-17 (informatique, fichiers et libertés)"

    acte = models.ForeignKey(ActeStructurant, on_delete=models.CASCADE, related_name="modifications")
    texte_modifie = models.CharField(max_length=15, choices=Cible.choices)
    article = models.CharField(max_length=20, blank=True, help_text="Numéro de l'article qui modifie")
    phrase = models.TextField(help_text="Proposition qui modifie le texte, citée telle quelle")

    class Meta:
        ordering = ["acte", "identifiant_source"]
        constraints = [
            models.UniqueConstraint(fields=["identifiant_source"], name="modification_acte_unique")
        ]

    def __str__(self):
        return f"{self.acte} modifie : {self.get_texte_modifie_display()}"


# ---------- Titres du Journal officiel qui portent un mot du registre des listes (06/12/2026) ----------


class EtapeRevision(FaitSource):
    """Étape d'un dossier de révision de la Constitution (procédure 7 de l'Assemblée ; étude du 11/12/2026,
    donnees/revisions.py) : dépôt, décision d'une assemblée, réunion et décision du Congrès, promulgation,
    retrait. `identifiant_source` = uid du dossier et numéro d'ordre."""

    dossier = models.ForeignKey(DossierLegislatif, on_delete=models.CASCADE, related_name="etapes_revision")
    ordre = models.PositiveSmallIntegerField()
    code = models.CharField(max_length=30, help_text="Code de l'acte (AN1-DEPOT, SN1-DEBATS-DEC, CG22-CONV…)")
    chambre = models.CharField(max_length=40)
    date = models.DateField()
    type = models.CharField(
        max_length=30, help_text="dépôt, décision, réunion du Congrès, promulgation, retrait"
    )
    issue = models.CharField(max_length=120, blank=True, help_text="Libellé de la décision (adopté, rejeté…)")
    scrutin = models.CharField(max_length=30, blank=True, help_text="Identifiant du scrutin de l'Assemblée")
    texte = models.CharField(max_length=40, blank=True, help_text="Texte déposé ou adopté (PRJL…, PION…)")
    url_legifrance = models.URLField(max_length=300, blank=True)

    class Meta:
        ordering = ["dossier", "ordre"]
        constraints = [models.UniqueConstraint(fields=["dossier", "ordre"], name="etape_revision_unique")]

    def __str__(self):
        return f"{self.dossier_id} {self.code} {self.date}"


class TexteRevision(FaitSource):
    """Premier texte déposé d'un dossier de révision de la Constitution (PR 2 du 11/12/2026,
    donnees/revisions.py) : articles de la Constitution qu'il modifie, lus dans son dispositif sur le site de
    l'Assemblée ou du Sénat. `identifiant_source` = identifiant du texte (PIONAN…, PRJLSN…) ; `url_source` =
    sa page."""

    dossier = models.OneToOneField(DossierLegislatif, on_delete=models.CASCADE, related_name="texte_revision")
    articles = models.JSONField(
        default=list, help_text="Articles de la Constitution nommés (« 11 », « 72-4 »)"
    )
    autres = models.JSONField(
        default=list, help_text="Autres parties nommées : titre, Préambule, Charte de l'environnement…"
    )
    dispositif_lu = models.BooleanField(help_text="Faux si le dispositif n'a pas été trouvé dans la page")

    def __str__(self):
        return f"{self.identifiant_source} {', '.join(self.articles)}"


class DecretRevision(FaitSource):
    """Décret publié au Journal officiel qui soumet un texte au référendum ou au Parlement réuni en Congrès,
    ou qui abroge un tel décret (étude du 11/12/2026, donnees/revisions.py). Article de la Constitution lu
    dans les visas quand le fonds les donne. `identifiant_source` = identifiant du texte (JORFTEXT…)."""

    class Type(models.TextChoices):
        CONGRES = "congrès", "Congrès"
        REFERENDUM_REVISION = "référendum (révision)", "Référendum sur une révision de la Constitution"
        REFERENDUM_LOI = "référendum (loi)", "Référendum sur un projet de loi"
        ABROGATION = "abrogation", "Abrogation d'un décret de convocation"

    numero = models.CharField(max_length=30, blank=True)
    date = models.DateField(null=True, blank=True, help_text="Date du décret (signature)")
    date_publication = models.DateField(null=True, blank=True)
    titre = models.TextField()
    type = models.CharField(max_length=25, choices=Type.choices)
    articles_visas = models.JSONField(
        default=list, help_text="Articles de la Constitution cités par les visas"
    )
    fondement = models.CharField(max_length=2, blank=True, help_text="« 89 », « 11 » ou vide (visas muets)")

    class Meta:
        ordering = ["date_publication", "identifiant_source"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="decret_revision_unique")]

    def __str__(self):
        return self.titre[:80]


class DecisionReferendumCC(FaitSource):
    """Décision du Conseil constitutionnel sur un référendum (REF) ou un référendum d'initiative partagée
    (RIP), lue dans CONSTIT (étude du 11/12/2026). Table à part de DecisionCC, que lisent les indicateurs DC
    et QPC. `identifiant_source` = identifiant CONSTIT (CONSTEXT…)."""

    class Nature(models.TextChoices):
        REF = "REF", "Référendum"
        RIP = "RIP", "Référendum d'initiative partagée"

    ecli = models.CharField(max_length=60, blank=True)
    numero = models.CharField(max_length=30)
    nature = models.CharField(max_length=3, choices=Nature.choices)
    date = models.DateField()
    titre = models.TextField()
    solution = models.CharField(max_length=200, blank=True)
    type = models.CharField(max_length=40, help_text="Proclamation des résultats, requête, observations…")
    url_cc = models.URLField(max_length=300, blank=True)

    class Meta:
        ordering = ["date", "numero"]
        constraints = [
            models.UniqueConstraint(fields=["nature", "numero"], name="decision_referendum_unique")
        ]

    def __str__(self):
        return f"{self.numero} {self.nature}"


class TitreJournalOfficiel(FaitSource):
    """Texte publié au Journal officiel depuis 1990 dont le titre porte un mot du registre public des listes
    (donnees/titres_jo.py ; docs/jalon3/titres-journal-officiel.md). Tous les titres trouvés sont gardés,
    avec leur classe relue (docs/jalon3/titres-jo-relecture.csv) ; seuls les emplois d'une expression active
    sont publiés. `identifiant_source` = identifiant du texte (JORFTEXT…)."""

    class Classe(models.TextChoices):
        EMPLOI = "emploi", "emploi"
        HORS_SUJET = "hors sujet", "hors sujet"
        INDECIS = "indécis", "indécis"
        A_RELIRE = "à relire", "à relire"

    nature = models.CharField(max_length=30, help_text="Nature donnée par la DILA (LOI, DECRET, ARRETE…)")
    numero = models.CharField(max_length=30, blank=True)
    date = models.DateField(null=True, blank=True, help_text="Date du texte (signature)")
    date_publication = models.DateField()
    titre = models.TextField()
    mots = models.JSONField(
        default=list, help_text="Mots du registre présents dans le titre : liste, expression"
    )
    classe = models.CharField(max_length=10, choices=Classe.choices)
    raison = models.CharField(max_length=200, blank=True, help_text="Raison d'un classement hors sujet")
    publie = models.BooleanField(help_text="Emploi d'au moins une expression active du registre")

    class Meta:
        ordering = ["date_publication", "identifiant_source"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="titre_jo_unique")]

    def __str__(self):
        return self.titre[:80]


# ---------- Phase E : 49.3 et motions de censure depuis 1958 (fiche 5, 30/11/2026) ----------


class EngagementHistorique(FaitSource):
    """Engagement de la responsabilité du Gouvernement (article 49, alinéa 3) des législatures 1 à 14, lu dans
    la page « depuis 1958 » de l'Assemblée (donnees/historique49.py) ; ensuite : Engagement493."""

    legislature = models.PositiveSmallIntegerField()
    gouvernement = models.CharField(max_length=60, help_text="Premier ministre, tel qu'écrit dans la page")
    texte = models.TextField(help_text="Intitulé et lecture, tels qu'écrits dans la page")
    date = models.DateField()
    budgetaire = models.BooleanField(help_text="Règle sur l'intitulé (loi de finances, sécurité sociale)")

    class Meta:
        ordering = ["date", "identifiant_source"]

    def __str__(self):
        return f"49.3 du {self.date} ({self.gouvernement})"


class MotionHistorique(FaitSource):
    """Motion de censure (article 49, alinéa 2 ou 3) des législatures 1 à 14, lue dans les pages « depuis
    1958 » de l'Assemblée ; ensuite : MotionCensure."""

    alinea = models.PositiveSmallIntegerField(
        choices=[(2, "Article 49, alinéa 2"), (3, "Article 49, alinéa 3")]
    )
    legislature = models.PositiveSmallIntegerField()
    engagement = models.ForeignKey(
        EngagementHistorique, on_delete=models.CASCADE, null=True, blank=True, related_name="motions"
    )
    date_depot = models.DateField()
    date_vote = models.DateField(null=True, blank=True)
    auteurs = models.TextField(blank=True)
    objet = models.TextField(blank=True)
    premier_ministre = models.CharField(max_length=60, blank=True)
    majorite_requise = models.PositiveSmallIntegerField(null=True, blank=True)
    voix_pour = models.PositiveSmallIntegerField(null=True, blank=True)
    adoptee = models.BooleanField()

    class Meta:
        ordering = ["date_depot", "identifiant_source"]

    def __str__(self):
        return f"Motion (49.{self.alinea}) du {self.date_depot}"


class DecisionHistoriqueCC(FaitSource):
    """Décision DC du Conseil constitutionnel (CONSTIT) rendue avant la 12e législature (1959 au 18/06/2002),
    pour la série longue des censures (phase E, fiche 7, donnees/decisions_historiques.py) ; ensuite :
    DecisionCC. Table à part : les indicateurs C1, C3a, C5, H et FC ne la lisent pas."""

    ecli = models.CharField(max_length=60, unique=True)
    numero = models.CharField(max_length=20)
    nature_qualifiee = models.CharField(max_length=4, choices=DecisionCC.NatureQualifiee.choices, blank=True)
    date = models.DateField()
    legislature = models.PositiveSmallIntegerField(help_text="1 à 11 (entre deux : la sortante)")
    titre = models.TextField(blank=True)
    solution_brute = models.CharField(max_length=255)
    issue_principale = models.CharField(max_length=15, choices=DecisionCC.Issue.choices)
    reserves = models.BooleanField(default=False, help_text="Peu fiable avant 1990 (fiche 7, § 3)")
    declassement_organique = models.BooleanField(default=False)
    annexe = models.CharField(max_length=40, blank=True)
    loi_numero = models.CharField(max_length=20, blank=True, help_text="Loi déférée (LOI_DEF)")
    loi_date = models.DateField(null=True, blank=True)
    url_cc = models.URLField(max_length=500, blank=True)

    class Meta:
        ordering = ["date", "numero"]

    def __str__(self):
        return f"{self.numero} DC ({self.date})"


# ---------- Cour européenne des droits de l'homme (jalon CEDH, étape e, 16/12/2026) ----------
# Définitions : docs/synthese/cedh-definitions.md ; libellés des articles : donnees/convention_edh.py.


class ArretCedh(FaitSource):
    """Arrêt de la Cour européenne des droits de l'homme contre la France, lu dans sa fiche HUDOC (règles D1
    à D10). `identifiant_source` = identifiant HUDOC de la version retenue (« 001-… ») ; `url_source` = lien
    direct HUDOC, exigé par la Cour à côté de toute reprise. Un arrêt publié en français et en anglais n'a
    qu'une ligne (même requête, même date : la collecte garde une seule version)."""

    class Formation(models.TextChoices):
        GRANDE_CHAMBRE = "grande chambre", "Grande Chambre"
        CHAMBRE = "chambre", "Chambre"
        COMITE = "comité", "Comité"

    class Categorie(models.TextChoices):
        VIOLATION = "violation", "Au moins une violation"
        NON_VIOLATION = "non-violation", "Aucune violation"
        REGLEMENT = "règlement ou radiation", "Règlement amiable ou radiation"
        AUTRE = "autre", "Autre arrêt (satisfaction équitable, révision, interprétation…)"

    class Statut(models.TextChoices):
        NON_DEFINITIF = "non définitif", "Non définitif"
        DEFINITIF = "définitif", "Définitif"
        RENVOYE = "renvoyé", "Renvoyé en Grande Chambre"

    numeros_requete = models.JSONField(default=list, help_text="Numéros de requête (« 12345/20 »)")
    titre = models.TextField(help_text="Titre de la fiche (« AFFAIRE … c. FRANCE »)")
    date = models.DateField(help_text="Date de l'arrêt : l'année de la série (D4)")
    date_introduction = models.DateField(
        null=True, blank=True, help_text="Date d'introduction de la requête, si la fiche la donne (D10)"
    )
    formation = models.CharField(max_length=15, choices=Formation.choices)
    categorie = models.CharField(
        max_length=25, choices=Categorie.choices, help_text="Classes de la Cour (D2, D5)"
    )
    articles_violes = models.JSONField(
        default=list, help_text="Articles violés, ramenés à l'article (« 8 », « P1-1 ») ; un par article (D3)"
    )
    articles_non_violes = models.JSONField(
        default=list, help_text="Articles sans violation (arrêt mixte : D2)"
    )
    violation_conditionnelle = models.BooleanField(
        default=False, help_text="Violation en cas de renvoi du requérant (D8)"
    )
    conclusion = models.TextField(blank=True, help_text="Conclusion de la fiche, telle qu'écrite")
    ecli = models.CharField(max_length=60, blank=True)
    langue = models.CharField(max_length=3, help_text="Langue de la version retenue (FRE, ENG)")
    statut = models.CharField(max_length=15, choices=Statut.choices, help_text="D7")
    arret_grande_chambre = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="arrets_renvoyes",
        help_text="Arrêt de Grande Chambre qui remplace un arrêt renvoyé (D7)",
    )

    class Meta:
        ordering = ["date", "identifiant_source"]
        constraints = [models.UniqueConstraint(fields=["identifiant_source"], name="arret_cedh_unique")]

    def __str__(self):
        return f"{self.titre} ({self.date})"


class ExecutionCedh(FaitSource):
    """État de l'exécution d'un arrêt contre la France, lu dans sa fiche HUDOC-EXEC (étude, § 6 quater),
    affiché tel que le Conseil de l'Europe le publie. `identifiant_source` = identifiant HUDOC-EXEC
    (« 004-… ») ; lien avec l'arrêt par le numéro de requête."""

    class Surveillance(models.TextChoices):
        STANDARD = "standard", "Surveillance standard"
        SOUTENUE = "soutenue", "Surveillance soutenue"

    arret = models.OneToOneField(ArretCedh, on_delete=models.CASCADE, related_name="execution")
    close = models.BooleanField(help_text="Vrai si une résolution finale a clos la surveillance")
    surveillance = models.CharField(max_length=10, choices=Surveillance.choices, blank=True)
    type_affaire = models.CharField(
        max_length=2, blank=True, help_text="Code publié (L = affaire de référence, R = répétitive…)"
    )
    groupe = models.CharField(
        max_length=255, blank=True, help_text="Groupe d'affaires (« J.M.B. et autres »)"
    )
    date_definitive = models.DateField(
        null=True, blank=True, help_text="Date où l'arrêt est devenu définitif"
    )
    resolution_finale = models.CharField(
        max_length=40, blank=True, help_text="Numéro de la résolution finale"
    )
    date_resolution_finale = models.DateField(null=True, blank=True)
    examens_comite = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Nombre de réunions du Comité des Ministres qui ont examiné l'affaire",
    )

    def __str__(self):
        return f"Exécution {self.identifiant_source} ({'close' if self.close else 'pendante'})"


class StatCedhAnnuelle(models.Model):
    """Une case du tableau annuel de la Cour « Violations par article et par État », ligne France (étude,
    § 6 ter ; lecture : explorations/cedh_violations_par_etat.py) : historique de la série et contrôle des
    fiches. Référentiel versionné (`donnees/referentiels/cedh_violations_france.csv`, lu le 18/12/2026) : pas
    d'enregistrement brut, la source est le PDF de la Cour (`url_source`), comme VoteCommissionNomination."""

    annee = models.PositiveSmallIntegerField()
    colonne = models.CharField(
        max_length=25,
        help_text="Colonne du tableau (« total », « violation », « 8 », « 6_duree », « P1-1 »…)",
    )
    nombre = models.PositiveSmallIntegerField()
    url_source = models.URLField(max_length=500, help_text="Tableau de la Cour (PDF)")

    class Meta:
        ordering = ["annee", "colonne"]
        constraints = [models.UniqueConstraint(fields=["annee", "colonne"], name="stat_cedh_unique")]

    def __str__(self):
        return f"{self.annee} {self.colonne} : {self.nombre}"
