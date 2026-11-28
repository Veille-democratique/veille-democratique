# ruff: noqa: E501  (réponses simulées sur une ligne)
"""API Légifrance : règles d'usage du client (collecte/legifrance.py), historique d'un article
(donnees/legifrance.py) et collecte de nuit. Aucun accès réseau : l'API est simulée."""

import datetime as dt
import json

import pytest
from django.utils import timezone

from collecte import legifrance, service
from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import legifrance as historique
from donnees.models import Censure, DecisionCC, DispositionCensuree, Legislature

MS = lambda jour: int(dt.datetime.fromisoformat(jour).replace(tzinfo=dt.UTC).timestamp() * 1000)  # noqa: E731

LIEN_2010 = {
    "textCid": "JORFTEXT1",
    "textTitle": "LOI n° 2010-729 du 30 juin 2010",
    "linkType": "MODIFICATION",
    "natureText": "LOI",
    "dateSignaTexte": "2010-06-30",
    "dateDebutCible": "2010-07-01",
}
LIEN_2015 = {**LIEN_2010, "textCid": "JORFTEXT2", "textTitle": "LOI n° 2015-1 du 2 janvier 2015"}
LIEN_2015["dateDebutCible"] = "2015-01-03"
V1 = {
    "id": "LEGIARTI1",
    "dateDebut": MS("2010-07-01"),
    "texte": "Il est saisi ou, à défaut, par la notoriété",
}
V2 = {
    "id": "LEGIARTI2",
    "dateDebut": MS("2015-01-03"),
    "texte": "Il est saisi ou, à défaut, par la notoriété !",
}
VERSIONS = [
    {"id": "LEGIARTI1", "dateDebut": V1["dateDebut"]},
    {"id": "LEGIARTI2", "dateDebut": V2["dateDebut"]},
]
REPONSES = {
    "/list/code": {
        "totalResultNumber": 1,
        "results": [{"id": "LEGITEXT1", "etat": "VIGUEUR", "titre": "Code de la santé publique"}],
    },
    "/consult/getArticleWithIdAndNum": {"article": {**V2, "articleVersions": VERSIONS}},
    "LEGIARTI1": {"article": {**V1, "lienModifications": [LIEN_2010]}},
    "LEGIARTI2": {"article": {**V2, "lienModifications": [LIEN_2015]}},
}


class FausseApi:
    """Simule PISTE : jeton, puis réponses selon le chemin (et l'identifiant pour getArticle)."""

    def __init__(self, codes=None):
        self.appels, self.codes = [], list(codes or [])

    def __call__(self, url, donnees, entetes):
        self.appels.append(url)
        if url == legifrance.JETON:
            assert b"client_secret=secret" in donnees
            return 200, json.dumps({"access_token": "jeton", "expires_in": 3600}).encode()
        assert entetes["Authorization"] == "Bearer jeton"
        if self.codes:
            return self.codes.pop(0), b"{}"
        chemin = url.removeprefix(legifrance.BASE)
        cle = json.loads(donnees).get("id") if chemin == "/consult/getArticle" else chemin
        return 200, json.dumps(REPONSES[cle]).encode()


@pytest.fixture
def piste(monkeypatch):
    monkeypatch.setenv("PISTE_CLIENT_ID", "id")
    monkeypatch.setenv("PISTE_CLIENT_SECRET", "secret")


def _api(fausse, **options):
    c = Collecte.objects.create(source=Source.LEGIFRANCE, url=legifrance.BASE, nom_fichier="api", statut="ok")
    return legifrance.Api(c, envoyer=fausse, dormir=lambda s: None, **options)


def test_reponse_gardee_et_jamais_redemandee(db, piste):
    fausse = FausseApi()
    api = _api(fausse)
    assert api.post("/list/code", {"pageSize": 100})[0] == 200
    assert api.post("/list/code", {"pageSize": 100})[0] == 200
    assert fausse.appels == [legifrance.JETON, legifrance.BASE + "/list/code"]  # un seul jeton, une question
    (brut,) = EnregistrementBrut.objects.filter(source=Source.LEGIFRANCE)
    assert brut.contenu["question"] == {"pageSize": 100} and "secret" not in json.dumps(brut.contenu)
    # une autre exécution relit la réponse gardée ; hors ligne, une question jamais posée reste sans réponse
    hors_ligne = legifrance.Api(hors_ligne=True)
    assert hors_ligne.post("/list/code", {"pageSize": 100})[0] == 200
    assert hors_ligne.post("/list/code", {"pageSize": 50}) == (None, None)


def test_429_un_seul_nouvel_essai_puis_arret_sans_garder(db, piste):
    attentes = []
    fausse = FausseApi(codes=[429, 503])
    api = legifrance.Api(_api(fausse).collecte, envoyer=fausse, dormir=attentes.append)
    with pytest.raises(legifrance.Arret) as e:
        api.post("/list/code", {})
    assert e.value.nature == "indisponible" and legifrance.ATTENTE_REESSAI in attentes
    assert api.requetes["/list/code"] == 2
    assert not EnregistrementBrut.objects.filter(source=Source.LEGIFRANCE).exists()


