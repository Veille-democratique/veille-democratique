"""Signalement par courriel des rubriques nouvelles des tables du Conseil (donnees/signalements.py)."""

import datetime as dt

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import signalements, tables_cc
from donnees.models import ClassementTable, DecisionCC, Legislature, RubriqueTable

ECRIT = "Principes généraux applicables aux droits et libertés › Garantie des droits › Droit au recours"
DEDUIT = ECRIT + " › Recours nouveau inventé pour le test"
INCONNU = "Titre inconnu des tables › Sous-rubrique"
ANCIEN = "Principes de droit pénal et de procédure pénale › Légalité des délits et des peines"


def _table(annee, il_y_a_heures):
    c = Collecte.objects.create(
        source=Source.CC_TABLES, url=f"https://exemple.org/{annee}.pdf", nom_fichier=f"{annee}", statut="ok"
    )
    Collecte.objects.filter(pk=c.pk).update(date_collecte=timezone.now() - dt.timedelta(hours=il_y_a_heures))
    c.refresh_from_db()
    return EnregistrementBrut.objects.create(
        source=Source.CC_TABLES,
        identifiant_source=f"tables-{annee}",
        empreinte=str(annee) * 16,
        contenu={"annee": annee, "url": c.url, "texte": ""},
        premiere_collecte=c,
        derniere_collecte=c,
    )


def _passage(decision, brut, chemin):
    r, _ = RubriqueTable.objects.get_or_create(
        cle=tables_cc.cle_rubrique(chemin.split(" › ")), defaults={"chemin": chemin}
    )
    ClassementTable.objects.create(
        decision=decision, rubrique=r, annee_table=brut.contenu["annee"], extrait="…", brut=brut
    )


@pytest.fixture
def decision(db):
    brut = _table(2023, il_y_a_heures=24 * 30)
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    d = DecisionCC.objects.create(
        ecli="ECLI:FR:CC:2025:2025.1.QPC",
        numero="2025-1",
        nature=DecisionCC.Nature.QPC,
        date=dt.date(2025, 3, 1),
        solution_brute="Non conformité totale",
        issue_principale=DecisionCC.Issue.NC_TOTALE,
        legislature=leg,
        identifiant_source="x",
        enregistrement_brut=brut,
        date_verification=timezone.now(),
    )
    _passage(d, brut, ANCIEN)
    return d


def test_premiere_integration_non_signalee(decision):
    initiale, rubriques = signalements.rubriques_nouvelles(timezone.now() - dt.timedelta(days=365))
    assert initiale and rubriques == []


def test_rubriques_nouvelles_hors_correspondance_ecrite(decision):
    neuf = _table(2025, il_y_a_heures=1)
    for chemin in (ANCIEN, ECRIT, DEDUIT, INCONNU):
        _passage(decision, neuf, chemin)
    initiale, rubriques = signalements.rubriques_nouvelles(timezone.now() - dt.timedelta(hours=6))
    assert not initiale
    # ANCIEN : déjà vue dans une table plus ancienne ; ECRIT : écrite dans la table de correspondance
    assert [(r["chemin"], r["famille"]) for r in rubriques] == [(DEDUIT, "2"), (INCONNU, None)]
    assert rubriques[0]["decisions"] == ["2025-1 QPC"] and rubriques[0]["annees"] == [2025]
    sujet, corps = signalements.message(rubriques)
    assert sujet.isascii() and "2 rubrique(s)" in sujet
    assert "famille 2 (déduite du niveau supérieur)" in corps and "classement provisoire" in corps


def test_courriel_envoye_par_la_verification(decision, tmp_path, settings):
    fichier = tmp_path / "alerte.env"
    fichier.write_text("ALERTE_DESTINATAIRE=porteur@exemple.org\n", encoding="utf-8")
    settings.ALERTE_FICHIER = fichier
    _passage(decision, _table(2025, il_y_a_heures=1), DEDUIT)
    call_command("verifier_collecte")  # pas d'échec : le signalement informe sans bloquer
    (m,) = mail.outbox
    assert m.to == ["porteur@exemple.org"] and m.from_email == settings.DEFAULT_FROM_EMAIL
    assert DEDUIT in m.body


def test_sans_destinataire_pas_de_courriel(decision, tmp_path, settings):
    settings.ALERTE_FICHIER = tmp_path / "absent.env"
    _passage(decision, _table(2025, il_y_a_heures=1), DEDUIT)
    assert signalements.signaler(timezone.now() - dt.timedelta(hours=6), sortie=lambda s: None) == 1
    assert mail.outbox == []


def test_destinataire_lu_dans_le_fichier(tmp_path):
    f = tmp_path / "alerte.env"
    f.write_text("# commentaire\nALERTE_DESTINATAIRE = 'a@b.org'\n", encoding="utf-8")
    assert signalements.destinataire(f) == "a@b.org"
    assert signalements.destinataire(tmp_path / "rien") is None
