import pytest


@pytest.mark.django_db
def test_sante_repond(client):
    reponse = client.get("/api/sante")
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "ok"


def test_documentation_sans_cdn(client, db):
    """Swagger UI servi depuis les fichiers du paquet, sous /api/static/ (revue du 04/11/2026, I2)."""
    page = client.get("/api/docs").content.decode()
    assert "cdn.jsdelivr.net" not in page and "django-ninja.dev" not in page
    assert "/api/static/ninja/swagger-ui-bundle.js" in page


def test_accueil_de_l_api_donne_des_adresses_completes(client, db):
    """/api/ répondait 404 (ChatGPT s'y est arrêté le 28/11/2026) : adresses complètes, prêtes à ouvrir."""
    from indicateurs.models import DefinitionIndicateur

    DefinitionIndicateur.objects.create(
        code="I1", version=1, date="2026-12-02", intitule="Engagements", texte_methode="x"
    )
    r = client.get("/api/")
    assert r.status_code == 200
    d = r.json()
    assert d["openapi"] == "http://testserver/api/openapi.json"
    assert d["indicateurs"][0]["resultats"] == "http://testserver/api/indicateurs/I1?periode_type=legislature"
    assert all(v.startswith("http://testserver/api/") for v in d["faits"].values())


def test_chaque_indicateur_publie_a_une_periode_dans_l_accueil():
    """Revue n° 32 (08/12/2026) : /api/ répondait 500 depuis l'ajout de G7 (« PA » absent de la table)."""
    from api.api import METHODES_PUBLIEES, PERIODE_PAR_INDICATEUR

    assert set(METHODES_PUBLIEES) <= set(PERIODE_PAR_INDICATEUR)
