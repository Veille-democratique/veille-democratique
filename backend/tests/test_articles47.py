"""Articles 47 et 47-1 : ordonnances budgétaires lues dans le Journal officiel (page du 49.3)."""
# ruff: noqa: E501

import datetime as dt

from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.models import Ordonnance


def _ordonnance(brut, n, date, titre, fondement=""):
    return Ordonnance.objects.create(
        numero=n, date=date, titre=titre, fondement=fondement, identifiant_source=f"JORFTEXT{n}",
        url_source=f"https://www.legifrance.gouv.fr/jorf/id/JORFTEXT{n}", enregistrement_brut=brut,
        date_verification=timezone.now(),
    )  # fmt: skip


def test_api_articles_47(db, client):
    collecte = Collecte.objects.create(
        source=Source.JORF_ORDONNANCES, url="https://exemple.org/j", statut="ok",
        nom_fichier="JORF_20261204-215915.tar.gz", message="intégré : 0 nouveaux",
    )  # fmt: skip
    Collecte.objects.create(
        source=Source.JORF_ORDONNANCES, url="https://exemple.org/j", statut="echec",
        nom_fichier="JORF_20261210-215915.tar.gz", message="échec",
    )  # fmt: skip
    brut = EnregistrementBrut.objects.create(
        source=Source.JORF_ORDONNANCES, identifiant_source="x", empreinte="0" * 64, contenu={},
        premiere_collecte=collecte, derniere_collecte=collecte,
    )  # fmt: skip
    # dispositions transitoires (article 92) : hors liste
    _ordonnance(
        brut, "58-1374", dt.date(1958, 12, 30), "Ordonnance n° 58-1374 portant loi de finances pour 1959"
    )
    # article 38 : hors liste, même si le titre cite une loi de finances
    _ordonnance(
        brut, "2023-661", dt.date(2023, 7, 26), "Ordonnance prise en application de la loi de finances", "38"
    )
    _ordonnance(
        brut, "2026-900", dt.date(2026, 12, 20), "Ordonnance n° 2026-900 portant loi de finances pour 2027"
    )
    _ordonnance(brut, "2026-800", dt.date(2026, 11, 1), "Ordonnance n° 2026-800 relative au code de commerce")

    r = client.get("/api/articles-47").json()
    assert r["lu_jusquau"] == "2026-12-04"
    assert [o["numero"] for o in r["ordonnances"]] == ["2026-900"]


def test_api_articles_47_vide(db, client):
    assert client.get("/api/articles-47").json() == {"lu_jusquau": None, "ordonnances": []}
