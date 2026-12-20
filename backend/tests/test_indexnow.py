# ruff: noqa: E501
"""IndexNow (plan de communication, I1 ; décision du porteur du 19/12/2026)."""

import json
from pathlib import Path

import pytest

from indicateurs import indexnow

S = indexnow.SITE
PLAN = f"""<urlset><url><loc>{S}/</loc></url><url><loc>{S}/indicateurs/cedh</loc></url>
<url><loc>{S}/glossaire/49-3</loc></url><url><loc>{S}/indicateurs/49-3/17</loc></url>
<url><loc>https://ailleurs.example/x</loc></url></urlset>"""


def test_cle_servie_par_le_site():
    fichier = Path(__file__).resolve().parents[2] / "frontend" / "public" / f"{indexnow.CLE}.txt"
    assert fichier.read_text() == indexnow.CLE


def test_adresses_du_plan_et_pages_de_chiffres():
    a = indexnow.adresses_du_plan(PLAN)
    assert a == [f"{S}/", f"{S}/indicateurs/cedh", f"{S}/glossaire/49-3", f"{S}/indicateurs/49-3/17"]
    assert [x for x in a if indexnow.est_page_de_chiffres(x)] == [f"{S}/", f"{S}/indicateurs/cedh"]


def test_a_signaler():
    a = indexnow.adresses_du_plan(PLAN)
    assert indexnow.a_signaler(a, None, False) == a  # première fois : tout
    veille = set(a[:3])
    assert indexnow.a_signaler(a, veille, False) == [f"{S}/indicateurs/49-3/17"]  # nouvelles seulement
    assert indexnow.a_signaler(a, veille, True) == [
        f"{S}/indicateurs/49-3/17",
        f"{S}/",
        f"{S}/indicateurs/cedh",
    ]
    assert indexnow.a_signaler(a, set(a), False) == []


class Reponse:
    def __init__(self, statut, texte=""):
        self.status_code, self.text = statut, texte


@pytest.mark.django_db
def test_signaler_garde_la_liste_seulement_apres_un_envoi_accepte(monkeypatch, settings, tmp_path):
    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    envois = []
    monkeypatch.setattr(indexnow.requests, "get", lambda *a, **k: Reponse(200, PLAN))
    entetes = []

    def post(url, data, headers, **k):
        envois.append(json.loads(data))
        entetes.append(headers)
        return Reponse(statut, texte)

    monkeypatch.setattr(indexnow.requests, "post", post)
    statut, texte = 400, '{"code": "InvalidRequestParameters",\n "message": "Invalid format"}'
    message = indexnow.signaler()
    assert "refusé" in message and not indexnow.fichier_etat().exists()
    assert message.endswith('réponse : {"code": "InvalidRequestParameters", "message": "Invalid format"}')
    statut, texte = 429, ""
    assert indexnow.signaler().endswith("réponse : (vide)")
    statut = 202
    assert indexnow.signaler().startswith("4 adresses signalées")
    assert envois[-1]["keyLocation"] == f"{S}/{indexnow.CLE}.txt" and envois[-1]["host"] == indexnow.HOTE
    assert indexnow.fichier_etat().read_text().split() == indexnow.adresses_du_plan(PLAN)
    # En-têtes en ASCII (refus 400 du 20/12/2026 : « é » du User-Agent envoyé en Latin-1)
    assert all(v.isascii() for v in entetes[-1].values()) and "donnees publiques" in entetes[-1]["User-Agent"]
    # Nuit suivante, plan inchangé, aucun lot : les pages de chiffres sont signalées (pas de lot précédent)
    assert indexnow.signaler().startswith("2 adresses signalées")


def test_plan_relu_apres_redemarrage(monkeypatch):
    reponses = iter([indexnow.requests.ConnectionError(), Reponse(503), Reponse(200, PLAN)])

    def get(*a, **k):
        r = next(reponses)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(indexnow.requests, "get", get)
    assert indexnow.lire_plan(attente=0) == PLAN
