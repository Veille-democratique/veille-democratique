"""« Comment ce chiffre est produit » : parcours des données et code du calcul de chaque indicateur.

Demande du porteur du 06/11/2026 (transparence) : de la source jusqu'au résultat affiché, avec les volumes
réels lus dans la base à chaque étape, et le code Python **réellement exécuté** (lu dans les modules chargés
par le serveur, avec la version déployée), pour qu'il ne puisse pas différer du code qui produit les chiffres.
"""

import inspect
import textwrap

from django.conf import settings

from collecte.models import EnregistrementBrut
from donnees.models import Correction

from . import calcul
from .models import ResultatIndicateur
from .registre import trouver


def version_deployee() -> str:
    fichier = settings.RACINE_DEPOT / "VERSION"
    return fichier.read_text().strip() if fichier.exists() else "développement"


def _fonction(objet) -> dict:
    lignes, premiere = inspect.getsourcelines(objet)
    return {
        "nom": objet.__qualname__,
        "module": objet.__module__,
        "lignes": f"{premiere}-{premiere + len(lignes) - 1}",
        "source": textwrap.dedent("".join(lignes)).rstrip(),
    }


def production(code: str) -> dict:
    indicateur = trouver(code)
    if indicateur is None:
        raise KeyError(code)
    code, sources = indicateur.code, indicateur.sources
    fichiers = [c for c in calcul.dernieres_collectes() if c.source in sources]
    dernier = ResultatIndicateur.dernier(code)
    resultats = (
        ResultatIndicateur.objects.filter(lot_id=dernier.lot_id, definition=dernier.definition)
        if dernier
        else None
    )
    return {
        "code": code,
        "version": version_deployee(),
        "sources": [
            {
                "source": c.source,
                "fichier": c.nom_fichier,
                "url": c.url_publique,
                "legislature": c.legislature,
                "date_collecte": c.date_collecte,
                "last_modified": c.last_modified,
                "md5_publie": c.md5_publie,
                "md5_calcule": c.md5_calcule,
            }
            for c in sorted(fichiers, key=lambda c: (c.source, c.legislature or 0, c.nom_fichier))
        ],
        "brut": [
            {
                "source": s,
                "courants": EnregistrementBrut.objects.filter(source=s, est_courant=True).count(),
                "versions": EnregistrementBrut.objects.filter(source=s).count(),
            }
            for s in sources
        ],
        "faits": indicateur.volumes(),
        "corrections": Correction.objects.filter(entite__in=indicateur.entites).count(),
        "resultats": {
            "nombre": resultats.count() if resultats is not None else 0,
            "lot": str(dernier.lot_id) if dernier else None,
            "date_calcul": dernier.date_calcul if dernier else None,
            "definition_version": dernier.definition.version if dernier else None,
        },
        "code_source": [_fonction(f) for f in (*indicateur.lecture, indicateur.lignes)],
    }