def test_espacement_et_budget(db, piste):
    attentes = []
    fausse = FausseApi()
    api = legifrance.Api(_api(fausse).collecte, envoyer=fausse, dormir=attentes.append, budget=2)
    api.post("/list/code", {"a": 1})
    with pytest.raises(legifrance.Arret) as e:
        api.post("/list/code", {"a": 2})
    assert e.value.nature == "budget" and api.requetes.total() == 2
    assert attentes and all(0 < a <= legifrance.INTERVALLE for a in attentes)


def test_401_non_garde(db, piste):
    api = _api(FausseApi(codes=[401]))
    with pytest.raises(legifrance.Arret) as e:
        api.post("/list/code", {})
    assert e.value.nature == "jeton"
    assert not EnregistrementBrut.objects.filter(source=Source.LEGIFRANCE).exists()


def test_remonter_les_mots(db, piste):
    api = _api(FausseApi())
    table = historique.codes(api)
    legitext = historique.trouver_code(table, "code de la santé publique")[0]
    r = historique.remonter(api, legitext, "L3213-2", ["par la notoriété"], "2016-01-01", "2015-06-03")
    # les mots figurent dans les deux versions : la plus ancienne, créée par la loi de 2010, est retenue
    assert r["etape"] == "résolu" and r["version_retenue"] == "LEGIARTI1" and r["premiere_version"]
    assert r["texte"] == "LOI n° 2010-729 du 30 juin 2010" and r["textes"][0]["cid"] == "JORFTEXT1"
    # sans mots : version en vigueur à la date de saisine
    r = historique.remonter(api, legitext, "L3213-2", [], "2016-01-01", "2015-06-03")
    assert r["version_retenue"] == "LEGIARTI2" and r["texte"].startswith("LOI n° 2015-1")


def _disposition_non_rattachee():
    leg = Legislature.objects.create(numero=14, date_debut=dt.date(2012, 6, 20))
    brut = EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="x",
        empreinte="0" * 64,
        contenu={},
        premiere_collecte=Collecte.objects.create(
            source=Source.CONSTIT, url="https://x", nom_fichier="x", statut="ok"
        ),
        derniere_collecte=Collecte.objects.first(),
    )
    d = DecisionCC.objects.create(
        ecli="ECLI:FR:CC:2016:2016.1.QPC",
        numero="2016-1",
        nature=DecisionCC.Nature.QPC,
        date=dt.date(2016, 1, 1),
        date_saisine=dt.date(2015, 6, 3),
        solution_brute="Non conformité totale",
        issue_principale=DecisionCC.Issue.NC_TOTALE,
        legislature=leg,
        identifiant_source="x",
        enregistrement_brut=brut,
        date_verification=timezone.now(),
    )
    c = Censure.objects.create(
        decision=d,
        rang=1,
        motif=Censure.Motif.FOND,
        extrait="…",
        identifiant_source="x",
        enregistrement_brut=brut,
        date_verification=timezone.now(),
    )
    for article in ("article L3213-2 du code de la santé publique", "article 12"):
        DispositionCensuree.objects.create(
            censure=c,
            article=article,
            mots="par la notoriété",
            au_dispositif=True,
            mode_rattachement=DispositionCensuree.Rattachement.NON_RATTACHE,
        )


def test_collecte_de_nuit(db, piste):
    _disposition_non_rattachee()
    assert [a["numero"] for a in service.articles_a_rattacher()] == ["L3213-2"]  # l'article de loi est écarté
    fausse = FausseApi()
    (c,) = service.collecter_legifrance(envoyer=fausse, dormir=lambda s: None)
    assert c.statut == "ok" and c.message.startswith("terminé : 1 articles, 1 résolus")
    assert "5 requêtes" in c.message  # jeton, liste des codes, article, deux versions
    # la nuit suivante, rien n'est redemandé
    (c,) = service.collecter_legifrance(envoyer=fausse, dormir=lambda s: None)
    assert "0 requêtes" in c.message and len(fausse.appels) == 5


def test_collecte_interrompue_alerte_la_deuxieme_nuit(db, piste):
    _disposition_non_rattachee()
    (c,) = service.collecter_legifrance(envoyer=FausseApi(codes=[500, 500]), dormir=lambda s: None)
    assert c.statut == "ok" and c.message.startswith("interrompu (indisponible)")
    (c,) = service.collecter_legifrance(envoyer=FausseApi(codes=[500, 500]), dormir=lambda s: None)
    assert c.statut == "echec"


def test_sans_identifiants_aucune_requete(db):
    (c,) = service.collecter_legifrance(envoyer=lambda *a: pytest.fail("appel"))
    assert c.statut == "ok" and "identifiants PISTE absents" in c.message


