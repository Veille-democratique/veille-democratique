"""Transparence : collectes des sources et corrections publiées."""

import datetime as dt

from ninja import Router, Schema

from api.schemas import (
    CorrectionSortie,
)
from donnees.models import (
    Correction,
)

router = Router()


class CollecteReussieSortie(Schema):
    """Dernier téléchargement vérifié d'un fichier dont le dernier est en anomalie (version utilisée)."""

    nom_fichier: str
    url: str

    @staticmethod
    def resolve_url(c) -> str:
        return c.url_publique

    date_collecte: dt.datetime
    md5_publie: str
    md5_calcule: str


class CollecteSortie(Schema):
    source: str
    source_libelle: str  # libellé lisible de la source (le code reste pour les réutilisateurs)

    @staticmethod
    def resolve_source_libelle(c) -> str:
        return c.get_source_display()

    legislature: int | None
    nom_fichier: str
    url: str

    @staticmethod
    def resolve_url(c) -> str:
        return c.url_publique  # dossier du fonds pour la DILA, qui supprime ses archives datées

    date_collecte: dt.datetime
    last_modified: dt.datetime | None
    md5_publie: str
    md5_calcule: str
    statut: str
    message: str
    # Si le dernier téléchargement est en anomalie (demande du porteur du 13/12/2026) : nombre d'anomalies
    # successives (celle-ci comprise) et dernier téléchargement vérifié, dont le site se sert encore
    echecs_successifs: int = 0
    derniere_reussie: CollecteReussieSortie | None = None


@router.get("/collectes", response=list[CollecteSortie], tags=["transparence"])
def collectes(request):
    """Dernière collecte de chaque fichier source (date, MD5 publié et calculé, statut) ; si elle est en
    anomalie, nombre d'anomalies successives et dernier téléchargement vérifié."""
    from collecte.models import Collecte

    dernieres, res = (
        {},
        [],
    )  # fichier -> dernière collecte ; une collecte en anomalie remonte à la dernière vérifiée
    for c in Collecte.objects.order_by("-date_collecte").exclude(source__in=["CONSTIT", "DOLE"]):
        cle = (c.source, c.legislature, c.nom_fichier)
        if cle not in dernieres:
            dernieres[cle] = c
            c.echecs_successifs, c.derniere_reussie = (0, None) if c.statut == "ok" else (1, None)
            res.append(c)
            continue
        d = dernieres[cle]
        if d.statut == "ok" or d.derniere_reussie is not None:
            continue
        if c.statut == "ok":
            d.derniere_reussie = c
        else:
            d.echecs_successifs += 1
    for source in ("CONSTIT", "DOLE"):  # fonds DILA : dernier incrément intégré
        if c := Collecte.objects.filter(source=source, statut="ok").order_by("-date_collecte").first():
            res.append(c)
    return res


class SourceFigeeSortie(Schema):
    source: str
    fichier: str
    legislature: int
    publie_le: dt.datetime
    jours: int
    pages: dict[str, str]
    manque: str


@router.get("/sources-figees", response=list[SourceFigeeSortie], tags=["transparence"])
def sources_figees(request):
    """Fichiers d'habitude republiés chaque nuit par la source, dont la date de publication n'a pas changé
    depuis au moins 3 jours : les faits plus récents manquent aux pages indiquées (17/12/2026)."""
    from collecte import fraicheur

    return fraicheur.etat_public()


@router.get("/corrections", response=list[CorrectionSortie], tags=["transparence"])
def corrections(request):
    """Écarts entre valeurs publiées par les sources et valeurs retenues, avec justification."""
    return Correction.objects.order_by("entite", "identifiant")
