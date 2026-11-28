"""Contraintes de traçabilité du modèle de données."""

import pytest
from django.db import IntegrityError, transaction

from collecte.models import Collecte, EnregistrementBrut, Source


@pytest.fixture
def collecte(db):
    return Collecte.objects.create(
        source=Source.AN_SCRUTINS, url="https://exemple.org/s.zip", nom_fichier="s.zip", statut="ok"
    )


def _brut(collecte, empreinte, courant=True, remplace=None):
    return EnregistrementBrut.objects.create(
        source=Source.AN_SCRUTINS,
        identifiant_source="VTANR5L17V519",
        empreinte=empreinte,
        contenu={"scrutin": {}},
        premiere_collecte=collecte,
        derniere_collecte=collecte,
        est_courant=courant,
        remplace=remplace,
    )


def test_versionnement_brut(collecte):
    v1 = _brut(collecte, "a" * 64)
    v1.est_courant = False
    v1.save()
    v2 = _brut(collecte, "b" * 64, remplace=v1)
    assert v2.remplace == v1 and v1.remplace_par == v2


def test_meme_empreinte_admise_dans_l_historique(collecte):
    """Un objet peut revenir à un contenu déjà publié (A → B → A) : correctif de la revue du 04/11/2026."""
    v1 = _brut(collecte, "a" * 64, courant=False)
    v2 = _brut(collecte, "b" * 64, courant=False, remplace=v1)
    v3 = _brut(collecte, "a" * 64, remplace=v2)
    assert v3.remplace.remplace == v1


def test_une_seule_version_courante(collecte):
    _brut(collecte, "a" * 64)
    with pytest.raises(IntegrityError), transaction.atomic():
        _brut(collecte, "b" * 64)


def test_mcd_a_jour():
    """Le MCD publié (docs/mcd/mcd.dot) est celui que génère le code (demandes du porteur du 07/11 et du
    28/11/2026) : après une modification du modèle, lancer « python manage.py generer_mcd »."""
    from pathlib import Path

    from donnees.management.commands.generer_mcd import generer_dot

    publie = (Path(__file__).resolve().parents[2] / "docs/mcd/mcd.dot").read_text(encoding="utf-8")
    assert publie == generer_dot(), (
        "docs/mcd/mcd.dot n'est plus à jour : lancer « python manage.py generer_mcd »"
    )
