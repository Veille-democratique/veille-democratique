# ruff: noqa: E501, F811  (fixture importée de test_listes)
"""Réception en séance (docs/jalon5/reception-en-seance.md) : règle d'attribution, taux de base, indice."""

import importlib.util
import json
from pathlib import Path
from urllib.parse import urlencode

import pytest

from listes import reception
from listes.importation import ErreurImport, importer
from tests.test_api_listes import _ajouter
from tests.test_listes import _importer, _occ, fichiers  # noqa: F401  (fixture)

EXPLORATIONS = Path(__file__).resolve().parents[2] / "explorations"

CAS = [
    # (texte, fin de l'expression, réaction attendue)
    ("les khmers verts. (Applaudissements sur les bancs du groupe RN.)", 16, (True, False)),
    ("les khmers verts ! (Exclamations sur les bancs du groupe EcoS.)", 16, (False, True)),
    ("les khmers verts. (Vives protestations et applaudissements.)", 16, (True, True)),
    # parenthèse qui n'est pas une réaction : sautée
    ("les khmers verts (LFI) sont là. (Huées.)", 16, (False, True)),
    # rires et sourires : pas comptés
    ("les khmers verts. (Rires.)", 16, (False, False)),
    # au-delà de la deuxième phrase : hors de la zone
    ("les khmers verts. Une phrase. Une autre. (Applaudissements.)", 16, (False, False)),
    # fin de phrase dans une parenthèse : ne compte pas
    ("les khmers verts (voir p. 3). (Applaudissements.)", 16, (True, False)),
    # au-delà de 300 caractères : hors de la zone
    ("les khmers verts " + "x" * 300 + ". (Applaudissements.)", 16, (False, False)),
]


@pytest.mark.parametrize(("texte", "fin", "attendu"), CAS)
def test_regle(texte, fin, attendu):
    assert reception.reaction(texte, fin) == attendu


def test_meme_regle_sur_le_poste():
    """La copie de la règle (explorations/cr_reception.py, taux de base) donne les mêmes résultats."""
    spec = importlib.util.spec_from_file_location("cr_reception", EXPLORATIONS / "cr_reception.py")
    poste = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(poste)
    for nom in ("MOTS", "PROTESTATIONS"):
        assert getattr(poste, nom) == getattr(reception, nom)
    assert poste.PAR.pattern == reception.PAR.pattern and poste.FIN.pattern == reception.FIN.pattern
    for texte, fin, attendu in CAS:
        assert poste.reaction(texte, fin) == attendu


def _base(d, a=500, p=200):
    (d / "reception.json").write_text(
        json.dumps({"graine": 2026112602, "par_legislature": {"17": {"mots_tires": 20000, "applaudissements": a, "protestations": p}}})
    )  # fmt: skip
    return importer(
        d / "occurrences.jsonl", d / "classement-v7.jsonl", d / "mots.json", d / "registre.json",
        d / "corrections.csv", "v7", reception=d / "reception.json",
    )  # fmt: skip


def _militants(n, didascalie):
    occs = []
    for i in range(n):
        o = _occ(f"CRSANR5L17S2025O1N9-{i}-10", ["famille militants écologistes"], ["khmers verts"])
        o["extrait"] = "… khmers verts. " + (didascalie if i < 10 else "") + " Suite."
        o["position"] = [2, 14]
        occs.append(o)
    return occs


def test_indice_seulement_a_partir_de_50_emplois(fichiers, client):
    _ajouter(fichiers, _militants(48, "(Applaudissements.)"))
    _base(fichiers)
    r = client.get("/api/listes/reception").json()
    assert r["base"] == [
        {"legislature": 17, "mots_tires": 20000, "applaudissements": 500, "protestations": 200,
         "taux_applaudissements": 2.5, "taux_protestations": 1.0}
    ]  # fmt: skip
    (m,) = [x for x in r["listes"] if x["liste"] == "famille militants écologistes"]
    # 49 emplois (48 + « khmers verts » du jeu d'essai) : nombres seuls, pas d'indice
    assert m["par_legislature"] == [
        {"legislature": 17, "emplois": 49, "applaudissements": 10, "protestations": 0,
         "indice_applaudissements": None, "indice_protestations": None,
         "marge_applaudissements": None, "marge_protestations": None}
    ]  # fmt: skip


