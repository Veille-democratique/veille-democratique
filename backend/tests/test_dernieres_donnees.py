"""Encadré « Dernières données » de l'accueil (porteur, 15/12/2026) : /api/dernieres-donnees."""

import datetime as dt
import json

from api.cache_reponses import CACHE
from tests.test_api import faits  # noqa: F401  (fixture)
from tests.test_listes import _importer, fichiers  # noqa: F401  (fixture)


def test_series_vides_omises(client, db):
    assert client.get("/api/dernieres-donnees").json() == []


def test_49_3_motion_et_decision(client, faits):  # noqa: F811
    r = {x["serie"]: x for x in client.get("/api/dernieres-donnees").json()}
    assert set(r) == {"49-3", "motion", "decision"}  # séries encore vides omises
    assert r["49-3"]["date"] == "2024-12-02" and r["49-3"]["lien"] == "/indicateurs/49-3/17/2024-2025"
    assert r["49-3"]["tableau"] == "/indicateurs/49-3/17/2024-2025#detail"  # pas de sortie du site
    assert r["motion"]["texte"] == "Motion après un 49.3 : adoptée, 331 voix pour, 288 requises"
    assert r["motion"]["source"] is None  # adresses vides dans le jeu d'essai : pas de lien vide
    assert r["decision"]["texte"].startswith("Décision n° 2024-1 DC (non-conformité partielle)")
    assert r["decision"]["lien"] == "/indicateurs/conseil-constitutionnel/17/2024-2025"


def test_mot_sans_orateur_ni_groupe(client, fichiers):  # noqa: F811
    _importer(fichiers)
    r = {x["serie"]: x for x in client.get("/api/dernieres-donnees").json()}
    liste, famille = r["mot-liste"], r["mot-famille"]
    # dernier emploi (même jour : uid le plus grand) d'une expression active des trois listes
    attendu = "« gouvernement des juges » (liste « disqualifier les arbitres »), Assemblée nationale"
    assert liste["texte"] == attendu
    assert liste["date"] == "2025-03-31"
    assert liste["lien"] == "/indicateurs/listes-de-mots/expressions/gouvernement-des-juges"
    assert liste["tableau"] == (
        "/indicateurs/listes-de-mots/expressions/gouvernement-des-juges?classe=emploi&annee=2025#extraits"
    )
    assert liste["source"].endswith("/dyn/17/comptes-rendus/seance/CRSANR5L17S2025O1N2")
    # familles de termes : ligne à part
    assert famille["texte"] == "« khmers verts » (famille « militants écologistes »), Assemblée nationale"
    # neutralité : ni orateur, ni groupe, ni citation
    texte = json.dumps([liste, famille], ensure_ascii=False)
    assert "Untel" not in texte and "Invitée" not in texte and "RN" not in texte and "…" not in texte


def test_nom_affiche_sans_domaine():
    from api.routes.accueil import _nom_affiche

    assert _nom_affiche("réarmement + domaine") == "réarmement"
    assert _nom_affiche("état d'urgence + domaine") == "état d'urgence"
    assert _nom_affiche("gouvernement des juges") == "gouvernement des juges"


def test_dernier_arret_cedh(client, db):
    from donnees.transformation import Transformation
    from tests.test_cedh_transformation import KAUFMAN, REGARDS, _brut

    _brut("CEDH_ARRETS", "001-253823", {"colonnes": KAUFMAN})
    _brut("CEDH_ARRETS", "001-254048", {"colonnes": REGARDS})
    Transformation().arrets_cedh(aujourdhui=dt.date(2026, 12, 18))
    r = {x["serie"]: x for x in client.get("/api/dernieres-donnees").json()}["cedh"]
    assert r["date"] == "2026-12-17" and r["lien"] == "/indicateurs/cedh"
    assert r["texte"] == "AFFAIRE REGARDS CITOYENS c. FRANCE (aucune violation, non définitif)"
    assert r["tableau"] == "/indicateurs/cedh?annee=2026#arrets"
    assert r["source"] == "https://hudoc.echr.coe.int/fre?i=001-254048"


def test_evenements(client, faits):  # noqa: F811
    """Fil Atom (porteur, 01/01/2027) : toutes les séries, du plus récent au plus ancien, identifiants uniques
    et stables ; le dernier de chaque série est celui de l'encadré."""
    r = client.get("/api/evenements").json()["evenements"]
    assert {e["serie"] for e in r} == {"49-3", "motion", "decision"}
    dates = [e["date"] for e in r]
    assert dates == sorted(dates, reverse=True)
    assert len({e["id"] for e in r}) == len(r) and all(e["id"].startswith(e["serie"] + ":") for e in r)
    assert not any(e["libelle"].startswith("Derni") for e in r)
    encadre = {x["serie"]: x for x in client.get("/api/dernieres-donnees").json()}
    for serie, x in encadre.items():
        premier = next(e for e in r if e["serie"] == serie)
        assert (premier["texte"], premier["date"], premier["lien"]) == (x["texte"], x["date"], x["lien"])


def test_evenements_vides(client, db):
    assert client.get("/api/evenements").json() == {"mise_a_jour": None, "evenements": []}


def test_evenements_bornes(client, faits, monkeypatch):  # noqa: F811
    from api.routes import accueil

    monkeypatch.setattr(accueil, "MAX_EVENEMENTS", 2)
    assert len(client.get("/api/evenements").json()["evenements"]) == 2


def test_evenements_sans_mots_des_debats(client, fichiers):  # noqa: F811
    _importer(fichiers)
    assert client.get("/api/evenements").json()["evenements"] == []


def test_motion_sans_vote_absente_du_fil(client, faits):  # noqa: F811
    """Revue du 02/01/2027 : un lecteur de flux garde souvent la première version d'une entrée ; une motion
    n'entre dans le fil qu'une fois son issue connue. L'encadré la montre, sans préjuger du vote."""
    from donnees.models import MotionCensure

    m = MotionCensure.objects.get()
    m.pk, m.identifiant, m.identifiant_source = None, "MIONANR5L17B0999", "m2"
    m.scrutin, m.statut, m.date_depot = None, "non_votee", dt.date(2024, 12, 10)
    m.save()

    def fil():
        r = client.get("/api/evenements").json()["evenements"]
        return {e["id"]: e["texte"] for e in r if e["serie"] == "motion"}

    def encadre():
        r = client.get("/api/dernieres-donnees").json()
        return next(x["texte"] for x in r if x["serie"] == "motion")

    assert set(fil()) == {"motion:m"}
    assert encadre() == "Motion après un 49.3 : aucun vote enregistré"
    MotionCensure.objects.filter(pk=m.pk).update(statut="retiree")
    CACHE.vider()
    assert fil()["motion:m2"] == "Motion après un 49.3 : retirée" == encadre()
