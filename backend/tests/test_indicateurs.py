"""Définitions versionnées : une méthode modifiée crée une nouvelle version, jamais une réécriture."""

import pytest

from indicateurs import calcul
from indicateurs.models import DefinitionIndicateur


@pytest.mark.django_db
def test_versionnement_des_definitions(monkeypatch):
    v1 = calcul.definitions()
    assert {d.version for d in v1.values()} == {1}
    assert calcul.definitions()["I1"].pk == v1["I1"].pk  # méthode inchangée : même version

    intitule, texte, ref = calcul.DEFINITIONS["I1"]
    monkeypatch.setitem(calcul.DEFINITIONS, "I1", (intitule, texte + " (précision)", ref))
    v2 = calcul.definitions()["I1"]
    assert v2.version == 2
    assert DefinitionIndicateur.objects.get(pk=v1["I1"].pk).texte_methode == texte  # v1 intacte


@pytest.mark.django_db
def test_calcul_sur_base_vide_produit_un_lot():
    lot = calcul.calculer()
    assert lot is not None


def test_annee_dans_la_legislature():
    """Une année à cheval sur deux législatures est aussi comptée par législature (05/11/2026)."""
    import datetime as dt

    juillet_16e = dict(calcul.periodes(dt.date(2024, 7, 2), 16))
    decembre_17e = dict(calcul.periodes(dt.date(2023, 12, 2), 17))
    assert juillet_16e["annee_parlementaire"] == decembre_17e["annee_parlementaire"] == "2023-2024"
    assert juillet_16e["legislature_annee"] == "16/2023-2024"
    assert decembre_17e["legislature_annee"] == "17/2023-2024"


def test_periode_identique_cote_site():
    """Une seule période côté données (LEGISLATURES_JALON) et côté site (shared/utils/periode.ts) : S1."""
    import re
    from pathlib import Path

    texte = (Path(__file__).resolve().parents[2] / "frontend/shared/utils/periode.ts").read_text()
    site = re.search(r"LEGISLATURES = \[([^\]]*)\]", texte).group(1)
    assert [int(x) for x in re.findall(r"'(\d+)'", site)] == list(calcul.LEGISLATURES_JALON)
