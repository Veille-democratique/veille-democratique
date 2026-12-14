"""Cache des réponses GET de l'API (audit de qualité du 13/12/2026, S4 et P3)."""

import pytest

from api import cache_reponses
from api.cache_reponses import CACHE


@pytest.mark.django_db
def test_get_garde_puis_servi_du_cache(client, monkeypatch):
    r1 = client.get("/api/indicateurs")
    assert r1.status_code == 200
    assert r1["Cache-Control"] == "public, max-age=600"
    assert "X-Cache-Api" not in r1
    r2 = client.get("/api/indicateurs")
    assert r2["X-Cache-Api"] == "garde"
    assert r2.content == r1.content
    assert r2["Content-Type"] == r1["Content-Type"]
    # une autre requête (paramètres) est une autre entrée
    assert "X-Cache-Api" not in client.get("/api/indicateurs?x=1")


@pytest.mark.django_db
def test_duree_depassee(client, monkeypatch):
    client.get("/api/indicateurs")
    horloge = cache_reponses.time.monotonic() + cache_reponses.DUREE + 1
    monkeypatch.setattr(cache_reponses.time, "monotonic", lambda: horloge)
    assert "X-Cache-Api" not in client.get("/api/indicateurs")


@pytest.mark.django_db
def test_hors_cache(client):
    for chemin in ("/api/sante", "/api/listes/propositions/listes"):
        client.get(chemin)
        r = client.get(chemin)
        assert "X-Cache-Api" not in r, chemin
    client.get("/api/route-inexistante")
    assert not CACHE.entrees  # rien gardé : exclusions et erreurs


def test_plafond_en_octets(monkeypatch):
    monkeypatch.setattr(cache_reponses, "PLAFOND", 800)
    for i in range(10):
        CACHE.ecrire(f"/api/x{i}", (b"a" * 100, {}), 100)
    assert CACHE.taille <= 800
    assert CACHE.lire("/api/x0") is None  # les plus anciennes sortent d'abord
    assert CACHE.lire("/api/x9") is not None
    CACHE.ecrire("/api/gros", (b"", {}), 500)  # plus d'un huitième du plafond : jamais gardé
    assert CACHE.lire("/api/gros") is None
