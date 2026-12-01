# ruff: noqa: E501
"""Historique du 49.3 et des motions de censure depuis 1958 (phase E, fiche 5 de docs/synthese/sources.md) :
lecture des pages de l'Assemblée, règles de donnees/historique49.py, correction datée, transformation et garde
de la collecte. Lignes recopiées des pages du 30/11/2026."""

import datetime as dt

import pytest

from collecte.extraction import lignes_historique_49
from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import historique49 as h

PAGE_49_3 = """<div class="richtext"><p>Mise &agrave; jour : 09/09/2025</p>
<p><strong>XVII&egrave;me l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td rowspan="2"><strong>Gouvernement</strong></td><td>Projet de loi</td><td>Date</td><td>D</td><td>V</td><td colspan="2">Suffrages</td></tr>
<tr><td><strong>Requis</strong></td><td><strong>Obtenus</strong></td></tr>
<tr><td>Bayrou</td><td>Projet de loi de finances pour 2025 - CMP</td><td>03.02.2025</td><td>03.02.2025</td><td>5.02.2025</td><td>288</td><td>128</td></tr>
</tbody></table>
<p><strong>XII&egrave;me l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td><strong>Gouvernement</strong></td><td>Projet de loi</td><td>Date</td><td>D</td><td>V</td><td>R</td><td>O</td></tr>
<tr><td>Raffarin</td><td>Libertés et responsabilités locales 2ème lecture</td><td>23.07.2004</td><td>23.07.2004</td><td>27.07.2004</td><td>289</td><td>175</td></tr>
<tr><td>Villepin</td><td>Égalité des chances</td><td>10.02.2005(séance du 9)</td><td></td><td></td><td></td><td></td></tr>
</tbody></table>
<p><strong>XI&egrave;me l&eacute;gislature</strong></p><table class="table"><tbody><tr><td>Néant</td></tr></tbody></table>
<p><strong>VII&egrave;me l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td>Mauroy</td><td>Loi de finances rectificative pour 1982</td><td>13.07.1982</td><td>13.07.1982<br>13.07.1982</td><td><p>20.07.1982</p><p>Pas de vote</p></td><td>245<br>-</td><td>155<br>-</td></tr>
</tbody></table>
<p><strong>I&egrave;re l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td>Debré</td><td>Loi de finances pour 1960</td><td>25.11.1959(séance du 24)</td><td>25.11.1959</td><td>27.11.1959</td><td>277</td><td>109</td></tr>
</tbody></table><p>Bilan par Premier ministre</p><table><tr><td>Michel Debré</td><td>4</td><td>2</td><td>4</td><td>x</td></tr></table></div>"""

PAGE_49_2 = """<div class="richtext"><p>Mise &agrave; jour : 15/01/2026</p>
<p><strong>XIV&egrave;me l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td>Dépôt</td><td>Auteurs</td><td>Interpellations</td><td>Objet</td><td>Date du vote</td><td>Majorité requise</td><td>Pour</td></tr>
<tr><td>15.03.2013</td><td>Jacob Christian (UMP)et 144 membres</td><td></td><td>Politique économique du Gouvernement<br>(Jean-Marc Ayrault)</td><td>20.03.2013</td><td>287</td><td>228</td></tr>
</tbody></table>
<p><strong>I&egrave;re l&eacute;gislature</strong></p><table class="table"><tbody>
<tr><td>02.10.1962</td><td>Reynaud Paul (IPAS)<br>et 52 membres</td><td></td><td>Élection du Président de la République<br>(Georges Pompidou)</td><td>04.10.1962</td><td>241</td><td>280<br>adoptée</td></tr>
</tbody></table></div>"""


def test_lignes_des_pages():
    p = lignes_historique_49(PAGE_49_3)
    assert p["mise_a_jour"] == "09/09/2025"
    # en-têtes, « Néant » et bilan par Premier ministre écartés ; législatures lues en chiffres romains
    assert [x["legislature"] for x in p["lignes"]] == [17, 12, 12, 7, 1]
    assert p["lignes"][3]["cellules"][3] == ["13.07.1982", "13.07.1982"]
    assert [x["legislature"] for x in lignes_historique_49(PAGE_49_2)["lignes"]] == [14, 1]


