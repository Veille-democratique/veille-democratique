"""Serveur MCP : outils, liste blanche des adresses, filtres refusés, réponses raccourcies, limite de débit."""

import json

import pytest
from mcp import Client

from veille_mcp import serveur as s
from veille_mcp.debit import Debit, SeulementPost

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FausseApi:
    def __init__(self, donnees=None):
        self.appels = []
        self.donnees = donnees if donnees is not None else {"ok": True}

    def __call__(self, chemin, params):
        self.appels.append((chemin, dict(params)))
        return self.donnees


async def appeler(api, outil, arguments=None):
    async with Client(s.creer_serveur(api)) as client:
        r = await client.call_tool(outil, arguments or {})
    texte = r.content[0].text if r.content else ""
    return r, (json.loads(texte) if not r.is_error else texte)


async def test_six_outils_en_lecture_seule():
    async with Client(s.creer_serveur(FausseApi())) as client:
        outils = (await client.list_tools()).tools
    assert sorted(o.name for o in outils) == [
        "catalogue",
        "chercher_faits",
        "composition",
        "extraits",
        "listes_de_mots",
        "resultats_indicateur",
    ]
    assert all(o.annotations.read_only_hint for o in outils)


async def test_catalogue_source_et_avertissement():
    api = FausseApi([{"code": "I1"}])
    _, r = await appeler(api, "catalogue")
    assert api.appels == [("/indicateurs", {})]
    assert r["source"] == "https://veille-democratique.fr/api/indicateurs"
    assert "non officiel" in r["avertissement"] and "lu_le" in r
    assert "engagements" in r["jeux_de_faits"] and r["donnees"] == [{"code": "I1"}]


async def test_resultats_indicateur():
    api = FausseApi()
    _, r = await appeler(
        api, "resultats_indicateur", {"code": "i1", "periode_type": "legislature", "periode": "17"}
    )
    assert api.appels == [("/indicateurs/I1", {"periode_type": "legislature", "periode": "17"})]
    assert r["source"].endswith("/api/indicateurs/I1?periode_type=legislature&periode=17")


async def test_code_ou_filtre_refuse_sans_appel():
    api = FausseApi()
    r, texte = await appeler(api, "resultats_indicateur", {"code": "../sante"})
    assert r.is_error and "refusée" in texte
    r, texte = await appeler(api, "chercher_faits", {"jeu": "motions", "filtres": {"annee": "2024"}})
    assert r.is_error and "non admis" in texte
    r, _ = await appeler(api, "chercher_faits", {"jeu": "propositions"})
    assert r.is_error
    assert api.appels == []


async def test_chercher_faits():
    api = FausseApi()
    await appeler(api, "chercher_faits", {"jeu": "engagements", "filtres": {"legislature": "17"}})
    await appeler(api, "chercher_faits", {"jeu": "articles-47"})
    assert api.appels == [("/engagements", {"legislature": "17"}), ("/articles-47", {})]


async def test_aucune_adresse_qui_ecrit():
    assert all("propositions" not in chemin and "export" not in chemin for chemin, _, _ in s.JEUX.values())


async def test_composition_et_listes():
    api = FausseApi()
    await appeler(api, "composition", {"chambre": "senat", "date": "2025-01-01"})
    await appeler(api, "composition", {})
    assert api.appels.pop()[1]["date"] >= "2026-12-05"
    _, r = await appeler(api, "listes_de_mots", {"expression": "gouvernement-des-juges"})
    await appeler(
        api,
        "extraits",
        {
            "liste": "disqualifier-les-arbitres",
            "expression": "gouvernement des juges",
            "classe": "emploi",
            "legislature": "17",
            "chambre": "senat",
            "page": 2,
        },
    )
    assert api.appels == [
        ("/senat/composition", {"date": "2025-01-01"}),
        ("/listes/expressions/gouvernement-des-juges", {}),
        (
            "/listes/extraits",
            {
                "liste": "disqualifier-les-arbitres",
                "page": "2",
                "expr": "gouvernement des juges",
                "classe": "emploi",
                "leg": "17",
                "chambre": "senat",
            },
        ),
    ]
    assert "emploi" in r["avertissement"] and "additionner" in r["avertissement"]


async def test_reponse_raccourcie():
    api = FausseApi({"date_calcul": "x", "faits": [{"texte": "a" * 100}] * 2000})
    _, r = await appeler(api, "chercher_faits", {"jeu": "decisions"})
    assert len(json.dumps(r["donnees"], ensure_ascii=False)) <= s.LIMITE_CARACTERES
    assert r["reponse_raccourcie"]["listes"] == {"faits": "2000 éléments à l'origine"}
    assert r["donnees"]["date_calcul"] == "x" and r["donnees"]["faits"]


def test_borner_liste_racine():
    donnees, raccourcis = s.borner(list(range(50_000)), limite=1000)
    assert len(json.dumps(donnees)) <= 1000 and raccourcis == {"(racine)": 50_000}


async def test_debit():
    temps = [0.0]
    envoye = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        envoye.append(message)

    d = Debit(app, par_client=2, total=3, horloge=lambda: temps[0])

    def scope(ip):
        return {
            "type": "http",
            "headers": [(b"x-forwarded-for", f"1.2.3.4, {ip}".encode())],
            "client": ("127.0.0.1", 1),
        }

    statuts = []
    for ip in ["10.0.0.1", "10.0.0.1", "10.0.0.1", "10.0.0.2", "10.0.0.3"]:
        envoye.clear()
        await d(scope(ip), None, send)
        statuts.append(envoye[0]["status"])
    # 2 par client, 3 en tout ; l'adresse retenue est la dernière (ajoutée par Apache), pas 1.2.3.4
    assert statuts == [200, 200, 429, 200, 429]
    temps[0] = 61.0
    envoye.clear()
    await d(scope("10.0.0.1"), None, send)
    assert envoye[0]["status"] == 200


async def test_seulement_post():
    envoye = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        envoye.append(message)

    for methode, attendu in [("GET", 405), ("DELETE", 405), ("POST", 200)]:
        envoye.clear()
        await SeulementPost(app)({"type": "http", "method": methode}, None, send)
        assert envoye[0]["status"] == attendu


async def test_appels_lents_en_parallele():
    """S3 (audit du 14/12/2026) : un appel lent à l'API ne bloque pas les autres sessions. Les outils sont
    synchrones et le SDK les fait tourner dans un fil ; si une version du SDK les appelait dans la boucle
    d'événements, deux appels d'une seconde dureraient deux secondes."""
    import time

    import anyio

    def lente(chemin, params):
        time.sleep(1)
        return {"ok": True}

    serveur = s.creer_serveur(lente)
    resultats = []

    async def un_appel():
        async with Client(serveur) as client:
            r = await client.call_tool("catalogue", {})
        resultats.append(r.is_error)

    debut = time.monotonic()
    async with anyio.create_task_group() as groupe:
        for _ in range(3):
            groupe.start_soon(un_appel)
    assert resultats == [False, False, False]
    assert time.monotonic() - debut < 2
