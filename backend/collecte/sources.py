"""Catalogue des fichiers sources du premier jalon (docs/sources/)."""

from dataclasses import dataclass

from .models import Source

AN = "https://data.assemblee-nationale.fr"
DILA = "https://echanges.dila.gouv.fr/OPENDATA"
# Thèmes des lois attribués par le Sénat (docs/sources/senat_themes.md, décision du porteur du 06/11/2026) :
# fichier CSV mis à jour chaque nuit, sans MD5 publié
SENAT_PROMULGUEES = "https://data.senat.fr/data/dosleg/promulguees.csv"
FICHIERS_SENAT = [SENAT_PROMULGUEES]
# Composition du Sénat (23/11/2026, docs/sources/senat_comptes_rendus.md) : base des sénateurs, dump
# PostgreSQL d'environ 9 Mo refait chaque nuit, sans MD5 publié ;
# seuls les objets qui changent sont versionnés
SENAT_SENATEURS = "https://data.senat.fr/data/senateurs/export_sens.zip"
BASES_SENATEURS = [SENAT_SENATEURS]
# Adresses des fiches des sénateurs, telles que le Sénat les publie dans ses deux listes (sénateurs en
# fonction et anciens sénateurs de la Ve République) : elles ne se déduisent pas sûrement des noms de la base
# (23/11/2026)
LISTES_SENATEURS = [
    "https://www.senat.fr/senateurs/senatl.html",
    "https://www.senat.fr/anciens-senateurs-5eme-republique/senatl.html",
]
# Tables analytiques du Conseil constitutionnel (jalon 2, docs/sources/tables_cc.md) : un PDF par année,
# repéré par le plan du site du Conseil (collecte/site_cc.py)
TABLES_CC_DEBUT = 2010  # période du jalon 2


@dataclass(frozen=True)
class FichierAN:
    """Archive zip de l'AN : URL du fichier et page qui publie son MD5."""

    source: str
    legislature: int | None
    url: str
    page_md5: str

    @property
    def nom_fichier(self) -> str:
        return self.url.rsplit("/", 1)[-1]


FICHIERS_AN = [
    FichierAN(
        Source.AN_DOSSIERS,
        17,
        f"{AN}/static/openData/repository/17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip",
        f"{AN}/travaux-parlementaires/dossiers-legislatifs",
    ),
    FichierAN(
        Source.AN_DOSSIERS,
        16,
        f"{AN}/static/openData/repository/16/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip",
        f"{AN}/archives-16e/dossiers-legislatifs",
    ),
    FichierAN(
        Source.AN_DOSSIERS,
        15,
        f"{AN}/static/openData/repository/15/loi/dossiers_legislatifs/Dossiers_Legislatifs_XV.json.zip",
        f"{AN}/archives-anterieures/archives-15e/dossiers-legislatifs",
    ),
    FichierAN(
        Source.AN_SCRUTINS,
        17,
        f"{AN}/static/openData/repository/17/loi/scrutins/Scrutins.json.zip",
        f"{AN}/travaux-parlementaires/votes",
    ),
    FichierAN(
        Source.AN_SCRUTINS,
        16,
        f"{AN}/static/openData/repository/16/loi/scrutins/Scrutins.json.zip",
        f"{AN}/archives-16e/votes",
    ),
    FichierAN(
        Source.AN_SCRUTINS,
        15,
        f"{AN}/static/openData/repository/15/loi/scrutins/Scrutins_XV.json.zip",
        f"{AN}/archives-anterieures/archives-15e/scrutins",
    ),
    FichierAN(
        Source.AN_ACTEURS,
        None,
        f"{AN}/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/"
        "AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip",
        f"{AN}/acteurs/historique-des-deputes",
    ),
]

