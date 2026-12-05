"""Nominations au Conseil constitutionnel depuis 1959 : lecture de la page des membres et des fiches, collecte,
transformation (étude du 05/12/2026)."""
# ruff: noqa: E501

import datetime as dt

import pytest

from collecte import service, site_cc
from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import nominations_conseil as n
from donnees.models import NominationConseil, VoteCommissionNomination
from donnees.transformation import Transformation


def _bloc(chemin, nom, fonction, nomination, observation=""):
    obs = (
        f'<div class="clearfix text-formatted field field--name-field-observation field--type-text-long"><p>{observation}</p> </div>'
        if observation
        else ""
    )
    return (
        f'<article data-date-prise-fonction="x" class="node node--type-membre node--promoted"> <a href="{chemin}" rel="bookmark">'
        f'<div class="right"> <div class="title" data-nom="X">{nom}</div> <div class="details">'
        f'<div class="field field--name-field-texte-fonction field--type-string">{fonction}</div>'
        f'<div class="field field--name-field-texte-nomination field--type-string">{nomination}</div>{obs}'
        f"</div></div></a> </article>"
    )


LISTE = (
    "<html>"
    + "".join(
        [
            _bloc(
                "/membres/jacques-mezard",
                "Jacques MÉZARD",
                "En fonction depuis le 12 mars 2019",
                "Nommé le 22 février 2019 par le Président de la République",
            ),
            _bloc(
                "/membres/jules-antonini",
                "Jules ANTONINI",
                "En fonction du 8 avril 1967 au 2 mars 1971",
                "Nommé le 4 avril 1967 par le Président de l’Assemblée Nationale",
            ),
            _bloc(
                "/membres/laurence-vichnievsky",
                "Laurence VICHNIEVSKY",
                "En fonction depuis le 8 mars 2025",
                "Nommée le 19 février 2025 par la Présidente de l'Assemblée nationale",
            ),
            _bloc(
                "/membres/jacques-chirac",
                "Jacques CHIRAC",
                "En fonction de mai 2007 au 26 septembre 2019",
                "Membre de droit en tant qu'ancien Président de la République",
                "Décédé en cours de mandat",
            ),
        ]
    )
    + "</html>"
)

FICHE = (
    '<div class="field field--name-field-texte-fonction">En fonction depuis le 12 mars 2019</div>'
    '<div class="clearfix text-formatted field field--name-field-texte field--type-text-long"><h2>Formation</h2> <ul><li>Diplôme d’études supérieures de droit privé</li></ul>'
    "<h2>Carrière</h2> <h3>Mandats parlementaires</h3> <ul><li>2008 / 2017&nbsp;: Sénateur du Cantal</li></ul>"
    "<h3>Fonctions gouvernementales</h3> <ul><li>2017&nbsp;: Ministre de l'agriculture</li><li>2017 / 2018&nbsp;: Ministre de la cohésion des territoires</li></ul></div>"
)


def test_lire_liste():
    m = {x["nom"]: x for x in n.lire_liste(LISTE)}
    assert len(m) == 4
    assert m["Jacques MÉZARD"]["autorite"] == "Président de la République"
    assert m["Jacques MÉZARD"]["date_nomination"] == dt.date(2019, 2, 22)
    assert (
        m["Jacques MÉZARD"]["date_debut"] == dt.date(2019, 3, 12) and m["Jacques MÉZARD"]["date_fin"] is None
    )
    assert m["Jules ANTONINI"]["autorite"] == "Président de l'Assemblée nationale"
    assert m["Jules ANTONINI"]["date_fin"] == dt.date(1971, 3, 2)
    assert m["Laurence VICHNIEVSKY"]["autorite"] == "Président de l'Assemblée nationale"
    chirac = m["Jacques CHIRAC"]
    assert chirac["qualite"] == "de_droit" and chirac["autorite"] == "" and chirac["date_nomination"] is None
    assert (
        chirac["date_debut"] == dt.date(2007, 5, 1) and chirac["observation"] == "Décédé en cours de mandat"
    )


