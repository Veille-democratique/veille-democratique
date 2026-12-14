"""Volumes de fin de nuit (audit de qualité du 13/12/2026, X5) : la collecte était vérifiée, pas les faits.

Chaque nuit, `verifier_collecte` compte les lignes de chaque table des faits (applications `donnees` et
`listes`), les occurrences des listes rattachées à un groupe et les résultats du dernier lot de calcul, puis
compare ces comptes à ceux de la nuit précédente (fichier JSON à côté des archives brutes, réécrit chaque
nuit). Une baisse nette fait échouer la tâche : le courriel d'échec (observatoire-alerte@) donne la liste.

Baisse nette : un compte non nul qui tombe à zéro, ou qui perd plus de 10 % et au moins 5 lignes. Les hausses
et les tables nouvelles (sans compte la veille) ne sont jamais signalées.
"""

import json
from pathlib import Path

from django.apps import apps
from django.conf import settings

SEUIL = 0.10  # part perdue au-delà de laquelle une baisse est signalée
MINIMUM = 5  # lignes perdues au moins (une petite table qui perd 1 ligne sur 3 n'est pas une panne)


# tables qui ne sont pas des faits : compteurs du formulaire (effacés chaque jour), propositions (traitées)
HORS_FAITS = {"CompteurPropositions", "PropositionMot"}


def fichier_par_defaut() -> Path:
    return Path(settings.DONNEES_BRUTES_DIR) / "volumes-nuit.json"


def comptes() -> dict[str, int]:
    """Nombre de lignes par table des faits, et deux comptes dérivés."""
    from indicateurs.models import LotCalcul, ResultatIndicateur
    from listes.models import Occurrence

    res = {
        f"{m._meta.app_label}.{m.__name__}": m.objects.count()
        for nom in ("donnees", "listes")
        for m in apps.get_app_config(nom).get_models()
        if m.__name__ not in HORS_FAITS
    }
    res["listes.Occurrence avec groupe"] = Occurrence.objects.exclude(groupe=None).count()
    dernier = LotCalcul.objects.order_by("-date_calcul").values_list("id", flat=True).first()
    res["indicateurs.ResultatIndicateur du dernier lot"] = (
        ResultatIndicateur.objects.filter(lot_id=dernier).count() if dernier else 0
    )
    return res


def baisses(precedents: dict[str, int], actuels: dict[str, int]) -> list[str]:
    """Baisses nettes d'une nuit à l'autre, en phrases ; liste vide si tout va bien."""
    res = []
    for nom, avant in sorted(precedents.items()):
        if nom not in actuels or avant <= 0:
            continue  # table retirée du code, ou vide la veille
        apres = actuels[nom]
        if apres == 0 or (apres < avant * (1 - SEUIL) and avant - apres >= MINIMUM):
            res.append(f"{nom} : {avant} → {apres} ({(apres - avant) / avant:+.0%})")
    return res


def verifier(fichier: Path | None = None, sortie=print) -> list[str]:
    """Compare les comptes de cette nuit à ceux de la nuit précédente, puis enregistre ceux de cette nuit.
    Renvoie les baisses nettes (liste vide la première nuit)."""
    fichier = fichier or fichier_par_defaut()
    actuels = comptes()
    try:
        precedents = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        precedents = None
    fichier.write_text(json.dumps(actuels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    if precedents is None:
        sortie(f"Volumes : première mesure, {len(actuels)} comptes enregistrés ({fichier})")
        return []
    trouvees = baisses(precedents, actuels)
    if trouvees:
        sortie(f"Volumes : {len(trouvees)} baisse(s) nette(s) depuis la nuit précédente :")
        for b in trouvees:
            sortie(f"  {b}")
    else:
        sortie(f"Volumes : {len(actuels)} comptes, aucune baisse nette depuis la nuit précédente")
    return trouvees
