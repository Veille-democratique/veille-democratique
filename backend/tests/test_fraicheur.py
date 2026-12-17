"""Alerte « source figée » (collecte/fraicheur.py, 16/12/2026)."""

import datetime as dt

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from collecte import fraicheur
from collecte.models import Collecte, Source

pytestmark = pytest.mark.django_db
MAINTENANT = dt.datetime(2026, 12, 16, 4, 40, tzinfo=dt.UTC)


def _collecte(
    publie, source=Source.AN_DOSSIERS, legislature=17, nom="Dossiers_Legislatifs.json.zip", statut="ok"
):
    return Collecte.objects.create(
        source=source,
        legislature=legislature,
        url=f"https://x/{nom}",
        nom_fichier=nom,
        last_modified=publie,
        statut=statut,
    )


@pytest.fixture
def alerte(tmp_path, settings):
    fichier = tmp_path / "alerte.env"
    fichier.write_text("ALERTE_DESTINATAIRE=porteur@exemple.org\n", encoding="utf-8")
    settings.ALERTE_FICHIER = fichier


def test_fichier_recent_rien(alerte):
    _collecte(MAINTENANT - dt.timedelta(hours=27))
    assert fraicheur.signaler(MAINTENANT, sortie=lambda s: None) == 0
    assert mail.outbox == []


def test_courriel_la_nuit_du_seuil_puis_chaque_semaine(alerte):
    _collecte(dt.datetime(2026, 12, 13, 1, 16, tzinfo=dt.UTC))
    lignes = []
    assert fraicheur.signaler(MAINTENANT, sortie=lignes.append) == 1  # 3 jours : premier courriel
    (m,) = mail.outbox
    assert m.subject.isascii() and "source figee depuis 3 jours" in m.subject
    assert "13/12/2026 à 01:16" in m.body
    for jours in (1, 2, 3, 4, 5, 6):  # nuits suivantes : journal seulement
        assert fraicheur.signaler(MAINTENANT + dt.timedelta(days=jours), sortie=lignes.append) == 1
    assert len(mail.outbox) == 1
    fraicheur.signaler(MAINTENANT + dt.timedelta(days=7), sortie=lignes.append)  # rappel
    assert len(mail.outbox) == 2
    assert any(line.startswith("Source figée : Dossiers_Legislatifs.json.zip") for line in lignes)


def test_seule_la_derniere_collecte_reussie_compte(alerte):
    _collecte(MAINTENANT - dt.timedelta(days=5))
    _collecte(MAINTENANT - dt.timedelta(hours=20))  # republié depuis
    _collecte(None, statut="echec")
    assert fraicheur.figees(MAINTENANT) == []


def test_fichiers_non_surveilles_ignores(alerte):
    _collecte(MAINTENANT - dt.timedelta(days=400), legislature=16)  # 16e législature : figée par nature
    _collecte(
        MAINTENANT - dt.timedelta(days=400),
        source=Source.AN_SCRUTINS,
        nom="Scrutins_XV.json.zip",
        legislature=15,
    )
    assert fraicheur.figees(MAINTENANT) == []


def test_verification_informe_sans_echouer(alerte):
    _collecte(timezone.now() - dt.timedelta(days=3, hours=3))
    call_command("verifier_collecte", "--sans-volumes")  # pas de SystemExit
    (m,) = mail.outbox
    assert "Dossiers_Legislatifs.json.zip" in m.body


def test_api_sources_figees(client):
    """Affichage sur le site (17/12/2026) : fichier figé, date de publication, pages touchées."""
    _collecte(timezone.now() - dt.timedelta(days=4, hours=2))
    _collecte(timezone.now() - dt.timedelta(hours=20), source=Source.AN_SCRUTINS, nom="Scrutins.json.zip")
    (f,) = client.get("/api/sources-figees").json()
    assert f["fichier"] == "Dossiers_Legislatifs.json.zip" and f["jours"] == 4 and f["legislature"] == 17
    assert f["pages"]["49-3"].startswith("les engagements") and "motions-de-censure" in f["pages"]
    assert f["manque"]


def test_api_sources_figees_vide(client):
    _collecte(timezone.now() - dt.timedelta(hours=20))
    assert client.get("/api/sources-figees").json() == []
