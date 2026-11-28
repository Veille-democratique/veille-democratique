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