def test_engagements_regles():
    e = h.engagements(lignes_historique_49(PAGE_49_3)["lignes"])
    # 17e écartée (données ouvertes) ; date de la séance ignorée
    assert [x["date"] for x in e] == [
        dt.date(2004, 7, 23), dt.date(2005, 2, 10), dt.date(1982, 7, 13), dt.date(1959, 11, 25),
    ]  # fmt: skip
    assert [x["budgetaire"] for x in e] == [False, False, True, True]
    assert e[0]["cle"] == "49-3/L12/2004-07-23/1"
    assert e[1]["motions"] == []
    # deux motions sur le même engagement, la seconde sans vote
    assert e[2]["motions"] == [
        {
            "date_depot": dt.date(1982, 7, 13),
            "date_vote": dt.date(1982, 7, 20),
            "majorite_requise": 245,
            "voix_pour": 155,
            "adoptee": False,
        },
        {
            "date_depot": dt.date(1982, 7, 13),
            "date_vote": None,
            "majorite_requise": None,
            "voix_pour": None,
            "adoptee": False,
        },
    ]


def test_motions_spontanees_et_adoption():
    m = h.motions_spontanees(lignes_historique_49(PAGE_49_2)["lignes"])
    assert (
        m[0]["premier_ministre"] == "Jean-Marc Ayrault"
        and m[0]["objet"] == "Politique économique du Gouvernement"
    )
    assert not m[0]["adoptee"]
    assert m[1]["adoptee"] and m[1]["voix_pour"] == 280 and m[1]["date_vote"] == dt.date(1962, 10, 4)


@pytest.mark.parametrize(
    ("titre", "budget"),
    [
        ("Loi de finances rectificative pour 1962 (Pierrelatte) 1ère lecture", True),
        ("Projet de loi de financement de la sécurité sociale pour 1997", True),
        ("Projet de loi de financement rectificative de la sécurité sociale pour 2023", True),
        ("Projet de loi de programmation des finances publiques pour les années 2023 à 2027", False),
        ("Système universel de retraite 1ère lecture", False),
    ],
)
def test_textes_budgetaires(titre, budget):
    assert bool(h.BUDGETAIRE.search(titre)) is budget


def _bruts():
    c = Collecte.objects.create(source=Source.AN_HISTORIQUE_49, url="https://x", nom_fichier="x", statut="ok")
    for cle, page in (("49-3", PAGE_49_3), ("49-2", PAGE_49_2)):
        EnregistrementBrut.objects.create(
            source=Source.AN_HISTORIQUE_49, identifiant_source=cle, empreinte=cle.ljust(64, "0"),
            contenu=lignes_historique_49(page) | {"url": f"https://www.assemblee-nationale.fr/{cle}"},
            premiere_collecte=c, derniere_collecte=c,
        )  # fmt: skip


@pytest.mark.django_db
def test_transformation_et_correction():
    from donnees.models import Correction, EngagementHistorique, MotionHistorique
    from donnees.transformation import Transformation

    _bruts()
    t = Transformation()
    t.historique_49()
    assert EngagementHistorique.objects.count() == 4
    # date corrigée (Villepin n'était pas Premier ministre en février 2005), correction publiée
    villepin = EngagementHistorique.objects.get(identifiant_source="49-3/L12/2005-02-10/1")
    assert villepin.date == dt.date(2006, 2, 10)
    c = Correction.objects.get(entite="EngagementHistorique")
    assert (c.valeur_source, c.valeur_retenue) == ("2005-02-10", "2006-02-10")
    assert MotionHistorique.objects.filter(alinea=3).count() == 4
    assert MotionHistorique.objects.filter(alinea=2, adoptee=True).get().date_depot == dt.date(1962, 10, 2)
    assert villepin.url_source == "https://www.assemblee-nationale.fr/49-3"
    assert not t.rapport.alertes


@pytest.mark.django_db
def test_correction_sans_objet_signalee():
    from donnees.transformation import Transformation

    _bruts()
    b = EnregistrementBrut.objects.get(identifiant_source="49-3")
    b.contenu["lignes"] = [x for x in b.contenu["lignes"] if x["cellules"][0] != ["Villepin"]]
    b.save()
    t = Transformation()
    t.historique_49()
    assert any("correction(s) sans objet" in a for a in t.rapport.alertes)


