"""Garde-fous communs : aucun test n'accède au réseau (règle du projet) ni n'utilise les identifiants
PISTE.

Le fichier `.env` du poste est chargé par les réglages : sans ce garde-fou, un test de la collecte complète
pourrait appeler l'API Légifrance avec les vrais identifiants (`docs/sources/legifrance_api.md`)."""

import socket

import pytest

LOCAL = ("127.0.0.1", "::1", "localhost")


@pytest.fixture(autouse=True)
def _sans_reseau(monkeypatch):
    monkeypatch.delenv("PISTE_CLIENT_ID", raising=False)
    monkeypatch.delenv("PISTE_CLIENT_SECRET", raising=False)
    connecter = socket.socket.connect

    def garde(self, adresse):
        if isinstance(adresse, tuple) and adresse[0] not in LOCAL:
            raise RuntimeError(f"accès réseau interdit dans les tests : {adresse[0]}")
        return connecter(self, adresse)

    monkeypatch.setattr(socket.socket, "connect", garde)


@pytest.fixture(autouse=True)
def _volumes_a_part(monkeypatch, tmp_path):
    """Volumes de fin de nuit (donnees/volumes.py) : fichier temporaire, jamais celui du poste."""
    from donnees import volumes

    monkeypatch.setattr(volumes, "fichier_par_defaut", lambda: tmp_path / "volumes-nuit.json")


@pytest.fixture(autouse=True)
def _cache_api_vide():
    """Cache des réponses de l'API (api/cache_reponses.py) : vide au début de chaque test."""
    from api.cache_reponses import CACHE

    CACHE.vider()
    yield
    CACHE.vider()
