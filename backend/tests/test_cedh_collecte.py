"""Collecte CEDH (collecte/hudoc.py, service.collecter_cedh ; étape f, 17/12/2026). Aucune requête réelle :
réponses simulées, au format relevé sur HUDOC les 15 et 16/12/2026."""

import datetime as dt
import json

import pytest
import requests

from collecte import hudoc, site_cc
from collecte.models import Collecte, EnregistrementBrut, Source
from collecte.service import collecter_cedh

pytestmark = pytest.mark.django_db
MAINTENANT = dt.datetime(2026, 12, 17, 4, 40, tzinfo=dt.UTC)


def _item(itemid, titre, date, requete="70945/17", formation="Chamber Judgment"):
    jour = dt.date.fromisoformat(date)
    return (
        f"<item><title>{titre}</title><link>https://hudoc.echr.coe.int/fre?i={itemid}</link>"
        f"<description>{requete} - {formation}</description>"
        f"<pubDate>{jour:%a, %d %b %Y} 00:00:00 GMT</pubDate></item>"
    )


def _rss(*items):
    corps = "".join(items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>HUDOC</title>{corps}</channel></rss>'


def _fiche(itemid, violation="6;6-1", appno="70945/17", titre="AFFAIRE B.G. c. FRANCE"):
    colonnes = {
        "itemid": itemid,
        "docname": titre,
        "appno": appno,
        "violation": violation,
        "nonviolation": "",
        "languageisocode": "FRE",
        "judgementdate": "19/03/2026 00:00:00",
        "conclusion": "Violation de l'article 6 - Droit à un procès équitable",
        "documentcollectionid2": "CASELAW;JUDGMENTS;CHAMBER;FRA;FRE",
        "ecli": "ECLI:CE:ECHR:2026:0319JUD007094517",
    }
    return json.dumps({"resultcount": 1, "results": [{"columns": colonnes}]})


VIDE = json.dumps({"resultcount": 0, "results": []})


class Source_:
    """Réponses simulées : flux des 30 jours, listes annuelles, fiches, fiches d'exécution."""

    def __init__(self, flux="", annees=None, fiches=None, execs=None, erreur=None):
        self.flux, self.annees, self.fiches, self.execs = flux, annees or {}, fiches or {}, execs or {}
        self.erreur, self.urls = erreur, []

    def __call__(self, url):
        self.urls.append(url)
        if self.erreur and self.erreur[0] in url:
            raise self.erreur[1]
        if "transform/rss" in url:
            for annee, xml in self.annees.items():
                if f"{annee}-01-01T00" in url:
                    return xml
            return self.flux or _rss()
        if "execappno" in url:
            return next((v for k, v in self.execs.items() if k.replace("/", "%2F") in url), VIDE)
        return next((v for k, v in self.fiches.items() if k in url), VIDE)


def _collecter(source, budget=50):
    lecteur = site_cc.Lecteur(obtenir=source, dormir=lambda s: None)
    return collecter_cedh(lecteur=lecteur, budget=budget, maintenant=MAINTENANT), lecteur


def test_adresses():
    flux = hudoc.adresse_flux(dt.date(2025, 1, 1), dt.date(2025, 12, 31))
    assert "respondent=%22FRA%22" in flux and "kpdate%3E=%222025-01-01T00:00:00.0Z%22" in flux
    assert "france" not in flux.lower().replace("respondent", "")  # jamais de mot-clé (étude, § 6 bis)
    assert "(itemid:%22001-249137%22)" in hudoc.adresse_fiche(
        "001-249137"
    ) and "length=1" in hudoc.adresse_fiche("x")
    assert "(execappno:%229671%2F15%22)" in hudoc.adresse_exec("9671/15")
    assert hudoc.lien_public("001-249137") == "https://hudoc.echr.coe.int/fre?i=001-249137"


def test_flux_et_versions_d_un_meme_arret():
    entrees = hudoc.lire_flux(
        _rss(
            _item("001-2", "CASE OF B.G. v. FRANCE", "2026-03-19"),
            _item("001-1", "AFFAIRE B.G. c. FRANCE", "2026-03-19"),
            _item("001-3", "AFFAIRE X c. FRANCE", "2026-01-15", requete="1/20"),
        )
    )
    assert entrees[0]["date"] == "2026-03-19" and entrees[0]["requetes"] == ["70945/17"]
    distincts = hudoc.arrets_distincts(entrees)
    assert [e["itemid"] for e in distincts] == ["001-1", "001-3"]  # version française, du plus récent


def test_flux_au_format_inattendu():
    with pytest.raises(ValueError):
        hudoc.lire_flux("<html><body>maintenance</body></html>")


def test_premiere_nuit_flux_puis_fiches_puis_annees_dans_le_budget():
    source = Source_(
        flux=_rss(_item("001-9", "AFFAIRE R c. FRANCE", "2026-12-03", requete="5/24")),
        annees={
            2026: _rss(
                *(
                    _item(f"001-{i}", f"AFFAIRE {i} c. FRANCE", "2026-06-01", requete=f"{i}/22")
                    for i in range(10, 16)
                )
            )
        },
        fiches={"001-9": _fiche("001-9", appno="5/24")},
    )
    (arrets,), lecteur = _collecter(source, budget=5)
    assert lecteur.requetes == 5
    assert "transform/rss" in source.urls[0] and "001-9" in source.urls[1]  # flux, puis sa fiche
    assert "2026-01-01T00" in source.urls[2]  # liste de l'année en cours
    assert arrets.statut == Collecte.Statut.OK and "fiches restant à lire : 4" in arrets.message
    gardes = set(
        EnregistrementBrut.objects.filter(source=Source.CEDH_ARRETS).values_list(
            "identifiant_source", flat=True
        )
    )
    assert {"flux", "liste-2026", "001-9"} <= gardes
    assert (
        EnregistrementBrut.objects.get(identifiant_source="001-9").contenu["colonnes"]["violation"] == "6;6-1"
    )


def test_nuit_suivante_reprend_sans_relire():
    source = Source_(
        annees={2026: _rss(_item("001-1", "AFFAIRE A c. FRANCE", "2026-03-01", requete="1/20"))},
        fiches={"001-1": _fiche("001-1", violation="", appno="1/20")},
    )
    _collecter(source, budget=3)  # flux, liste 2026, fiche
    source.urls.clear()
    _collecter(source, budget=3)  # flux, liste 2025, liste 2024
    assert not any("001-1" in u for u in source.urls)
    assert "2025-01-01T00" in source.urls[1] and "2024-01-01T00" in source.urls[2]


def test_fiche_introuvable_gardee_sans_etre_redemandee():
    source = Source_(flux=_rss(_item("001-7", "AFFAIRE Z c. FRANCE", "2026-12-01")))
    (arrets,), _ = _collecter(source, budget=2)
    assert "fiches introuvables : 001-7" in arrets.message
    assert EnregistrementBrut.objects.get(identifiant_source="001-7").contenu["absente"] is True


def test_execution_des_seuls_arrets_de_violation():
    source = Source_(
        annees={
            2026: _rss(
                _item("001-1", "AFFAIRE V c. FRANCE", "2026-03-01", requete="1/20"),
                _item("001-2", "AFFAIRE N c. FRANCE", "2026-02-01", requete="2/20"),
            )
        },
        fiches={"001-1": _fiche("001-1", appno="1/20"), "001-2": _fiche("001-2", violation="", appno="2/20")},
        execs={
            "1/20": json.dumps(
                {
                    "results": [
                        {"columns": {"execidentifier": "004-1", "execappno": "1/20", "execgroup": "MS"}},
                        {"columns": {"execidentifier": "004-9", "execappno": "1/20", "execgroup": "NG"}},
                    ]
                }
            )
        },
    )
    resultats, lecteur = _collecter(source, budget=200)
    execution = resultats[-1]
    assert execution.source == Source.CEDH_EXECUTION and execution.statut == Collecte.Statut.OK
    assert [u for u in source.urls if "execappno" in u] == [hudoc.adresse_exec("1/20")]
    brut = EnregistrementBrut.objects.get(source=Source.CEDH_EXECUTION)
    assert brut.identifiant_source == "requete:1/20" and brut.contenu["trouves"] == 2
    assert [r["execidentifier"] for r in brut.contenu["resultats"]] == ["004-1"]  # document du Comité écarté
    assert lecteur.requetes <= 200


def test_refus_de_la_source_arrete_la_nuit_en_echec():
    reponse = requests.Response()
    reponse.status_code = 429
    source = Source_(
        flux=_rss(_item("001-9", "AFFAIRE R c. FRANCE", "2026-12-03")),
        erreur=("001-9", requests.HTTPError("429", response=reponse)),
    )
    (arrets,), lecteur = _collecter(source)
    assert lecteur.requetes == 2  # pas de nouvelle tentative, ni de requête suivante
    assert arrets.statut == Collecte.Statut.ECHEC and "429" in arrets.message
    assert EnregistrementBrut.objects.filter(identifiant_source="flux").exists()  # ce qui a été lu est gardé


def test_coupure_reseau_apres_lectures_notee_sans_echec():
    source = Source_(
        flux=_rss(_item("001-9", "AFFAIRE R c. FRANCE", "2026-12-03")),
        erreur=("001-9", requests.ConnectionError("coupure")),
    )
    (arrets,), _ = _collecter(source)
    assert arrets.statut == Collecte.Statut.OK and "interrompu" in arrets.message


def test_format_modifie_en_echec():
    (arrets,), _ = _collecter(Source_(flux="<html>maintenance</html>"))
    assert arrets.statut == Collecte.Statut.ECHEC


def test_budget_par_defaut():
    assert hudoc.DOCUMENTS_NUIT == 50 and site_cc.INTERVALLE >= 2.0


def test_en_tete_generique_sans_imiter_un_navigateur():
    """HUDOC refuse l'en-tête de notre collecte (403, 17/12/2026) : en-tête d'outil générique."""
    assert hudoc.ENTETES["User-Agent"].startswith("python-requests/")
    assert "Mozilla" not in hudoc.ENTETES["User-Agent"]
    assert site_cc.Lecteur(entetes=hudoc.ENTETES).entetes is hudoc.ENTETES
    assert "veille-democratique" in site_cc.Lecteur().entetes["User-Agent"]  # les autres sites : inchangé
