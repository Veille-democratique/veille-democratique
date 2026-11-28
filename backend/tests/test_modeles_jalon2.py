"""Modèle du jalon 2 (docs/modele_donnees.md, § 6) : lois, QPC, familles, reconstruction."""

import datetime as dt

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.models import Censure, DecisionCC, DispositionCensuree, FamilleNorme, Legislature, Loi
from donnees.transformation import Transformation


@pytest.fixture
def brut(db):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c.tar.gz", nom_fichier="c", statut="ok"
    )
    return EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="CONSTEXT000000000001",
        empreinte="a" * 64,
        contenu={"xml": "<x/>"},
        premiere_collecte=c,
        derniere_collecte=c,
    )


def _trace(brut):
    return {"identifiant_source": "x", "enregistrement_brut": brut, "date_verification": timezone.now()}


def _loi(brut, **kw):
    valeurs = {"date_promulgation": dt.date(2019, 5, 22), "titre": "Loi", "nature": Loi.Nature.ORDINAIRE}
    return Loi.objects.create(**(valeurs | kw), **_trace(brut))


def test_loi_ancienne_sans_numero_identifiee_par_legifrance(brut):
    loi = _loi(
        brut, cid_legifrance="JORFTEXT000000877119", date_promulgation=dt.date(1881, 7, 29), hors_periode=True
    )
    assert loi.epoque == Loi.Epoque.AVANT_1959 and str(loi) == "Loi du 29/07/1881"


def test_loi_sans_numero_ni_identifiant_refusee(brut):
    with pytest.raises(IntegrityError), transaction.atomic():
        _loi(brut)


def test_plusieurs_lois_sans_numero_admises(brut):
    _loi(brut, cid_legifrance="JORFTEXT1")
    _loi(brut, cid_legifrance="JORFTEXT2")
    assert Loi.objects.filter(numero__isnull=True).count() == 2


@pytest.mark.parametrize(
    ("jour", "epoque"),
    [
        (dt.date(1958, 12, 31), Loi.Epoque.AVANT_1959),
        (dt.date(1974, 10, 28), Loi.Epoque.CINQUIEME_AVANT_1974),
        (dt.date(1974, 10, 29), Loi.Epoque.DE_1974_A_2009),
        (dt.date(2010, 1, 1), Loi.Epoque.DEPUIS_2010),
    ],
)
def test_epoque_de_la_loi(jour, epoque):
    assert Loi(date_promulgation=jour).epoque == epoque


def test_familles_de_normes(db):
    """Les 7 familles des définitions (§ 2) ; H compte les familles 1, 2, 3 et 5."""
    assert FamilleNorme.objects.count() == 7
    assert sorted(FamilleNorme.objects.filter(dans_h=True).values_list("numero", flat=True)) == [1, 2, 3, 5]


def test_reconstruction_supprime_les_faits_du_jalon_2(brut):
    """La transformation reconstruit tous les faits : les censures, qui dépendent des décisions et des lois,
    ne doivent pas bloquer la suppression."""
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    loi = _loi(brut, numero="2024-1")
    d = DecisionCC.objects.create(
        ecli="ECLI:FR:CC:2024:2024-1.QPC",
        numero="2024-1",
        nature=DecisionCC.Nature.QPC,
        date=dt.date(2024, 9, 1),
        solution_brute="Non conformité totale",
        issue_principale=DecisionCC.Issue.NC_TOTALE,
        legislature=leg,
        **_trace(brut),
    )
    c = Censure.objects.create(
        decision=d, rang=1, motif=Censure.Motif.FOND, extrait="…", regles_version="1", **_trace(brut)
    )
    DispositionCensuree.objects.create(
        censure=c, article="1", au_dispositif=True, loi_origine=loi, mode_rattachement="decision_numero"
    )
    Transformation().executer()
    assert (
        not Censure.objects.exists() and not DispositionCensuree.objects.exists() and not Loi.objects.exists()
    )
