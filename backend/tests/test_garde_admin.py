"""Administration réservée au tunnel SSH (audit du 14/12/2026, S1)."""


def test_admin_par_le_tunnel(client):
    # Tunnel SSH : requête directe sur gunicorn, sans X-Forwarded-For
    assert client.get("/admin/login/").status_code == 200


def test_admin_relayee_par_apache_refusee(client):
    assert client.get("/admin/login/", HTTP_X_FORWARDED_FOR="203.0.113.7").status_code == 404


def test_admin_par_script_name_forge_refusee(client):
    # Ce que gunicorn faisait d'une requête /api/admin/login/ portant « SCRIPT_NAME: /api »
    r = client.get("/admin/login/", SCRIPT_NAME="/api", HTTP_X_FORWARDED_FOR="203.0.113.7")
    assert r.status_code == 404


def test_api_relayee_non_touchee(client):
    assert client.get("/api/sante", HTTP_X_FORWARDED_FOR="203.0.113.7").status_code == 200