def test_indice_rapporte_au_taux_de_base(fichiers, client):
    _ajouter(fichiers, _militants(49, "(Applaudissements.)"))
    _base(fichiers)
    (m,) = [x for x in client.get("/api/listes/reception").json()["listes"] if x["code"] == "L6"]
    (leg,) = m["par_legislature"]
    # 10 sur 50 (20 %) pour un taux de base de 2,5 % : indice 8
    assert (
        leg["emplois"] == 50 and leg["indice_applaudissements"] == 8.0 and leg["indice_protestations"] == 0.0
    )
    # Wilson de 10 sur 50 : 11,2 % à 33,0 %, divisés par 2,5 %
    assert leg["marge_applaudissements"] == [4.5, 13.2] and leg["marge_protestations"][0] == 0.0


def test_sans_taux_de_base_pas_d_indice(fichiers, client):
    _ajouter(fichiers, _militants(49, "(Applaudissements.)"))
    _importer(fichiers)
    r = client.get("/api/listes/reception").json()
    assert r["base"] == []
    assert all(x["indice_applaudissements"] is None for li in r["listes"] for x in li["par_legislature"])


def test_senat_sans_reception(fichiers, client):
    _importer(fichiers)
    assert client.get("/api/listes/reception?chambre=senat").status_code == 404


def test_taux_de_base_invalide(fichiers):
    (fichiers / "reception.json").write_text(json.dumps({"par_legislature": {"17": {"mots_tires": 0}}}))
    with pytest.raises(ErreurImport):
        importer(
            fichiers / "occurrences.jsonl", fichiers / "classement-v7.jsonl", fichiers / "mots.json",
            fichiers / "registre.json", fichiers / "corrections.csv", "v7", reception=fichiers / "reception.json",
        )  # fmt: skip


def test_seances_distinctes(fichiers, client):
    _ajouter(fichiers, _militants(3, ""))  # trois emplois dans la même séance
    _importer(fichiers)
    (f,) = client.get("/api/listes/familles").json()["familles"]
    assert f["emploi"] == 4 and f["seances"] == 2


def test_didascalie_mise_en_evidence():
    texte = "les khmers verts (LFI) sont là. (Huées.) Suite."
    d = reception.didascalie(texte, 16)
    assert texte[d[0] : d[1]] == "(Huées.)"
    assert reception.didascalie("les khmers verts. (Rires.)", 16) == (18, 26)  # lue, mais pas comptée
    assert reception.didascalie("les khmers verts. Rien.", 16) is None


def test_extraits_de_la_reception(fichiers, client):
    _ajouter(fichiers, _militants(49, "(Applaudissements.)"))
    _base(fichiers)
    liste = "famille militants écologistes"
    rep = client.get(
        "/api/listes/reception/extraits?"
        + urlencode({"liste": liste, "leg": 17, "reaction": "applaudissements"})
    )
    assert rep.status_code == 200, rep.content
    r = rep.json()
    (m,) = [x for x in client.get("/api/listes/reception").json()["listes"] if x["liste"] == liste]
    assert r["total"] == m["par_legislature"][0]["applaudissements"] == 10
    o = r["occurrences"][0]
    assert o["extrait"][o["reaction"][0] : o["reaction"][1]] == "(Applaudissements.)"
    assert r["liste"]["famille"] is True and r["legislature"] == 17
    vide = client.get(
        "/api/listes/reception/extraits?"
        + urlencode({"liste": liste, "leg": 17, "reaction": "protestations"})
    ).json()
    assert vide["total"] == 0
    for params in ({"liste": "inconnue", "leg": 17, "reaction": "applaudissements"},
                   {"liste": liste, "leg": 17, "reaction": "rires"}):  # fmt: skip
        assert client.get("/api/listes/reception/extraits?" + urlencode(params)).status_code == 404
