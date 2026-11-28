"""Règle du domaine de la liste I9 (jalon3-definitions.md § 5.3), sur des formes du corpus."""

import json
import re
from pathlib import Path

import pytest

from listes.cadres import AVEC_DOMAINE, LISTE, domaine

REGISTRE = Path(__file__).resolve().parents[2] / "docs/jalon3/registre.json"


@pytest.mark.parametrize(
    ("expression", "forme", "attendu"),
    [
        ("état d'urgence + domaine", "état d'urgence sociale", "social"),
        ("état d'urgence + domaine", "état d’urgence écologique", "écologique"),
        ("état d'urgence + domaine", "états d'urgence climatiques", "climatique"),
        ("état d'urgence + domaine", "état d'urgence sécuritaire", "sécuritaire"),
        ("état d'urgence + domaine", "état d'urgence culturelle", "culturel"),
        ("réarmement + domaine", "réarmement démographique", "démographique"),
        ("réarmement + domaine", "réarmement régalien", "régalien"),
        ("réarmement + domaine", "réarmement de l’État", "état"),
        ("réarmement + domaine", "réarmement des services", "services"),
        ("réarmement + domaine", "réarmement morale", "moral"),
        ("guerre contre une cible", "guerre contre la drogue", "drogue"),
        ("guerre contre une cible", "guerre aux pauvres", "pauvres"),
        ("guerre contre une cible", "guerre contre l'islamisme", "islamisme"),
        ("guerre contre une cible", "guerre au social", "social"),
        ("nous sommes en guerre", "nous sommes en guerre", None),
        ("économie de guerre", "économie de guerre", None),
        ("union sacrée", "union sacrée", None),
    ],
)
def test_domaine(expression, forme, attendu):
    assert domaine(expression, forme) == attendu


def test_motifs_du_registre():
    """Les six cadres sont au registre ; les motifs comptent les domaines et écartent les régimes légaux."""
    fiches = {f["expression"]: f["motif"] for f in json.loads(REGISTRE.read_text(encoding="utf-8"))["fiches"]
              if f["liste"] == LISTE}  # fmt: skip
    assert len(fiches) == 6 and set(AVEC_DOMAINE) <= set(fiches)

    def lu(expr, texte):
        m = re.search(r"\b(?:" + fiches[expr] + ")", texte, re.IGNORECASE)
        return m.group(0) if m else None

    assert lu("état d'urgence + domaine", "un état d'urgence sociale pour") == "état d'urgence sociale"
    assert lu("état d'urgence + domaine", "l'état d'urgence sanitaire est prolongé") is None
    assert lu("état d'urgence + domaine", "l'état d'urgence permanent") is None
    assert lu("état d'urgence + domaine", "l'état d'urgence décrété en 2015") is None
    assert lu("réarmement + domaine", "le réarmement militaire de l'Europe") is None
    assert lu("réarmement + domaine", "un réarmement civique") == "réarmement civique"
    assert lu("réarmement + domaine", "le réarmement de l’État") == "réarmement de l’État"
    assert lu("guerre contre une cible", "la guerre aux portes de l'Europe") is None
    trafiquants = "guerre contre les trafiquants"
    assert lu("guerre contre une cible", f"la {trafiquants}") == trafiquants
    assert lu("guerre contre une cible", "la guerre au Moyen-Orient") is None


def test_defauts_corriges_avant_la_mesure():
    """Défauts vus à la lecture de la première référence (26/11/2026), corrigés avant la mesure du modèle."""
    fiches = {f["expression"]: f["motif"] for f in json.loads(REGISTRE.read_text(encoding="utf-8"))["fiches"]
              if f["liste"] == LISTE}  # fmt: skip
    rx = {k: re.compile(r"\b(?:" + m + ")", re.IGNORECASE) for k, m in fiches.items()}
    assert not rx["guerre contre une cible"].search("la guerre a permis de")  # verbe avoir
    assert not rx["guerre contre une cible"].search("une nouvelle guerre a été déclenchée")
    assert not rx["guerre contre une cible"].search("la guerre à la frontière irlandaise")  # un lieu
    # verbe et pronom
    assert not rx["état d'urgence + domaine"].search("l'état d'urgence serait-elle dramatique")
    assert rx["guerre contre une cible"].search("la guerre à la drogue")


def test_correction_du_27_11():
    """Défauts vus à la lecture des domaines du corpus, après la mesure (correction datée du 27/11/2026)."""
    fiches = {f["expression"]: f["motif"] for f in json.loads(REGISTRE.read_text(encoding="utf-8"))["fiches"]
              if f["liste"] == LISTE}  # fmt: skip
    rx = {k: re.compile(r"\b(?:" + m + ")", re.IGNORECASE) for k, m in fiches.items()}
    assert not rx["état d'urgence + domaine"].search("dans un état d’urgence bien singulier")
    assert not rx["réarmement + domaine"].search("un réarmement bien réel")
    assert rx["état d'urgence + domaine"].search("un état d'urgence sociale")
    m = rx["réarmement + domaine"].search("le réarmement des principaux dispositifs d’urgence")
    assert m and domaine("réarmement + domaine", m.group(0)) == "dispositifs"
    m = rx["réarmement + domaine"].search("le réarmement des services publics")
    assert m and domaine("réarmement + domaine", m.group(0)) == "services"
    m = rx["réarmement + domaine"].search("le réarmement des grandes.")
    assert m and domaine("réarmement + domaine", m.group(0)) == "grandes"
