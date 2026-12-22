"""Définitions versionnées : une méthode modifiée crée une nouvelle version, jamais une réécriture."""

import pytest

from indicateurs import calcul, lignes
from indicateurs.models import DefinitionIndicateur, ResultatIndicateur
from indicateurs.registre import REGISTRE, trouver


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

    juillet_16e = dict(lignes.periodes(dt.date(2024, 7, 2), 16))
    decembre_17e = dict(lignes.periodes(dt.date(2023, 12, 2), 17))
    assert juillet_16e["annee_parlementaire"] == decembre_17e["annee_parlementaire"] == "2023-2024"
    assert juillet_16e["legislature_annee"] == "16/2023-2024"
    assert decembre_17e["legislature_annee"] == "17/2023-2024"


def test_periode_identique_cote_site():
    """Une seule période côté données (LEGISLATURES_JALON) et côté site (shared/utils/periode.ts) : S1."""
    import re
    from pathlib import Path

    texte = (Path(__file__).resolve().parents[2] / "frontend/shared/utils/periode.ts").read_text()
    site = re.search(r"LEGISLATURES = \[([^\]]*)\]", texte).group(1)
    assert [int(x) for x in re.findall(r"'(\d+)'", site)] == list(lignes.LEGISLATURES_JALON)


def test_registre_complet():
    """A2 (audit du 14/12/2026) : chaque indicateur défini a sa fiche, et une période qui existe (revue n° 32
    du 08/12/2026 : /api/ répondait 500 depuis l'ajout de G7, absent de la table des périodes)."""
    codes = [i.code for i in REGISTRE]
    assert len(codes) == len(set(codes)) and set(codes) == set(calcul.DEFINITIONS)
    assert {i.periode for i in REGISTRE} <= set(ResultatIndicateur.PeriodeType.values)
    assert all(i.sources and i.entites and i.lecture for i in REGISTRE)
    assert trouver("C3A") is trouver("c3a") and trouver("c3a").code == "C3a"
    assert trouver("I9") is None


def test_lignes_et_parts():
    """Une part n'est écrite que si son dénominateur existe ; elle garde numérateur et dénominateur."""
    from collections import Counter

    comptes = {("legislature", "16"): Counter(a=1, b=3), ("legislature", "17"): Counter(a=2)}
    parts = [x for x in lignes.en_lignes(comptes, [("part", "a", "b")]) if x["ventilation"] == "part"]
    assert parts == [
        {
            "periode_type": "legislature",
            "periode": "16",
            "ventilation": "part",
            "numerateur": 1,
            "denominateur": 3,
        }
    ]


def test_registre_connu_du_site():
    """Un indicateur du registre a, côté site, sa page de méthode : adresse, nom, page d'affichage et niveaux
    de calcul (A2 ; les niveaux de HI manquaient depuis le 30/11/2026)."""
    import re
    from pathlib import Path

    site = Path(__file__).resolve().parents[2] / "frontend"
    partage = (site / "shared/utils/indicateurs.ts").read_text()
    page = (site / "app/pages/methode/[code].vue").read_text()

    def cles(texte, nom):
        bloc = re.search(rf"const {nom}: Record<string, string> = \{{\n(.*?)\n\}}", texte, re.S).group(1)
        return set(re.findall(r"(?:^|, )\s*(\w+): ['\"]", bloc, re.M))

    codes = [i.code for i in REGISTRE]
    avec_methode = re.search(r"AVEC_METHODE = \[([^\]]*)\]", partage).group(1)
    assert re.findall(r"'(\w+)'", avec_methode) == codes
    noms = cles(page, "NOMS") | set(re.findall(r"ancien: '(\w+)'", partage))
    listes = {"adresse": cles(partage, "SLUGS_METHODE"), "nom": noms}
    listes |= {"page": cles(page, "PAGES"), "niveaux": cles(page, "NIVEAUX")}
    assert {nom: sorted(set(codes) - connus) for nom, connus in listes.items()} == dict.fromkeys(listes, [])