def test_lire_fiche():
    assert n.lire_fiche(FICHE) == [
        {"rubrique": "Formation", "sous_rubrique": "", "lignes": ["Diplôme d’études supérieures de droit privé"]},
        {"rubrique": "Carrière", "sous_rubrique": "Mandats parlementaires", "lignes": ["2008 / 2017 : Sénateur du Cantal"]},
        {"rubrique": "Carrière", "sous_rubrique": "Fonctions gouvernementales",
         "lignes": ["2017 : Ministre de l'agriculture", "2017 / 2018 : Ministre de la cohésion des territoires"]},
    ]  # fmt: skip


def test_titulaire():
    a = n.autorites()
    assert n.titulaire("Président de la République", dt.date(2019, 2, 22), a) == "Emmanuel Macron"
    assert (
        n.titulaire("Président de l'Assemblée nationale", dt.date(1967, 4, 4), a) == "Jacques Chaban-Delmas"
    )
    assert n.titulaire("Président de l'Assemblée nationale", dt.date(2007, 2, 22), a) == "Jean-Louis Debré"
    assert n.titulaire("Président du Sénat", dt.date(2025, 2, 19), a) == "Gérard Larcher"
    # après la date de lecture du fichier : inconnu, signalé par la transformation
    assert n.titulaire("Président de la République", dt.date(2028, 2, 20), a) == ""
    assert n.titulaire("", dt.date(2019, 2, 22), a) == ""


def test_autorites_sans_chevauchement():
    a = n.autorites()
    for autorite in {x["autorite"] for x in a}:
        periodes = sorted((x["debut"], x["fin"] or dt.date.max) for x in a if x["autorite"] == autorite)
        for (d1, f1), (d2, _) in zip(periodes, periodes[1:], strict=False):
            assert d1 <= f1 <= d2, (autorite, d1, f1, d2)


def test_collecte_et_transformation(db):
    pages = {
        site_cc.LISTE_MEMBRES: LISTE,
        "https://www.conseil-constitutionnel.fr/membres/jacques-mezard": FICHE,
    }
    lecteur = site_cc.Lecteur(obtenir=pages.get, dormir=lambda s: None)
    plan = [
        "https://www.conseil-constitutionnel.fr/membres/jacques-mezard",
        "https://www.conseil-constitutionnel.fr/decision/x",
    ]
    c = service.collecter_membres_cc(plan, lecteur)
    assert c.statut == Collecte.Statut.OK and lecteur.requetes == 2
    assert EnregistrementBrut.objects.filter(source=Source.CC_MEMBRES).count() == 2
    # nuit suivante : la fiche n'est plus relue, la page des membres l'est
    lecteur2 = site_cc.Lecteur(obtenir=pages.get, dormir=lambda s: None)
    service.collecter_membres_cc(plan, lecteur2)
    assert lecteur2.requetes == 1

    t = Transformation()
    t.nominations_conseil()
    assert NominationConseil.objects.count() == 4
    mezard = NominationConseil.objects.get(nom="Jacques MÉZARD")
    assert mezard.titulaire == "Emmanuel Macron"
    assert mezard.fiche[1]["sous_rubrique"] == "Mandats parlementaires"
    assert mezard.url_source == "https://www.conseil-constitutionnel.fr/membres/jacques-mezard"
    assert NominationConseil.objects.get(nom="Jules ANTONINI").titulaire == "Jacques Chaban-Delmas"
    assert t.rapport.comptes["nominations_conseil_sans_fiche"] == 3
    assert t.rapport.comptes["nominations_conseil_sans_titulaire"] == 0
    # votes des commissions : tous chargés ; ceux de Mézard (21/02/2019) reliés à sa nomination (22/02/2019)
    assert t.rapport.comptes["votes_nominations"] == VoteCommissionNomination.objects.count() == 28
    assert {v.chambre for v in mezard.votes_commissions.all()} == {"an", "senat"}


def test_page_des_membres_vide(db):
    lecteur = site_cc.Lecteur(obtenir=lambda url: "<html></html>", dormir=lambda s: None)
    assert service.collecter_membres_cc([], lecteur).statut == Collecte.Statut.ECHEC


