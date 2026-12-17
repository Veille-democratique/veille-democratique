"""Couche PROVENANCE : ce que les sources ont publié, et quand (docs/modele_donnees.md, § 3.1)."""

from django.db import models


class Source(models.TextChoices):
    AN_DOSSIERS = "AN_DOSSIERS", "Assemblée nationale — dossiers législatifs"
    AN_SCRUTINS = "AN_SCRUTINS", "Assemblée nationale — scrutins"
    AN_ACTEURS = "AN_ACTEURS", "Assemblée nationale — acteurs, mandats, organes (AMO30)"
    CONSTIT = "CONSTIT", "DILA — CONSTIT"
    DOLE = "DOLE", "DILA — DOLE"
    SENAT_PROMULGUEES = "SENAT_PROMULGUEES", "Sénat — lois promulguées (thèmes)"
    # composition du Sénat (23/11/2026) : base des sénateurs, groupes et appartenances datées
    SENAT_SENATEURS = "SENAT_SENATEURS", "Sénat — sénateurs et groupes politiques"
    CC_TABLES = "CC_TABLES", "Conseil constitutionnel — tables analytiques"
    LEGIFRANCE = "LEGIFRANCE", "DILA — API Légifrance (PISTE)"
    # décisions de la liste du Conseil absentes de CONSTIT (décision du porteur du 12/11/2026)
    CC_DECISIONS = "CC_DECISIONS", "Conseil constitutionnel — pages des décisions"
    # dissolutions administratives (phase D, 29/11/2026) : décrets « portant dissolution » du Journal
    # officiel et
    # leurs articles, seuls gardés ; décisions du Conseil d'État sur ces décrets
    JORF = "JORF", "DILA — JORF (décrets de dissolution)"
    CE_DECISIONS = "CE_DECISIONS", "Conseil d'État — décisions (données ouvertes)"
    # adresse Légifrance (CETATEXT) des décisions du Conseil d'État sur les dissolutions (demande du
    # porteur du 29/11/2026) : fonds JADE de la DILA, filtré comme le JORF
    JADE = "JADE", "DILA — JADE (décisions du Conseil d'État sur les dissolutions)"
    # ordonnances de l'article 38 (phase D, fiche 2, 29/11/2026) : même fonds que JORF, filtre à part
    # (ordonnances, articles de loi qui les ratifient ou habilitent le Gouvernement à les prendre)
    JORF_ORDONNANCES = "JORF_ORDONNANCES", "DILA — JORF (ordonnances, ratifications et habilitations)"
    # régimes d'exception (phase D, fiche 3, 30/11/2026) : même fonds, filtre à part (articles qui déclarent,
    # prorogent ou font cesser l'état d'urgence ou l'état d'urgence sanitaire)
    JORF_REGIMES = "JORF_REGIMES", "DILA — JORF (état d'urgence et état d'urgence sanitaire)"
    # historique du 49.3 et des motions de censure depuis 1958 (phase E, fiche 5, 30/11/2026) : deux pages
    # tenues par l'Assemblée, seule liste complète avant les données ouvertes (15e législature)
    AN_HISTORIQUE_49 = "AN_HISTORIQUE_49", "Assemblée nationale — 49.3 et motions de censure depuis 1958"
    # nominations au Conseil constitutionnel (étude du 05/12/2026) : page « Les membres depuis 1959 », lue
    # chaque nuit, et fiche de chaque membre, lue une fois
    CC_MEMBRES = "CC_MEMBRES", "Conseil constitutionnel — membres depuis 1959 et leurs fiches"
    # registre des actes structurants (étude du 05/12/2026) : même fonds JORF, filtre à part (lois
    # constitutionnelles et organiques, articles de loi ou d'ordonnance qui modifient un texte de la liste)
    JORF_ACTES = "JORF_ACTES", "DILA — JORF (registre des actes structurants)"
    # titres du Journal officiel qui portent un mot du registre des listes (étude du 06/12/2026) : même fonds
    # JORF, filtre à part (versions des textes publiés depuis 1990)
    JORF_TITRES = "JORF_TITRES", "DILA — JORF (titres qui portent un mot des listes de mots)"
    # révisions de la Constitution et référendums (étude du 11/12/2026) : même fonds JORF, filtre à part
    # (décrets qui soumettent un texte au référendum ou au Congrès)
    JORF_REVISIONS = "JORF_REVISIONS", "DILA — JORF (décrets de référendum et de convocation du Congrès)"
    # textes déposés des révisions de la Constitution (11/12/2026) : page du premier texte de chaque dossier
    # de la procédure 7, sur le site de l'Assemblée ou du Sénat, lue une fois (articles de la Constitution
    # visés)
    TEXTES_REVISION = (
        "TEXTES_REVISION",
        "Assemblée nationale et Sénat — textes déposés des révisions de la Constitution",
    )
    # Cour européenne des droits de l'homme (jalon CEDH, étape f, 17/12/2026) : arrêts contre la France,
    # listés par les flux RSS de HUDOC et lus un par un ; exécution de chaque arrêt de violation (HUDOC-EXEC)
    CEDH_ARRETS = "CEDH_ARRETS", "Cour européenne des droits de l'homme — arrêts contre la France (HUDOC)"
    CEDH_EXECUTION = "CEDH_EXECUTION", "Conseil de l'Europe — exécution des arrêts (HUDOC-EXEC)"