@pytest.mark.django_db
def test_collecte_page_illisible_en_echec(tmp_path, monkeypatch):
    from collecte import service

    chemin = tmp_path / "page.html"
    chemin.write_text("<html>page refaite</html>", encoding="utf-8")

    def telecharger(source, url):
        return Collecte.objects.create(
            source=source, url=url, nom_fichier=url[-20:], statut="ok", md5_calcule="x"
        ), chemin

    monkeypatch.setattr(service, "telecharger", telecharger)
    for c in service.collecter_historique_49():
        c.refresh_from_db()
        assert c.statut == Collecte.Statut.ECHEC and "format modifié" in c.message


def test_indicateur_hi_periodes_et_ventilations():
    from indicateurs import historique49 as ind

    engagements = [
        {"date": dt.date(1988, 12, 1), "legislature": 9, "budgetaire": True},
        {"date": dt.date(1989, 9, 30), "legislature": 9, "budgetaire": False},
        {"date": dt.date(2024, 12, 2), "legislature": 17, "budgetaire": True},
    ]
    motions = [
        {"date": dt.date(1962, 10, 2), "legislature": 1, "alinea": 2, "adoptee": True},
        {"date": dt.date(1988, 12, 1), "legislature": 9, "alinea": 3, "adoptee": False},
    ]
    r = ind.resultats(engagements, motions, dt.date(2026, 11, 30))
    v = {(x["periode_type"], x["periode"], x["ventilation"]): x for x in r}
    # année parlementaire d'octobre à septembre : décembre 1988 et septembre 1989 dans 1988-1989
    assert v[("annee_parlementaire", "1988-1989", "engagements")]["numerateur"] == 2
    assert v[("annee_parlementaire", "1988-1989", "engagements_budgetaires")]["numerateur"] == 1
    assert v[("annee_parlementaire", "1988-1989", "motions_alinea_3")]["numerateur"] == 1
    assert v[("legislature", "1", "motions_adoptees")]["numerateur"] == 1
    assert v[("legislature", "1", "engagements")]["numerateur"] == 0
    # législature et année en cours incomplètes
    assert v[("legislature", "17", "engagements")]["incomplet"]
    assert not v[("legislature", "9", "engagements")]["incomplet"]
    assert not v[("annee_parlementaire", "2024-2025", "engagements")]["incomplet"]


@pytest.mark.django_db
def test_hi_ne_double_pas_les_legislatures_ouvertes():
    """Une ligne de la page de l'Assemblée en 15e législature ou après n'est jamais comptée : ces
    législatures viennent des données ouvertes."""
    from donnees.models import EngagementHistorique
    from donnees.transformation import Transformation
    from indicateurs import historique49 as ind

    _bruts()
    Transformation().historique_49()
    b = EngagementHistorique.objects.first()
    EngagementHistorique.objects.create(
        legislature=15, gouvernement="X", texte="X", date=dt.date(2020, 2, 29), budgetaire=False,
        identifiant_source="x", enregistrement_brut=b.enregistrement_brut, date_verification=b.date_verification,
    )  # fmt: skip
    engagements, _ = ind.charger()
    assert len(engagements) == 4


@pytest.mark.django_db
def test_api_historique(client):
    from donnees.transformation import Transformation

    _bruts()
    Transformation().historique_49()
    # du plus récent au plus ancien, motions spontanées comprises
    assert [x["date"] for x in client.get("/api/historique-49").json()][:2] == ["2013-03-15", "2006-02-10"]
    d = client.get("/api/historique-49?alinea=3").json()
    assert [x["date"] for x in d][:2] == ["2006-02-10", "2004-07-23"]
    assert d[0]["corrige"] and not d[1]["corrige"]
    assert client.get("/api/historique-49?alinea=2").json()[-1]["motions"][0]["adoptee"]
    assert len(client.get("/api/historique-49?legislature=7").json()) == 1
    assert len(client.get("/api/historique-49?annee=1959-1960").json()) == 1
    assert "1962-10-02" in client.get("/api/export/historique-49.csv").content.decode("utf-8")