# Historique du 49.3 et des motions de censure (phase E, fiche 5, 30/11/2026) : deux pages HTML de
# l'Assemblée, relues chaque nuit (100 Ko chacune) ; seules les législatures 1 à 14 sont retenues dans
# les faits
_HISTORIQUE = "https://www.assemblee-nationale.fr/dyn/engagements_responsabilite-motions_censures"
PAGES_HISTORIQUE_49 = {
    "49-3": f"{_HISTORIQUE}/engagements-de-responsabilite-du-gouvernement-et-motions-de-censure-depuis-1958",
    "49-2": f"{_HISTORIQUE}/motions-de-censure-depuis-1958",
}

# Fonds DILA : un stock global (Freemium_<fonds>_global_*.tar.gz) puis des incréments datés.
FONDS_DILA = {
    Source.CONSTIT: f"{DILA}/CONSTIT/",
    Source.DOLE: f"{DILA}/DOLE/",
    # Journal officiel (29/11/2026) : seuls les décrets de dissolution sont gardés ; stock de 1,7 Go lu en
    # flux puis
    # supprimé, comme chaque archive quotidienne (docs/synthese/sources.md, fiche 1, § 2)
    Source.JORF: f"{DILA}/JORF/",
    # Jurisprudence administrative (29/11/2026) : seules les décisions du Conseil d'État sur une dissolution
    # sont gardées, pour leur adresse sur Légifrance ; stock de 1,2 Go lu en flux puis supprimé
    Source.JADE: f"{DILA}/JADE/",
    # Ordonnances (29/11/2026, fiche 2) : le même fonds, relu avec son propre filtre (stock intégré une fois,
    # puis les incréments quotidiens, quelques Mo)
    Source.JORF_ORDONNANCES: f"{DILA}/JORF/",
    # Régimes d'exception (30/11/2026, fiche 3) : le même fonds, relu avec son propre filtre
    Source.JORF_REGIMES: f"{DILA}/JORF/",
    # Registre des actes structurants (05/12/2026) : le même fonds, relu avec son propre filtre
    Source.JORF_ACTES: f"{DILA}/JORF/",
    # Titres qui portent un mot du registre des listes (06/12/2026) : le même fonds, son propre filtre
    Source.JORF_TITRES: f"{DILA}/JORF/",
    # Décrets de référendum et de convocation du Congrès (11/12/2026) : le même fonds, son propre filtre
    Source.JORF_REVISIONS: f"{DILA}/JORF/",
}
# Fonds dont l'archive est supprimée après intégration (seul un filtre en est gardé dans le brut)
FONDS_FILTRES = {
    Source.JORF, Source.JADE, Source.JORF_ORDONNANCES, Source.JORF_REGIMES, Source.JORF_ACTES,
    Source.JORF_TITRES, Source.JORF_REVISIONS,
}  # fmt: skip
# Décisions du Conseil d'État en open data : une archive zip par mois (DCE/AAAA/MM/CE_AAAAMM.zip), depuis 2021
CE_DECISIONS = "https://opendata.justice-administrative.fr/DCE/"

# Adresse publique d'une source sans fichier à télécharger (16/11/2026, alerte de observatoire-liens) : l'API
# Légifrance (PISTE) répond 400 à une simple visite ; le site cite donc Légifrance, comme l'exige la licence
SOURCES_SANS_FICHIER = {
    Source.LEGIFRANCE: "https://www.legifrance.gouv.fr/",
    # Textes déposés des révisions (11/12/2026) : une page par texte, sur le site de l'Assemblée ou du Sénat,
    # sans page commune. L'adresse enregistrée jusqu'au 14/12/2026 (« …/dyn/docs/.raw ») répondait 404 et
    # faisait échouer le contrôle des liens chaque dimanche (signalé par la session VPS le 14/12/2026).
    Source.TEXTES_REVISION: "https://www.assemblee-nationale.fr/",
    # CEDH (17/12/2026) : requêtes de recherche et flux RSS, sans adresse à montrer ; le site renvoie à
    # l'accueil de chaque base, et chaque arrêt porte son lien direct
    Source.CEDH_ARRETS: "https://hudoc.echr.coe.int/",
    Source.CEDH_EXECUTION: "https://hudoc.exec.coe.int/",
}