class Collecte(models.Model):
    """Un téléchargement d'un fichier source."""

    class Statut(models.TextChoices):
        OK = "ok", "OK"
        ECHEC = "echec", "Échec"
        MD5_DISCORDANT = "md5_discordant", "MD5 discordant"

    source = models.CharField(max_length=20, choices=Source.choices)
    legislature = models.PositiveSmallIntegerField(null=True, blank=True)
    url = models.URLField(max_length=500)
    nom_fichier = models.CharField(max_length=255)
    date_collecte = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(null=True, blank=True, help_text="En-tête HTTP Last-Modified")
    md5_publie = models.CharField(max_length=32, blank=True, help_text="MD5 annoncé par la source (AN)")
    md5_calcule = models.CharField(max_length=32, blank=True)
    taille = models.BigIntegerField(null=True, blank=True)
    chemin_local = models.CharField(max_length=500, blank=True, help_text="Archive conservée hors Git")
    statut = models.CharField(max_length=20, choices=Statut.choices)
    message = models.TextField(blank=True, help_text="Détail en cas d'échec")

    class Meta:
        ordering = ["-date_collecte"]
        indexes = [models.Index(fields=["source", "date_collecte"])]

    def __str__(self):
        return f"{self.source} {self.nom_fichier} ({self.date_collecte:%Y-%m-%d %H:%M})"

    @property
    def url_publique(self) -> str:
        """Adresse durable à afficher : la DILA supprime ses archives datées (incréments et anciens stocks,
        constaté le 09/11/2026) ; on renvoie alors au dossier du fonds, le nom du fichier restant affiché.
        L'API Légifrance n'a pas d'adresse lisible par un visiteur : on renvoie au site Légifrance."""
        from .sources import FONDS_DILA, SOURCES_SANS_FICHIER

        return SOURCES_SANS_FICHIER.get(self.source) or FONDS_DILA.get(self.source, self.url)


class EnregistrementBrut(models.Model):
    """Un objet source (dossier, scrutin, décision…) dans une version donnée.

    Une nouvelle version n'est créée que si l'empreinte du contenu change ; sinon on met
    seulement à jour `derniere_collecte` (date de dernière vérification).
    """

    source = models.CharField(max_length=20, choices=Source.choices)
    identifiant_source = models.CharField(max_length=100)
    empreinte = models.CharField(max_length=64, help_text="SHA-256 du contenu normalisé")
    contenu = models.JSONField()
    premiere_collecte = models.ForeignKey(Collecte, on_delete=models.PROTECT, related_name="+")
    derniere_collecte = models.ForeignKey(Collecte, on_delete=models.PROTECT, related_name="+")
    remplace = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="remplace_par",
        help_text="Version précédente du même objet",
    )
    est_courant = models.BooleanField(default=True, help_text="Dernière version connue")

    class Meta:
        # Pas d'unicité sur (source, identifiant, empreinte) : un objet peut revenir à un contenu déjà publié
        # (A → B → A, par exemple un ordre de liste inversé puis rétabli) ; l'historique le conserve tel quel.
        constraints = [
            models.UniqueConstraint(
                fields=["source", "identifiant_source"],
                condition=models.Q(est_courant=True),
                name="brut_une_version_courante",
            ),
        ]
        indexes = [models.Index(fields=["source", "identifiant_source"])]

    def __str__(self):
        return f"{self.source}:{self.identifiant_source} [{self.empreinte[:8]}]"
