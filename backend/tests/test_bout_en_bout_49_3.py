"""Du brut réel de l'Assemblée aux chiffres I1 et I2 (audit de qualité du 13/12/2026, B1) : aucun autre test
ne passe par engagements_et_motions, scrutins et _rattacher_scrutins, le cœur des deux premiers indicateurs.
Brut extrait par explorations/fixture_49_3.py (épisodes décrits en tête de ce script)."""

import json
from pathlib import Path

import pytest
from django.utils import timezone

from collecte.enregistrement import empreinte
from collecte.models import Collecte, EnregistrementBrut


def charger_brut():
    lignes = json.loads((Path(__file__).parent / "donnees/brut_49_3.json").read_text(encoding="utf-8"))
    collectes = {}
    for ligne in lignes:
        source = ligne["source"]
        if source not in collectes:
            collectes[source] = Collecte.objects.create(
                source=source, url=f"https://exemple.invalid/{source}", nom_fichier=source, statut="ok",
                message="intégré : essai", date_collecte=timezone.now(),
            )  # fmt: skip
        c = collectes[source]
        EnregistrementBrut.objects.create(
            source=source, identifiant_source=ligne["identifiant_source"], contenu=ligne["contenu"],
            empreinte=empreinte(ligne["contenu"]), premiere_collecte=c, derniere_collecte=c, est_courant=True,
        )  # fmt: skip


@pytest.mark.django_db
def test_du_brut_aux_indicateurs_i1_et_i2():
    from donnees.models import Engagement493, MotionCensure
    from donnees.transformation import transformer
    from indicateurs.calcul import calculer
    from indicateurs.models import ResultatIndicateur

    charger_brut()
    rapport = transformer()
    assert rapport.alertes == []

    # Engagements : texte hôte retrouvé par l'acte « -DGVT » ; budgétaire selon la procédure du texte
    engagements = {
        e.uid: (str(e.date), e.budgetaire, e.lecture, e.dossier_texte.uid)
        for e in Engagement493.objects.select_related("dossier_texte")
    }
    assert engagements == {
        "L17-VD222534": ("2024-12-02", True, "CMP", "DLR5L17N50588"),  # PLFSS 2025
        "L16-VD215458": (
            "2023-09-27",
            False,
            "ANNLEC",
            "DLR5L16N46346",
        ),  # programmation des finances publiques
    }

    # Motions : alinéa, statut, rattachement à l'engagement et au scrutin ; seuil LU dans le scrutin (288 le
    # 04/12/2024, sièges vacants : jamais codé en dur)
    motions = {
        m.identifiant: (
            m.alinea, m.statut, m.engagement.uid if m.engagement else None, m.mode_rattachement_scrutin,
            m.scrutin and (m.scrutin.uid, m.scrutin.seuil, m.scrutin.pour, m.scrutin.sort),
        )
        for m in MotionCensure.objects.select_related("scrutin", "engagement")
    }  # fmt: skip
    assert motions == {
        # adoptée : renversement du Gouvernement le 04/12/2024
        "MIONANR5L17B0638-N2": (
            3,
            "votee",
            "L17-VD222534",
            "vote_ref",
            ("VTANR5L17V519", 288, 331, "adopté"),
        ),
        "MIONANR5L17B0638-N3": (3, "non_votee", "L17-VD222534", "sans_objet", None),
        # sans référence de vote dans le dossier : méthode séquentielle (fenêtre après l'engagement)
        "MIONANR5L16B1675-N18": (
            3,
            "votee",
            "L16-VD215458",
            "sequentiel",
            ("VTANR5L16V2610", 289, 193, "rejeté"),
        ),
        # motion spontanée (49.2)
        "MIONANR5L17-N1": (2, "votee", None, "vote_ref", ("VTANR5L17V1", 289, 197, "rejeté")),
    }

    lot = calculer()
    valeurs = {
        (r.definition.code, r.periode, r.ventilation): int(r.valeur)
        for r in ResultatIndicateur.objects.filter(
            lot_id=lot, definition__code__in=["I1", "I2"], periode_type="legislature"
        ).select_related("definition")
    }
    assert valeurs == {
        ("I1", "16", "total"): 1, ("I1", "16", "autres"): 1, ("I1", "16", "textes_distincts"): 1,
        ("I1", "17", "total"): 1, ("I1", "17", "budgetaire"): 1, ("I1", "17", "textes_distincts"): 1,
        ("I2", "16", "deposees"): 1, ("I2", "16", "deposees_alinea_3"): 1,
        ("I2", "16", "votees"): 1, ("I2", "16", "votees_alinea_3"): 1,
        ("I2", "17", "deposees"): 3,
        ("I2", "17", "deposees_alinea_2"): 1, ("I2", "17", "deposees_alinea_3"): 2,
        ("I2", "17", "votees"): 2, ("I2", "17", "votees_alinea_2"): 1, ("I2", "17", "votees_alinea_3"): 1,
        ("I2", "17", "adoptees"): 1,
    }  # fmt: skip
