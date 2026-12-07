# ruff: noqa: E501
"""Registre des actes structurants (étude du 05/12/2026, docs/synthese/etude-registre-actes.md) : critère
strict « texte modifié », filtre de collecte et transformation. Phrases tirées du fonds JORF."""

import datetime as dt

import pytest

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import actes as a
from donnees.models import ActeStructurant, ModificationActe
from donnees.transformation import Transformation


def _article(texte, nature="LOI", num="2021-646", publi="2021-05-26", cid="JORFTEXT000043530276", art="52"):
    return (
        f"<ARTICLE><META><META_SPEC><META_ARTICLE><NUM>{art}</NUM></META_ARTICLE></META_SPEC></META>"
        f'<CONTEXTE><TEXTE cid="{cid}" date_publi="{publi}" date_signature="2021-05-25" nature="{nature}" num="{num}">'
        f'<TITRE_TXT id_txt="{cid}">LOI n° {num} du 25 mai 2021 pour une sécurité globale préservant les libertés</TITRE_TXT>'
        f"</TEXTE></CONTEXTE><BLOC_TEXTUEL><CONTENU><p>{texte}</p></CONTENU></BLOC_TEXTUEL></ARTICLE>"
    )


def _version(nature="LOI_ORGANIQUE", publi="2011-03-30", num="2011-333", suite=""):
    return (
        f"<TEXTE_VERSION><META><META_SPEC><META_TEXTE_CHRONICLE><NUM>{num}</NUM><DATE_TEXTE>2011-03-29</DATE_TEXTE>"
        f"<DATE_PUBLI>{publi}</DATE_PUBLI></META_TEXTE_CHRONICLE><META_TEXTE_VERSION><TITREFULL>LOI organique n° {num} "
        f"du 29 mars 2011 relative au Défenseur des droits{suite}</TITREFULL></META_TEXTE_VERSION></META_SPEC>"
        f"<META_COMMUN><NATURE>{nature}</NATURE></META_COMMUN></META></TEXTE_VERSION>"
    )


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        (
            "Le code électoral est ainsi modifié : 1° L'article L. 52-1 est complété par un alinéa",
            {"code-electoral"},
        ),
        (
            "L'article 3 de la loi n° 55-385 du 3 avril 1955 relative à l'état d'urgence est complété par un alinéa ainsi rédigé",
            {"55-385"},
        ),
        # le texte cité ailleurs que dans la proposition qui modifie ne compte pas (critère strict)
        (
            "Pour l'application de la loi n° 78-17 du 6 janvier 1978, le présent article s'applique. Le code de la santé publique est ainsi modifié : 1°",
            set(),
        ),
        # « L. 52-1 » ne coupe pas la proposition
        (
            "Le troisième alinéa de l'article L. 52-1 du code électoral est remplacé par deux alinéas",
            {"code-electoral"},
        ),
        # deux textes dans le même article
        (
            "Le code de la sécurité intérieure est ainsi modifié : 1° … ; II. - La loi du 29 juillet 1881 sur la liberté de la presse est ainsi modifiée : 1°",
            {"csi", "1881-presse"},
        ),
    ],
)
def test_modifications(texte, attendu):
    assert set(a.modifications(texte)) == attendu


def test_phrase_citee():
    m = a.modifications("I. - Le code électoral est ainsi modifié : 1° L'article L. 1er est abrogé.")
    assert m == {"code-electoral": "I. - Le code électoral est ainsi modifié"}


def test_phrase_pas_coupee_apres_l():
    m = a.modifications(
        "Après l'article L. 742-11 du code de la sécurité intérieure, il est inséré un article L. 742-11-1 ainsi rédigé : « Art. »"
    )
    assert m == {
        "csi": "Après l'article L. 742-11 du code de la sécurité intérieure, il est inséré un article L. 742-11-1 ainsi rédigé"
    }


def test_phrase_longue_pas_coupee_dans_un_mot():
    # 06/12/2026 : « erdit le remisage… » (loi n° 2026-798, art. 7), fenêtre de 300 caractères ouverte dans « interdit »
    debut = "Il est interdit le remisage " + "d'engins motorisés " * 20
    m = a.modifications(debut + "du code de la sécurité intérieure est ainsi modifié : 1°")
    phrase = m["csi"]
    assert phrase.startswith("… ") and phrase.endswith("est ainsi modifié")
    mot = phrase[2:].split(" ", 1)[0]
    assert (" " + mot) in (" " + debut)


def test_phrase_commence_apres_le_texte_insere():
    # 07/12/2026 : la fin du texte inséré par le II (« … à cet effet. ») précédait la proposition du III
    texte = (
        "« Art. L. 211-11-3. - Est interdit le remisage d'engins motorisés dans les caves, sauf lorsque ces "
        "espaces ont été spécialement aménagés à cet effet. » III. - Le livre II du code de la sécurité "
        "intérieure est ainsi modifié : 1°"
    )
    assert (
        a.modifications(texte)["csi"]
        == "III. - Le livre II du code de la sécurité intérieure est ainsi modifié"
    )
    texte = "« Art. 1. - Texte inséré ; » II. - Le code de la sécurité intérieure est ainsi modifié : 1°"
    assert a.modifications(texte)["csi"] == "II. - Le code de la sécurité intérieure est ainsi modifié"


def test_cibles_et_choix_du_modele():
    assert {c: lib for c, (lib, _) in a.CIBLES.items()} == dict(ModificationActe.Cible.choices)


