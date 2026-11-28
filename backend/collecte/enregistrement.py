"""Enregistrement versionné des objets bruts (EnregistrementBrut).

Règle : une nouvelle version n'est créée que si l'empreinte du contenu change ; sinon seule la
date de dernière vérification (`derniere_collecte`) est mise à jour.
"""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass

from django.db import transaction

from .models import Collecte, EnregistrementBrut

TAILLE_LOT = 1000


def empreinte(contenu: dict) -> str:
    canonique = json.dumps(contenu, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonique.encode("utf-8")).hexdigest()


@dataclass
class Bilan:
    nouveaux: int = 0
    modifies: int = 0
    inchanges: int = 0

    def __str__(self):
        return f"intégré : {self.nouveaux} nouveaux, {self.modifies} modifiés, {self.inchanges} inchangés"


def enregistrer(collecte: Collecte, objets: Iterable[tuple[str, dict]]) -> Bilan:
    bilan = Bilan()
    courants = {
        e.identifiant_source: e
        for e in EnregistrementBrut.objects.filter(source=collecte.source, est_courant=True).only(
            "id", "identifiant_source", "empreinte"
        )
    }
    # Lot indexé par identifiant : si une archive contient deux fois le même objet, la dernière occurrence
    # l'emporte (deux versions « courantes » du même objet violeraient la contrainte d'unicité).
    lot: dict[str, tuple[str, dict, str]] = {}

    def vider():
        _traiter_lot(collecte, list(lot.values()), courants, bilan)
        lot.clear()

    for identifiant, contenu in objets:
        lot[identifiant] = (identifiant, contenu, empreinte(contenu))
        if len(lot) >= TAILLE_LOT:
            vider()
    vider()
    return bilan


@transaction.atomic
def _traiter_lot(collecte, lot, courants, bilan):
    inchanges, anciens, nouveaux = [], [], []
    for identifiant, contenu, hachage in lot:
        actuel = courants.get(identifiant)
        if actuel and actuel.empreinte == hachage:
            inchanges.append(actuel.id)
            bilan.inchanges += 1
            continue
        if actuel:
            anciens.append(actuel)
            bilan.modifies += 1
        else:
            bilan.nouveaux += 1
        nouveaux.append(
            EnregistrementBrut(
                source=collecte.source,
                identifiant_source=identifiant,
                empreinte=hachage,
                contenu=contenu,
                premiere_collecte=collecte,
                derniere_collecte=collecte,
                remplace=actuel,
            )
        )
    if inchanges:
        EnregistrementBrut.objects.filter(id__in=inchanges).update(derniere_collecte=collecte)
    if anciens:
        # Libère la contrainte « une seule version courante » avant d'insérer les nouvelles.
        EnregistrementBrut.objects.filter(id__in=[a.id for a in anciens]).update(est_courant=False)
    for cree in EnregistrementBrut.objects.bulk_create(nouveaux):
        courants[cree.identifiant_source] = cree
