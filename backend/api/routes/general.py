"""Point d'entrée, santé, référentiel des législatures et indicateurs (définitions, résultats, production)."""

from django.http import Http404
from ninja import Router

from api.commun import (
    PUBLIES,
    VERSION,
    _code,
)
from api.schemas import (
    Definition,
    LegislatureSortie,
    ResultatsIndicateur,
    Sante,
)
from donnees.models import (
    Legislature,
)
from indicateurs.models import DefinitionIndicateur, ResultatIndicateur
from indicateurs.registre import trouver

router = Router()


@router.get("/", include_in_schema=False)
def accueil(request):
    """Adresses complètes des points d'entrée, prêtes à ouvrir."""
    # 02/12/2026 : `/api/` répondait 404, et c'est là que ChatGPT s'est arrêté le 28/11 (journal d'accès). Les
    # assistants d'IA n'ouvrent que des adresses écrites en entier : on les écrit ici, avec un filtre de
    # période qui garde les réponses légères (`Indicateur.periode`, dans le registre).
    u = request.build_absolute_uri
    publiees = DefinitionIndicateur.objects.filter(code__in=PUBLIES).order_by("version")
    definitions = {d.code: d.intitule for d in publiees}  # dernière version de chaque indicateur
    return {
        "site": "Veille démocratique, site citoyen non officiel",
        "documentation": u("/api/docs"),
        "openapi": u("/api/openapi.json"),
        "presentation_pour_les_assistants": u("/llms.txt"),
        "catalogue_des_indicateurs": u("/api/indicateurs"),
        "indicateurs": [
            {
                "code": c,
                "intitule": definitions[c],
                "resultats": u(f"/api/indicateurs/{c}?periode_type={trouver(c).periode}"),
                "csv": u(f"/api/export/indicateurs/{c}.csv"),
            }
            for c in PUBLIES
            if c in definitions
        ],
        "faits": {
            "engagements_49_3": u("/api/engagements"),
            "motions_de_censure": u("/api/motions"),
            "decisions_du_conseil_constitutionnel": u("/api/decisions"),
            "listes_de_mots": u("/api/listes/resume"),
            "corrections": u("/api/corrections"),
            "collectes": u("/api/collectes"),
        },
    }


@router.get("/sante", response=Sante, tags=["système"])
def sante(request):
    """Vérifie que l'API répond (supervision)."""
    return {"statut": "ok", "version": VERSION}


@router.get("/legislatures", response=list[LegislatureSortie], tags=["référentiel"])
def legislatures(request):
    """Législatures connues, dates de début et de fin (fin absente pour la législature en cours)."""
    return list(Legislature.objects.order_by("numero"))


@router.get("/indicateurs", response=list[Definition], tags=["indicateurs"])
def indicateurs(request):
    """Définitions en vigueur (dernière version de chaque indicateur), texte de méthode inclus."""
    return [
        DefinitionIndicateur.objects.filter(code=c).first()
        for c in PUBLIES
        if DefinitionIndicateur.objects.filter(code=c).exists()
    ]


@router.get("/indicateurs/{code}", response=ResultatsIndicateur, tags=["indicateurs"])
def indicateur(request, code: str, periode_type: str | None = None, periode: str | None = None):
    """Résultats du dernier calcul de l'indicateur (codes : /api/indicateurs), avec la méthode et les
    collectes utilisées.

    Filtres : `periode_type` (legislature, annee_parlementaire, session, legislature_annee,
    legislature_session) et `periode` (ex. 17, 2024-2025, 17/2024-2025, 17/2024-2025/ordinaire).
    """
    dernier = ResultatIndicateur.dernier(_code(code)) if _code(code) in PUBLIES else None
    if dernier is None:
        raise Http404("Indicateur inconnu ou non calculé")
    valeurs = ResultatIndicateur.objects.filter(lot_id=dernier.lot_id, definition=dernier.definition)
    if periode_type:
        valeurs = valeurs.filter(periode_type=periode_type)
    if periode:
        valeurs = valeurs.filter(periode=periode)
    return {
        "definition": dernier.definition,
        "lot": str(dernier.lot_id),
        "date_calcul": dernier.date_calcul,
        "collectes": list(dernier.lot.collectes.all()),
        "valeurs": list(valeurs.order_by("periode_type", "periode", "ventilation")),
    }


@router.get("/indicateurs/{code}/production", tags=["indicateurs"])
def production(request, code: str):
    """Comment le chiffre est produit : fichiers sources (adresse, MD5, date), volumes bruts, faits retenus
    et écartés, corrections, résultats figés, code Python du calcul tel qu'il est exécuté (version déployée).
    """
    from indicateurs.production import production as parcours

    if trouver(code) is None:
        raise Http404("Indicateur inconnu")
    return parcours(code)