def test_filtre_articles():
    assert a.garder_article(_article("Le code de la sécurité intérieure est ainsi modifié :"))
    assert a.garder_article(_article("Le code électoral est ainsi modifié :", nature="ORDONNANCE"))
    # décret, texte d'avant 1990, article sans modification d'un texte de la liste : écartés
    assert not a.garder_article(_article("Le code électoral est ainsi modifié :", nature="DECRET"))
    assert not a.garder_article(_article("Le code électoral est ainsi modifié :", publi="1988-01-12"))
    assert not a.garder_article(_article("Le code pénal est ainsi modifié :"))


def test_filtre_versions():
    assert a.garder_version(_version())
    assert a.garder_version(_version(nature="LOI_CONSTIT"))
    assert not a.garder_version(_version(nature="LOI"))
    assert not a.garder_version(_version(publi="1989-12-30"))
    # un rectificatif est un texte à part au Journal officiel, pas un acte
    assert not a.garder_version(_version(suite=" (rectificatif)"))


def test_lire_article():
    x = a.lire_article(_article("Le code de la sécurité intérieure est ainsi modifié : 1°"))
    assert x["texte_cid"] == "JORFTEXT000043530276"
    assert (x["nature"], x["numero"], x["article"]) == ("LOI", "2021-646", "52")
    assert x["date"] == dt.date(2021, 5, 25) and x["date_publication"] == dt.date(2021, 5, 26)
    assert x["titre"].startswith("LOI n° 2021-646")
    assert x["modifications"] == {"csi": "Le code de la sécurité intérieure est ainsi modifié"}


@pytest.fixture
def bruts(db):
    c = Collecte.objects.create(source=Source.JORF_ACTES, url="https://x", nom_fichier="x", statut="ok")

    def creer(ident, xml):
        return EnregistrementBrut.objects.create(
            source=Source.JORF_ACTES, identifiant_source=ident, empreinte=ident.ljust(64, "0")[:64],
            contenu={"xml": xml}, premiere_collecte=c, derniere_collecte=c,
        )  # fmt: skip

    return creer


def test_transformation(bruts):
    bruts("JORFTEXT000023781167", _version())
    bruts("JORFARTI1", _article("Le code de la sécurité intérieure est ainsi modifié : 1°", art="1"))
    bruts(
        "JORFARTI2",
        _article("La loi du 29 juillet 1881 sur la liberté de la presse est ainsi modifiée : 1°", art="52"),
    )
    t = Transformation()
    t.actes_structurants()
    assert ActeStructurant.objects.count() == 2
    lo = ActeStructurant.objects.get(identifiant_source="JORFTEXT000023781167")
    assert (lo.nature, lo.numero, lo.date_publication) == ("LOI_ORGANIQUE", "2011-333", dt.date(2011, 3, 30))
    assert not lo.modifications.exists()
    loi = ActeStructurant.objects.get(numero="2021-646")
    assert loi.url_source == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000043530276"
    assert sorted(loi.modifications.values_list("texte_modifie", "article")) == [
        ("1881-presse", "52"),
        ("csi", "1"),
    ]
    assert t.rapport.comptes["actes_structurants"] == 2


def test_api_registre(client, bruts):
    from django.utils import timezone

    from donnees.models import DecisionHistoriqueCC

    assert client.get("/api/registre-actes/resume").status_code == 503  # registre vide : pas une page à zéro
    bruts("JORFTEXT000023781167", _version())
    brut = bruts(
        "JORFARTI1",
        _article(
            "Le code électoral est ainsi modifié : 1°", num="2001-1", publi="2001-01-05", cid="JORFTEXT1"
        ),
    )
    bruts(
        "JORFARTI2", _article("La loi du 29 juillet 1881 sur la liberté de la presse est ainsi modifiée : 1°")
    )
    Transformation().actes_structurants()
    DecisionHistoriqueCC.objects.create(
        identifiant_source="d", enregistrement_brut=brut, date_verification=timezone.now(), ecli="ECLI:FR:CC:2000:2000-1.DC",
        numero="2000-1 DC", date=dt.date(2000, 12, 28), legislature=11, solution_brute="Conformité",
        issue_principale="conformite", loi_numero="2001-1", url_cc="https://www.conseil-constitutionnel.fr/x",
    )  # fmt: skip

    resume = client.get("/api/registre-actes/resume").json()
    assert resume == [
        {"annee": 2021, "nature": "LOI", "textes": ["1881-presse"]},
        {"annee": 2011, "nature": "LOI_ORGANIQUE", "textes": []},
        {"annee": 2001, "nature": "LOI", "textes": ["code-electoral"]},
    ]
    actes = client.get("/api/registre-actes", {"texte": "code-electoral"}).json()
    assert [a["numero"] for a in actes] == ["2001-1"]
    assert actes[0]["modifications"][0]["phrase"] == "Le code électoral est ainsi modifié"
    assert actes[0]["decisions"] == [
        {
            "numero": "2000-1 DC",
            "date": "2000-12-28",
            "issue": "Conformité",
            "url": "https://www.conseil-constitutionnel.fr/x",
        }
    ]
    assert [a["numero"] for a in client.get("/api/registre-actes", {"depuis": 2011}).json()] == [
        "2021-646",
        "2011-333",
    ]
    assert [a["numero"] for a in client.get("/api/registre-actes", {"nature": "LOI_ORGANIQUE"}).json()] == [
        "2011-333"
    ]
    assert client.get("/api/registre-actes", {"depuis": 1990, "page": 3}).json() == []
    csv = client.get("/api/export/registre-actes.csv").content.decode("utf-8-sig").splitlines()
    assert len(csv) == 4 and csv[0].startswith("nature;numero;date;")
