"""Jalon CEDH, étape e : libellés des articles de la Convention et tables des arrêts (16/12/2026)."""

from datetime import UTC, date, datetime

import pytest
from django.db import IntegrityError

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.convention_edh import ARTICLES, article, libelle
from donnees.models import ArretCedh, ExecutionCedh, StatCedhAnnuelle

# ---------- libellés (règle D11) ----------


@pytest.mark.parametrize(
    ("code", "attendu"),
    [
        ("8", "8"),
        ("6-1", "6"),
        ("10-1", "10"),
        ("P1-1", "P1-1"),
        ("P1-1-1", "P1-1"),
        ("p7-4", "P7-4"),
        ("14+8-1", "14"),
        (" 3 ", "3"),
    ],
)
def test_article_ramene_le_code_hudoc(code, attendu):
    assert article(code) == attendu


def test_libelle_avec_mot_court():
    assert libelle("8-1") == "article 8 (vie privée et familiale)"
    assert libelle("10") == "article 10 (liberté d'expression)"
    assert libelle("P1-1") == "article 1 du protocole n° 1 (propriété)"
    assert libelle("P7-4") == "article 4 du protocole n° 7 (être jugé deux fois)"


def test_libelle_code_inconnu_reste_lisible():
    assert libelle("57") == "article 57"


def test_table_couvre_les_colonnes_du_tableau_de_la_cour():
    # Colonnes nommées du tableau annuel « Violations par article et par État » (étude, § 6 ter).
    for code in [
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
        "9",
        "10",
        "11",
        "12",
        "13",
        "14",
        "P1-1",
        "P1-2",
        "P1-3",
        "P7-4",
    ]:
        assert code in ARTICLES
    for intitule, court in ARTICLES.values():
        assert intitule and court
        assert court == court.strip() and len(court.split()) <= 6


# ---------- tables ----------


@pytest.fixture
def brut(db):
    c = Collecte.objects.create(source=Source.JORF, url="https://x", nom_fichier="x", statut="ok")
    return EnregistrementBrut.objects.create(
        source=Source.JORF, identifiant_source="001-1", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip


def _arret(brut, ident="001-249137", **champs):
    valeurs = {
        "identifiant_source": ident,
        "url_source": f"https://hudoc.echr.coe.int/fre?i={ident}",
        "enregistrement_brut": brut,
        "date_verification": datetime(2026, 12, 16, tzinfo=UTC),
        "numeros_requete": ["12345/20"],
        "titre": "AFFAIRE X c. FRANCE",
        "date": date(2026, 12, 3),
        "formation": ArretCedh.Formation.CHAMBRE,
        "categorie": ArretCedh.Categorie.VIOLATION,
        "articles_violes": ["8"],
        "langue": "FRE",
        "statut": ArretCedh.Statut.NON_DEFINITIF,
    }
    valeurs.update(champs)
    return ArretCedh.objects.create(**valeurs)


def test_arret_et_execution(brut):
    arret = _arret(brut, articles_non_violes=["10"])
    ExecutionCedh.objects.create(
        identifiant_source="004-55364", enregistrement_brut=brut,
        date_verification=datetime(2026, 12, 16, tzinfo=UTC), arret=arret, close=False,
        surveillance=ExecutionCedh.Surveillance.SOUTENUE, type_affaire="L", groupe="J.M.B. et autres",
        date_definitive=date(2020, 5, 30), examens_comite=6,
    )  # fmt: skip
    arret.refresh_from_db()
    assert arret.execution.surveillance == "soutenue"
    assert arret.get_categorie_display() == "Au moins une violation"


def test_arret_renvoye_pointe_vers_la_grande_chambre(brut):
    gc = _arret(
        brut, "001-2", formation=ArretCedh.Formation.GRANDE_CHAMBRE, statut=ArretCedh.Statut.DEFINITIF
    )
    chambre = _arret(brut, "001-1", statut=ArretCedh.Statut.RENVOYE, arret_grande_chambre=gc)
    assert list(gc.arrets_renvoyes.all()) == [chambre]


def test_arret_unique_par_identifiant(brut):
    _arret(brut)
    with pytest.raises(IntegrityError):
        _arret(brut)


def test_stat_annuelle_unique(brut):
    commun = {
        "url_source": "https://www.echr.coe.int/documents/d/echr/stats-violation-2025-eng",
        "enregistrement_brut": brut,
        "date_verification": datetime(2026, 12, 16, tzinfo=UTC),
    }
    StatCedhAnnuelle.objects.create(
        identifiant_source="stats-violation-2025#8", annee=2025, colonne="8", nombre=5, **commun
    )
    with pytest.raises(IntegrityError):
        StatCedhAnnuelle.objects.create(
            identifiant_source="stats-violation-2025#8", annee=2025, colonne="8", nombre=6, **commun
        )