def test_votes_registre_coherent():
    votes = n.votes()
    assert len(votes) == 28
    sans_vote = [v for v in votes if v["votants"] is None]
    assert {v["date"] for v in sans_vote} == {dt.date(2010, 2, 24)}  # auditions sans vote
    assert all(v["chambre"] in ("an", "senat") and v["source"].startswith("https://") for v in votes)
    # cumuls publiés des nominations du Président de la République (comptes rendus du Sénat)
    publies = {"Nicole Maestracci": (71, 49, 22), "Laurent Fabius": (39, 38, 1), "Jacques Mézard": (31, 29, 2),
               "Jacqueline Gourault": (72, 41, 31), "Richard Ferrand": (97, 39, 58)}  # fmt: skip
    for nom, attendu in publies.items():
        lignes = [v for v in votes if v["nom"] == nom]
        assert len(lignes) == 2
        assert tuple(sum(v[k] for v in lignes) for k in ("exprimes", "pour", "contre")) == attendu


def test_votes_incoherents_refuses(tmp_path):
    f = tmp_path / "v.csv"
    f.write_text("nom;autorite;chambre;date;votants;blancs_nuls;exprimes;pour;contre;source;remarque\n"
                 "X;Président du Sénat;senat;2020-01-01;10;0;10;6;5;https://x;\n", encoding="utf-8")  # fmt: skip
    with pytest.raises(ValueError):
        n.votes(f)


def test_nomination_du_vote():
    class Nom:
        def __init__(self, nom, jour):
            self.nom, self.date_nomination = nom, jour

    bazy = Nom("Claire BAZY MALAURIE", dt.date(2010, 8, 31))
    vote = {"nom": "Claire Bazy Malaurie", "date": dt.date(2010, 8, 31)}
    assert n.nomination_du_vote(vote, [bazy]) is bazy
    # date du Conseil antérieure au vote (Maestracci : 12/02/2013, vote le 20)
    m = Nom("Nicole MAESTRACCI", dt.date(2013, 2, 12))
    assert n.nomination_du_vote({"nom": "Nicole Maestracci", "date": dt.date(2013, 2, 20)}, [m]) is m
    # nouveau mandat de 2013 : pas de nomination distincte sur la page des membres
    assert n.nomination_du_vote({**vote, "date": dt.date(2013, 2, 20)}, [bazy]) is None
    assert n.nomination_du_vote({"nom": "Jacques Mézard", "date": dt.date(2019, 2, 21)},
                                [Nom("Jacques MÉZARD", dt.date(2019, 2, 22))]) is not None  # fmt: skip


def test_api_votes(db, client):
    Transformation().votes_nominations([])
    r = client.get("/api/conseil/nominations/votes").json()
    # 28 lignes ; 6 nominations du Président de la République, entendues par les deux commissions
    assert len(r) == 22
    ferrand = next(x for x in r if x["nom"] == "Richard Ferrand")
    assert (ferrand["exprimes"], ferrand["contre"], ferrand["seuil"]) == (97, 58, 59)
    assert len(ferrand["commissions"]) == 2
    charasse = next(x for x in r if x["nom"] == "Michel Charasse")
    assert charasse["seuil"] is None and charasse["commissions"][0]["votants"] is None
    assert max(x["contre"] - x["seuil"] for x in r if x["seuil"] is not None) < 0  # aucune empêchée


def test_api_nominations_et_fiche(db, client):
    pages = {
        site_cc.LISTE_MEMBRES: LISTE,
        "https://www.conseil-constitutionnel.fr/membres/jacques-mezard": FICHE,
    }
    service.collecter_membres_cc(
        ["https://www.conseil-constitutionnel.fr/membres/jacques-mezard"],
        site_cc.Lecteur(obtenir=pages.get, dormir=lambda s: None),
    )
    Transformation().nominations_conseil()
    r = client.get("/api/conseil/nominations").json()
    mezard = next(x for x in r if x["nom"] == "Jacques MÉZARD")
    assert "fiche" not in mezard and mezard["rubriques"] > 0  # parcours à part : liste légère
    assert [v["date"] for v in mezard["votes"]] == ["2019-02-21"]
    assert {c["chambre"] for c in mezard["votes"][0]["commissions"]} == {"an", "senat"}
    f = client.get("/api/conseil/nominations/fiche?membre=/membres/jacques-mezard").json()
    assert f["fiche"][1]["sous_rubrique"] == "Mandats parlementaires"
    assert client.get("/api/conseil/nominations/fiche?membre=/membres/inconnu").status_code == 404