def test_reseau_coupe_dans_les_tests():
    import socket

    with pytest.raises(RuntimeError, match="accès réseau interdit"):
        socket.create_connection(("192.0.2.1", 443), timeout=1)


def test_table_des_matieres_reduite_meme_resultat():
    table = {
        "sections": [
            {"articles": [{"num": "L1", "id": "LEGIARTIa"}, {"num": "L2", "id": "LEGIARTIb"}]},
            {"sections": [{"articles": [{"num": "L2", "id": "LEGIARTIc"}]}], "id": "LEGISCTA1", "num": "L2"},
        ]
    }

    class Table:
        def __init__(self, rep):
            self.rep = rep

        def post(self, chemin, corps):
            return 200, self.rep

    reduite = legifrance.articles_table(table)
    assert len(reduite["articles"]) == 3
    for num in ("L1", "L2", "L3"):
        assert historique.chercher(Table(table), "T", num, "2020-01-01") == historique.chercher(
            Table(reduite), "T", num, "2020-01-01"
        )


def test_transformation_rattachement_probable(db):
    from donnees.models import Loi
    from donnees.transformation import Transformation

    c = Collecte.objects.create(source=Source.CONSTIT, url="https://x", nom_fichier="c", statut="ok")
    texte = (
        "Le Conseil constitutionnel a été saisi le 3 juin 2015 par le Conseil d'État d'une question prioritaire "
        "de constitutionnalité. Cette question est relative à la conformité aux droits et libertés que la "
        "Constitution garantit de l'article L. 3213-2 du code de la santé publique. Au vu des textes suivants : "
        "1. Le Conseil constitutionnel est saisi de l'article L. 3213-2. 8. Les mots « par la notoriété » "
        "figurant à l'article L. 3213-2 sont contraires à la Constitution. LE CONSEIL CONSTITUTIONNEL DÉCIDE : "
        "Article 1er.- Les mots « par la notoriété » figurant à l'article L. 3213-2 du code de la santé "
        "publique sont contraires à la Constitution. Article 2.- Cette décision sera publiée. Délibéré par le"
    )
    xml = (
        "<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>CONSTEXT1</ID><NATURE>QPC</NATURE></META_COMMUN>"
        "<META_SPEC><META_JURI><NUMERO>2015-480</NUMERO><DATE_DEC>2015-09-17</DATE_DEC>"
        "<SOLUTION>Non conformité partielle</SOLUTION><ECLI>ECLI:FR:CC:2015:2015.480.QPC</ECLI>"
        "</META_JURI></META_SPEC></META>"
        f"<TEXTE><BLOC_TEXTUEL><CONTENU><p>{texte}</p></CONTENU></BLOC_TEXTUEL></TEXTE></TEXTE_JURI_CONSTIT>"
    )
    EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="CONSTEXT1",
        empreinte="1" * 64,
        contenu={"xml": xml},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    # réponses gardées par une collecte précédente
    lf = Collecte.objects.create(
        source=Source.LEGIFRANCE, url=legifrance.BASE, nom_fichier="api", statut="ok"
    )
    questions = [
        ("/list/code", {"pageSize": 100, "pageNumber": 1, "states": ["VIGUEUR", "ABROGE", "VIGUEUR_DIFF"]}),
        ("/consult/getArticleWithIdAndNum", {"id": "LEGITEXT1", "num": "L3213-2"}),
        ("/consult/getArticle", {"id": "LEGIARTI1"}),
        ("/consult/getArticle", {"id": "LEGIARTI2"}),
    ]
    for chemin, corps in questions:
        cle = corps["id"] if chemin == "/consult/getArticle" else chemin
        service.enregistrer(
            lf, [(legifrance.identifiant_question(chemin, corps), {"code": 200, "reponse": REPONSES[cle]})]
        )
    Legislature.objects.create(numero=14, date_debut=dt.date(2012, 6, 20))
    Legislature.objects.create(numero=15, date_debut=dt.date(2017, 6, 21))
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.dos, t.dossiers_json = {}, {}
    t.lois()
    t.decisions()

    (ligne,) = DispositionCensuree.objects.all()
    assert ligne.mode_rattachement == "historique_legifrance" and ligne.article.startswith("article L3213-2")
    assert ligne.brut_legifrance.identifiant_source == legifrance.identifiant_question(
        "/consult/getArticle", {"id": "LEGIARTI1"}
    )
    # loi absente de l'AN, de DOLE et du Sénat : créée depuis le titre et l'identifiant de Légifrance
    loi = ligne.loi_origine
    assert (loi.numero, loi.cid_legifrance, loi.date_promulgation) == (
        "2010-729",
        "JORFTEXT1",
        dt.date(2010, 6, 30),
    )
    assert loi.hors_periode is False and Loi.objects.count() == 1
    assert t.rapport.comptes["historique_loi"] == 1
