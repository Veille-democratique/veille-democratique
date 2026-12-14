"""Volumes de fin de nuit (audit de qualité du 13/12/2026, X5)."""

import json

import pytest
from django.core.management import call_command
from django.utils import timezone

from collecte.models import Collecte, Source
from donnees import volumes


def test_baisses_nettes_seulement():
    avant = {"a": 1000, "b": 1000, "c": 3, "d": 50, "e": 0, "f": 10}
    apres = {"a": 950, "b": 800, "c": 2, "d": 0, "e": 0, "g": 5}
    assert volumes.baisses(avant, apres) == ["b : 1000 → 800 (-20%)", "d : 50 → 0 (-100%)"]
    # a : -5 % ; c : moins de 5 lignes ; e : vide la veille ; f : table retirée ; g : nouvelle
    assert volumes.baisses(apres, avant) == []  # hausses


@pytest.mark.django_db
def test_premiere_nuit_puis_baisse(tmp_path):
    fichier = tmp_path / "v.json"
    assert volumes.verifier(fichier, sortie=lambda _: None) == []
    comptes = json.loads(fichier.read_text())
    assert "donnees.DecisionCC" in comptes and "listes.Occurrence avec groupe" in comptes
    assert "listes.CompteurPropositions" not in comptes
    comptes["donnees.DecisionCC"] = 100  # la veille : 100 décisions, aujourd'hui aucune
    fichier.write_text(json.dumps(comptes))
    assert volumes.verifier(fichier, sortie=lambda _: None) == ["donnees.DecisionCC : 100 → 0 (-100%)"]
    assert json.loads(fichier.read_text())["donnees.DecisionCC"] == 0  # comptes du jour enregistrés


@pytest.mark.django_db
def test_verifier_collecte_echoue_sur_une_baisse():
    Collecte.objects.create(
        source=Source.AN_SCRUTINS, legislature=17, url="https://x/s.zip", nom_fichier="s.zip", statut="ok",
        date_collecte=timezone.now(),
    )  # fmt: skip
    call_command("verifier_collecte")  # première mesure
    fichier = volumes.fichier_par_defaut()
    comptes = json.loads(fichier.read_text())
    comptes["donnees.Loi"] = 40
    fichier.write_text(json.dumps(comptes))
    with pytest.raises(SystemExit):
        call_command("verifier_collecte")
    call_command("verifier_collecte")  # nuit suivante : comptes du jour enregistrés, plus d'alerte
    call_command("verifier_collecte", sans_volumes=True)


@pytest.mark.django_db
def test_empreintes_du_formulaire_effacees_chaque_nuit():
    """Audit du 13/12/2026, O2 : la page promet « jusqu'au lendemain » ; avant, il fallait un nouvel envoi."""
    import datetime as dt

    from listes.models import CompteurPropositions

    Collecte.objects.create(
        source=Source.AN_SCRUTINS, legislature=17, url="https://x/s.zip", nom_fichier="s.zip", statut="ok",
        date_collecte=timezone.now(),
    )  # fmt: skip
    aujourdhui = timezone.localdate()
    CompteurPropositions.objects.create(empreinte="a", jour=aujourdhui - dt.timedelta(days=1), envois=2)
    CompteurPropositions.objects.create(empreinte="b", jour=aujourdhui, envois=1)
    call_command("verifier_collecte")
    assert list(CompteurPropositions.objects.values_list("empreinte", flat=True)) == ["b"]
