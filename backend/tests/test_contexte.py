# ruff: noqa: E501
"""Contexte des 49.3 et des motions (phase C, donnees/contexte.py) : gouvernement en place et sièges des groupes
non déclarés d'opposition, jamais déduits quand l'AN ne publie pas les positions."""

import datetime as dt

import pytest
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.contexte import Contexte, nom_gouvernement
from donnees.models import AppartenanceGroupe, Gouvernement, GroupePolitique


@pytest.mark.parametrize(
    ("publie", "usage"),
    [
        ("LECORNU II", "Lecornu II"),
        ("PHILIPPE 2", "Philippe II"),
        ("BORNE", "Borne"),
        ("FILLON 3", "Fillon III"),
    ],
)
def test_nom_gouvernement(publie, usage):
    assert nom_gouvernement(publie) == usage


@pytest.fixture
def trace(db):
    c = Collecte.objects.create(source=Source.AN_ACTEURS, url="https://x", nom_fichier="x", statut="ok")
    brut = EnregistrementBrut.objects.create(
        source=Source.AN_ACTEURS, identifiant_source="x", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip
    return {"enregistrement_brut": brut, "date_verification": timezone.now(), "identifiant_source": "x"}


def _groupe(trace, uid, abrege, position, membres, debut=dt.date(2022, 6, 28), fin=None):
    g = GroupePolitique.objects.create(
        uid=uid, libelle=abrege, libelle_abrege=abrege, position=position, **trace
    )
    for i in range(membres):
        AppartenanceGroupe.objects.create(
            acteur=f"PA{uid}{i}", groupe=g, qualite="membre", date_debut=debut, date_fin=fin, **trace
        )
    return g


def test_contexte(trace):
    Gouvernement.objects.create(uid="PO1", nom="BORNE", date_debut=dt.date(2022, 5, 17),
                                date_fin=dt.date(2024, 1, 9), **trace)  # fmt: skip
    Gouvernement.objects.create(uid="PO2", nom="BARNIER", date_debut=dt.date(2024, 9, 6), **trace)
    _groupe(trace, "1", "RE", "Majoritaire", 3, fin=dt.date(2024, 6, 9))
    _groupe(trace, "2", "DEM", "Minoritaire", 2, fin=dt.date(2024, 6, 9))
    _groupe(trace, "3", "LR", "Opposition", 4, fin=dt.date(2024, 6, 9))
    # 17e : aucune position publiée
    _groupe(trace, "4", "EPR", "", 5, debut=dt.date(2024, 7, 18))
    c = Contexte()
    assert c.a_la_date(dt.date(2023, 3, 16)) == {
        "gouvernement": "Borne", "gouvernement_uid": "PO1",
        "sieges_hors_opposition": 5, "groupes_hors_opposition": ["RE", "DEM"],
    }  # fmt: skip
    r = c.a_la_date(dt.date(2024, 12, 2))
    assert r["gouvernement"] == "Barnier" and r["sieges_hors_opposition"] is None
    assert r["groupes_hors_opposition"] == []
    # entre deux gouvernements (Attal, absent ici) : aucun gouvernement inventé
    assert c.a_la_date(dt.date(2024, 3, 1))["gouvernement"] is None


def test_api_gouvernements(client, trace):
    Gouvernement.objects.create(uid="PO2", nom="LECORNU II", date_debut=dt.date(2025, 10, 11), **trace)
    assert client.get("/api/gouvernements").json() == [
        {"uid": "PO2", "nom": "Lecornu II", "date_debut": "2025-10-11", "date_fin": None}
    ]


def test_api_composition(client, trace):
    """B3 (audit du 14/12/2026) : groupes présents à la date, de gauche à droite d'après la place moyenne de
    leurs membres (l'AN numérote les sièges depuis la droite) ; un groupe sans place publiée vient en dernier."""
    gauche = _groupe(trace, "1", "G", "Opposition", 2)
    droite = _groupe(trace, "2", "D", "Opposition", 3)
    _groupe(trace, "3", "SP", "", 1)  # aucune place publiée
    _groupe(trace, "4", "ANC", "", 4, debut=dt.date(2017, 6, 21), fin=dt.date(2022, 6, 21))
    for groupe, places in ((gauche, (500, 520)), (droite, (10, 20, 30))):
        membres = AppartenanceGroupe.objects.filter(groupe=groupe).order_by("acteur")
        for appartenance, place in zip(membres, places, strict=True):
            appartenance.place_hemicycle = place
            appartenance.save()
    r = client.get("/api/composition?date=2023-01-10").json()
    assert [(g["abrege"], g["effectif"], g["place_moyenne"]) for g in r] == [
        ("G", 2, 510.0),
        ("D", 3, 20.0),
        ("SP", 1, None),
    ]
    assert [g["abrege"] for g in client.get("/api/composition?date=2020-01-01").json()] == ["ANC"]
    assert client.get("/api/composition").status_code == 422  # date obligatoire
