# ruff: noqa: E501, F811  (jeux de données sur une ligne ; fixture importée de test_listes)
"""API du jalon 3 (listes de mots) : règles publiées des indicateurs L1, L4, L6, L7 et L8 a
(docs/jalon3/jalon3-definitions.md, §§ 7 bis et 11)."""

import datetime as dt
import json
from pathlib import Path

import pytest
from django.utils import timezone

from donnees.models import GroupePolitique, Legislature
from listes import calculs
from listes.importation import ErreurImport, importer
from listes.models import Seance
from tests.test_listes import _cl, _importer, _occ, fichiers  # noqa: F401  (fixture)


def _groupe(uid, sigle, debut, fin=None, leg=17):
    brut = GroupePolitique.objects.first().enregistrement_brut
    return GroupePolitique.objects.create(
        uid=uid, libelle=sigle, libelle_abrege=sigle, legislature_id=leg, date_debut=debut, date_fin=fin,
        identifiant_source=uid, enregistrement_brut=brut, date_verification=timezone.now(),
    )  # fmt: skip


def _ajouter(d, occs, classe="emploi"):
    """Ajoute des occurrences (et leur classement) aux fichiers du jeu d'essai."""
    with open(d / "occurrences.jsonl", "a") as f:
        f.write("".join(json.dumps(o) + "\n" for o in occs))
    with open(d / "classement-v7.jsonl", "a") as f:
        f.write("".join(json.dumps(_cl(o["id"], classe)) + "\n" for o in occs))


def test_resume_sans_liste_ecartee(fichiers, client):
    _importer(fichiers)
    r = client.get("/api/listes/resume").json()
    assert r["consignes"] == "v7"
    listes = {x["liste"]: x for x in r["listes"]}
    assert "I8b régimes autoritaires" not in listes
    # l'occurrence d'I7 corrigée en « emploi » et celle d'un autre orateur
    assert listes["I7 disqualifier les arbitres"]["emploi"] == 2
    assert listes["famille militants écologistes"]["code"] == "L6"


def test_l7_extraits_et_correction(fichiers, client):
    _importer(fichiers)
    r = client.get("/api/listes/disqualifier-les-arbitres").json()
    assert [x["legislature"] for x in r["par_legislature"]] == [17]
    assert "occurrences" not in r  # extraits sur leur page (audit des pages Débats, 27/11/2026)
    r = client.get("/api/listes/extraits?liste=disqualifier-les-arbitres").json()
    assert r["liste"]["code"] == "L7" and r["total"] == len(r["occurrences"]) == sum(r["comptes"].values())
    corrige = next(o for o in r["occurrences"] if o["corrige"])
    assert corrige["classe"] == "emploi" and corrige["motif_correction"] == "danger à éviter"
    autre = next(o for o in r["occurrences"] if o["categorie"] == "autre")
    assert autre["orateur"] == "" and autre["groupe"] == ""
    # chaque extrait porte ses expressions (filtre des extraits par expression)
    assert all(o["expressions"] for o in r["occurrences"])
    # filtres : classe, expression ; listes et valeurs inconnues refusées
    e = r["occurrences"][0]["expressions"][0]
    f = client.get(f"/api/listes/extraits?liste=disqualifier-les-arbitres&expr={e}&classe=emploi").json()
    assert f["total"] >= 1 and all(
        e in o["expressions"] and o["classe"] == "emploi" for o in f["occurrences"]
    )
    # expression en toutes lettres (outil MCP extraits, audit du 14/12/2026, S2) : même résultat que l'adresse
    assert any(" " in x["expression"] for x in f["expressions"])
    for x in f["expressions"]:
        par_adresse = client.get(
            "/api/listes/extraits", {"liste": "disqualifier-les-arbitres", "expr": x["slug"]}
        )
        en_lettres = client.get(
            "/api/listes/extraits", {"liste": "disqualifier-les-arbitres", "expr": x["expression"].upper()}
        )
        assert en_lettres.status_code == 200 and en_lettres.json()["total"] == par_adresse.json()["total"]
    for q in (
        "liste=x",
        "liste=disqualifier-les-arbitres&expr=x",
        "liste=disqualifier-les-arbitres&classe=x",
        "liste=disqualifier-les-arbitres&chambre=x",
    ):
        assert client.get(f"/api/listes/extraits?{q}").status_code == 404


def test_premier_emploi_avant_2011_sans_date(fichiers, client):
    # Corpus depuis le 01/01/2010 (06/12/2026) : séance de la 13e législature lue dans les pages HTML de l'Assemblée
    Legislature.objects.create(numero=13, date_debut=dt.date(2007, 6, 20), date_fin=dt.date(2012, 6, 19))
    url = "https://www.assemblee-nationale.fr/13/cri/2009-2010/20100120.asp"
    o = _occ(
        "CRI13-2009-2010-20100120-ANCR201000000027-00163-10",
        ["I7 disqualifier les arbitres"],
        ["gouvernement des juges"],
        jour="2010-02-03",
    )
    o.update(legislature="13", seance="CRI13-2009-2010-20100120", url=f"{url}#ANCR201000000027-00163")
    _ajouter(fichiers, [o])
    _importer(fichiers)
    e = client.get("/api/listes/expressions/gouvernement-des-juges").json()
    assert e["premier_emploi"] == {"date_donnee": False}  # « dès le début du corpus »
    assert e["premier_emploi_gouvernement"] is None
    assert e["par_annee"] is None  # L7 : par législature seulement
    assert Seance.objects.get(uid="CRI13-2009-2010-20100120").url_compte_rendu == url


def test_suite_des_groupes_renommes(fichiers):
    rn = GroupePolitique.objects.get(uid="PO1")
    ad = _groupe("PO2", "AD", dt.date(2024, 7, 18), dt.date(2024, 9, 11))
    udr = _groupe("PO3", "UDR", dt.date(2024, 9, 12), dt.date(2025, 9, 4))
    uddplr = _groupe("PO4", "UDDPLR", dt.date(2025, 9, 5))
    eloigne = _groupe("PO5", "X", dt.date(2024, 9, 20))  # ne suit aucun groupe
    Legislature.objects.create(numero=18, date_debut=dt.date(2025, 9, 5))
    autre_leg = _groupe("PO6", "Y", dt.date(2024, 9, 12), leg=18)  # lendemain de AD, autre législature
    r = calculs.racines_groupes()
    assert r[uddplr.pk] == r[udr.pk] == ad.pk
    assert r[eloigne.pk] == eloigne.pk and r[rn.pk] == rn.pk and r[autre_leg.pk] == autre_leg.pk


def test_l4_annuel_compte_une_fois_un_groupe_renomme(fichiers, client):
    _groupe("PO3", "UDR", dt.date(2024, 9, 12), dt.date(2025, 3, 15))
    _groupe("PO4", "UDDPLR", dt.date(2025, 3, 16))
    liste = ["I8a hors de la communauté politique"]
    _ajouter(fichiers, [
        _occ("CRSANR5L17S2025O1N3-1-10", liste, ["khmers verts"], groupe="UDR", jour="2025-03-10"),
        _occ("CRSANR5L17S2025O1N4-1-10", liste, ["khmers verts"], groupe="UDDPLR", jour="2025-03-20"),
    ])  # fmt: skip
    _importer(fichiers)
    r = client.get("/api/listes/hors-de-la-communaute-politique").json()
    # graphique commun des listes (21/11/2026) : comptes par année et législature, orateurs compris
    assert sum(x["emploi"] for x in r["par_annee_orateurs"]) == r["emploi"]
    assert all(sum(x["orateurs"].values()) == x["emploi"] for x in r["par_annee_orateurs"])
    (an,) = r["par_annee"]
    # RN (occurrence du jeu d'essai) + UDR/UDDPLR comptés une fois
    assert (an["annee"], an["legislature"], an["emploi"], an["groupes"]) == (2025, 17, 3, 2)
    assert an["emplois_par_million"] == 3000.0


def test_familles_seuils(fichiers, client):
    _importer(fichiers)
    (f,) = client.get("/api/listes/familles").json()["familles"]
    assert f["famille"] == "militants écologistes"
    (t,) = f["termes"]
    # 1 emploi : sous les seuils, nombre sans part
    assert t["par_annee"] == [{"annee": 2025, "emploi": 1, "par_million": 1000.0, "part": None}]
    # emplois pour un million de mots de l'année (toutes législatures), sans seuil (relecture du 20/11/2026)
    assert f["par_annee"] == [{"annee": 2025, "emploi": 1, "mots": 1000, "par_million": 1000.0}]


def test_expression_et_extraits_pagines(fichiers, client):
    _importer(fichiers)
    e = client.get("/api/listes/expressions/khmers-verts").json()
    assert {x["code"] for x in e["listes"]} == {"L8 a", "L6"}
    # motif de recherche (fiche du registre) et ancre de la famille sur la page L6 (revue UX du 19/11/2026)
    assert all(x["motif"] for x in e["listes"])
    assert {x["adresse"] for x in e["listes"]} & {"hors-de-la-communaute-politique"} and any(
        x["adresse"].startswith("familles/") for x in e["listes"]
    )
    assert e["emploi"] == 1  # une seule occurrence, même si l'expression est dans deux listes
    p = client.get("/api/listes/expressions/khmers-verts/occurrences?classe=emploi").json()
    assert p["total"] == 1 and p["occurrences"][0]["groupe"] == "RN"
    assert client.get("/api/listes/expressions/khmers-verts/occurrences?classe=x").status_code == 404
    assert client.get("/api/listes/expressions/nazi").status_code == 404  # liste écartée
    assert client.get("/api/listes/expressions/inconnue").status_code == 404
    # filtres de la page (relecture du 20/11/2026) : législature, orateur, comptes par classe des autres filtres
    p = client.get("/api/listes/expressions/khmers-verts/occurrences?leg=17").json()
    assert p["total"] == 1 and p["comptes"]["emploi"] == 1
    assert client.get("/api/listes/expressions/khmers-verts/occurrences?leg=16").json()["total"] == 0
    p = client.get("/api/listes/expressions/khmers-verts/occurrences?orateur=gouvernement").json()
    assert p["total"] == 0 and sum(p["comptes"].values()) == 0
    assert client.get("/api/listes/expressions/khmers-verts/occurrences?orateur=x").status_code == 404
    # segment cliqué du graphique par année (relecture du 21/11/2026) : année et catégorie exclusive d'orateur
    base = "/api/listes/expressions/khmers-verts/occurrences"
    jour = str(client.get(base).json()["occurrences"][0]["jour"])
    annee = int(jour[:4])
    assert client.get(f"{base}?leg=17&annee={annee}&categorie=deputes").json()["total"] == 1
    assert client.get(f"{base}?annee={annee - 1}").json()["total"] == 0
    assert client.get(f"{base}?categorie=gouvernement").json()["total"] == 0
    assert client.get(f"{base}?categorie=x").status_code == 404
    # terme de L6 : comptes par année et législature (décision du 20/11/2026)
    (an,) = e["par_annee"]
    assert (an["annee"], an["legislature"], an["emploi"]) == (2025, 17, 1)
    assert sum(an["orateurs"].values()) == an["emploi"]
    # emplois par orateur : catégories exclusives dont la somme fait le total
    for leg in e["par_legislature"]:
        assert sum(leg["orateurs"].values()) == leg["emploi"]


def test_page_bornee(fichiers, client):
    """Revue de nuit n° 22 (F1) : un numéro de page démesuré répondait 500 (OFFSET hors bornes) ; hors de
    1..10 000, réponse 422. F2 : « compte » ne renvoie que le total."""
    _importer(fichiers)
    for base in (
        "/api/listes/extraits?liste=disqualifier-les-arbitres&page=",
        "/api/listes/expressions/khmers-verts/occurrences?page=",
    ):
        for page in (0, 10_001, 999999999999999999):
            assert client.get(f"{base}{page}").status_code == 422
        r = client.get(f"{base}10000")
        assert r.status_code == 200 and r.json()["occurrences"] == []
    r = client.get("/api/listes/extraits?liste=disqualifier-les-arbitres&compte=true").json()
    assert list(r) == ["total"] and r["total"] > 0


def test_annee_bornee(fichiers, client):
    """Revue de nuit n° 55 (F2) : une année hors de 1..9999 répondait 500 ; réponse 422. Une année sans
    extrait reste une demande valide."""
    _importer(fichiers)
    for base in (
        "/api/listes/extraits?liste=disqualifier-les-arbitres&annee=",
        "/api/listes/expressions/khmers-verts/occurrences?annee=",
    ):
        for annee in (-1, 0, 10_000, 602827151):
            assert client.get(f"{base}{annee}").status_code == 422
        for annee in (1, 9999):
            r = client.get(f"{base}{annee}")
            assert r.status_code == 200 and r.json()["total"] == 0


def test_registre_et_consignes(fichiers, client, monkeypatch, tmp_path):
    from listes import api

    _importer(fichiers)
    registre = {
        "titre": "t",
        "regles": [],
        "ouverture": None,
        **json.loads((fichiers / "registre.json").read_text()),
    }
    (tmp_path / "registre.json").write_text(json.dumps(registre))
    (tmp_path / "consignes-classement-v7.txt").write_text("Consignes")
    monkeypatch.setattr(api, "DOSSIER", tmp_path)
    r = client.get("/api/listes/registre").json()
    fiches = {x["expression"]: x for x in r["fiches"]}
    assert fiches["nazi"]["slug"] is None and fiches["nazi"]["statut"] == "retiree"
    assert fiches["gouvernement des juges"]["emplois"] == 2
    assert client.get("/api/listes/consignes").json()["texte"] == "Consignes"
    # historique : inscriptions et retraits lus dans les fiches, du plus récent au plus ancien
    h = r["historique"]
    assert [e["date"] for e in h] == sorted((e["date"] for e in h), reverse=True)
    assert any(e["type"] == "retrait" and "nazi" in e["expressions"] for e in h)
    f = client.get("/api/listes/registre/fichier")
    assert f["Content-Disposition"].startswith("attachment") and json.loads(f.content)["fiches"]


def test_registre_publie_a_jour_de_son_historique():
    """Tout changement du registre publié a une entrée datée dans son historique (épreuve D1, 21/11/2026) :
    sinon, ajouter une entrée dont l'empreinte est celle qu'affiche l'échec."""
    from listes.calculs import empreinte_registre, historique_registre

    chemin = Path(__file__).resolve().parents[2] / "docs/jalon3/registre.json"
    r = json.loads(chemin.read_text(encoding="utf-8"))
    assert r["historique"][-1]["empreinte"] == empreinte_registre(r)
    assert all(e["date"] <= dt.date.today().isoformat() for e in historique_registre(r))


def test_sans_import_404(db, client):
    assert client.get("/api/listes/resume").status_code == 404


def test_production_sources_et_volumes(fichiers, client):
    """Page « Comment ces chiffres sont produits » (demande du porteur du 20/11/2026)."""
    source = {
        "source": "Comptes rendus des débats",
        "legislature": 17,
        "fichier": "syseron.xml.zip",
        "url": "https://data.assemblee-nationale.fr/static/openData/repository/17/vp/syceronbrut/syseron.xml.zip",
        "last_modified": "2026-11-19T03:05:41+00:00",
        "md5_publie": "a" * 32,
        "md5_calcule": "a" * 32,
    }
    (fichiers / "sources.json").write_text(json.dumps([source]), encoding="utf-8")
    importer(
        fichiers / "occurrences.jsonl",
        fichiers / "classement-v7.jsonl",
        fichiers / "mots.json",
        fichiers / "registre.json",
        fichiers / "corrections.csv",
        "v7",
        sources=fichiers / "sources.json",
    )
    r = client.get("/api/listes/production").json()
    assert r["sources"][0]["md5_calcule"] == "a" * 32
    assert {f["nom"] for f in r["fichiers"]} >= {"occurrences.jsonl", "sources.json"}
    v = r["volumes"]
    assert v["occurrences"] == 3 and v["seances"] == 2 and sum(v["classes"].values()) == 3


def test_import_sources_invalides(fichiers):
    (fichiers / "sources.json").write_text(json.dumps([{"source": "x"}]), encoding="utf-8")
    with pytest.raises(ErreurImport):
        importer(
            fichiers / "occurrences.jsonl",
            fichiers / "classement-v7.jsonl",
            fichiers / "mots.json",
            fichiers / "registre.json",
            fichiers / "corrections.csv",
            "v7",
            sources=fichiers / "sources.json",
        )


def test_import_sans_sources(fichiers, client):
    _importer(fichiers)
    assert client.get("/api/listes/production").json()["sources"] == []


def test_cle_fr_ordre_alphabetique_francais():
    """Familles dans l'ordre alphabétique français sur toutes les pages (relecture du registre, 21/11/2026)."""
    from listes.calculs import cle_fr

    familles = ["famille renvoi", "famille étrangers", "famille insécurité", "famille Migrations"]
    assert sorted(familles, key=cle_fr) == [
        "famille étrangers",
        "famille insécurité",
        "famille Migrations",
        "famille renvoi",
    ]


def test_export_occurrences_csv(fichiers, client):
    """Export de toutes les occurrences classées (épreuve D2, 21/11/2026) : comptes du site retrouvés, orateur
    nommé pour les seuls députés et membres du Gouvernement."""
    import csv
    import io

    _importer(fichiers)
    r = client.get("/api/listes/export/occurrences.csv")
    assert r["Content-Disposition"].startswith("attachment")
    contenu = b"".join(r.streaming_content)
    assert r.streaming and int(r["Content-Length"]) == len(contenu)
    lignes = list(csv.DictReader(io.StringIO(contenu.decode("utf-8-sig")), delimiter=";"))
    assert lignes and all(x["orateur"] == "" for x in lignes if x["categorie_orateur"] == "autre")
    resume = client.get("/api/listes/resume").json()["listes"]
    for liste in resume:
        nom = f"famille « {liste['intitule']} »" if liste["famille"] else liste["intitule"]
        emplois = [x for x in lignes if x["liste"] == nom and x["classe"] == "emploi"]
        assert len(emplois) == liste["emploi"]


def test_export_occurrences_csv_en_memoire(fichiers, client, django_assert_max_num_queries):
    """Le fichier est calculé une fois par import (revue n° 18, M1) : le téléchargement suivant ne relit que
    l'import courant ; un nouvel import le recalcule."""
    _importer(fichiers)
    calculs._CACHE.clear()

    def telecharger():
        return b"".join(client.get("/api/listes/export/occurrences.csv").streaming_content)

    premier = telecharger()
    # flux, hors du cache des réponses : versions et import courant seulement, aucune occurrence relue
    with django_assert_max_num_queries(5):
        assert telecharger() == premier

    # gardé compressé (audit du 14/12/2026, P1)
    def imports_de_l_export():  # numéros d'import sous lesquels l'export est rangé (audit du 14/12/2026, B1)
        return [numero for numero, cle in calculs._CACHE if cle == "export_occurrences_csv"]

    (import_avant,) = imports_de_l_export()
    assert len(calculs._CACHE[import_avant, "export_occurrences_csv"][0]) < len(premier)
    _importer(fichiers)
    assert telecharger() == premier
    (import_apres,) = imports_de_l_export()  # la valeur de l'import précédent est retirée
    assert import_apres != import_avant


def test_export_prepare_d_avance(fichiers, client, monkeypatch):
    """Revue n° 52, F2 : l'export est prêt avant la première demande, puis après chaque import ; une erreur
    n'arrête pas le fil de préparation."""
    from listes import api, prechauffage

    monkeypatch.setattr(prechauffage.connection, "close", lambda: None)  # connexion du test, gardée ouverte
    calculs._CACHE.clear()
    assert prechauffage.preparer() is False  # aucun import
    calculs_faits = []
    calcul = api._export_occurrences
    monkeypatch.setattr(api, "_export_occurrences", lambda ctx: calculs_faits.append(1) or calcul(ctx))
    _importer(fichiers)
    assert prechauffage.preparer() and prechauffage.preparer() and len(calculs_faits) == 1
    assert b"".join(client.get("/api/listes/export/occurrences.csv").streaming_content)
    assert len(calculs_faits) == 1  # la demande n'a rien recalculé
    _importer(fichiers)
    assert prechauffage.preparer() and len(calculs_faits) == 2

    def en_panne():
        raise RuntimeError("base arrêtée")

    monkeypatch.setattr(api, "export_compresse", en_panne)
    assert prechauffage.preparer() is False


def test_relecture_continue(fichiers, client, monkeypatch, tmp_path):
    """Relecture continue (épreuve D3, 21/11/2026) : date de la dernière séance relue et occurrences plus
    récentes à relire (L7 : toutes ; L8 a : emplois), dans le contexte de chaque réponse."""
    from listes import api

    _importer(fichiers)
    dates = {
        "I7 disqualifier les arbitres": "2025-01-01",
        "I8a hors de la communauté politique": "2099-01-01",
    }
    (tmp_path / "relecture.json").write_text(json.dumps({"listes": dates}))
    monkeypatch.setattr(api, "DOSSIER", tmp_path)
    calculs._CACHE.clear()
    r = client.get("/api/listes/resume").json()["relecture"]
    assert r["L7"]["jusqu_au"] == "2025-01-01" and r["L7"]["a_relire"] > 0
    assert r["L8 a"]["a_relire"] == 0


def test_relecture_publiee_valide():
    """Le fichier publié couvre L7 et L8 a, avec des dates ISO passées."""
    chemin = Path(__file__).resolve().parents[2] / "docs/jalon3/relecture.json"
    listes = json.loads(chemin.read_text(encoding="utf-8"))["listes"]
    assert set(listes) == {calculs.L7, calculs.L8A}
    assert all(dt.date.fromisoformat(d) <= dt.date.today() for d in listes.values())


def test_fiche_de_l_orateur(fichiers, client):
    """Lien vers la fiche du député ou du sénateur (27/11/2026) : seulement pour un parlementaire dont la fiche
    est connue ; ni pour un membre du Gouvernement, ni pour un autre orateur."""
    from django.utils import timezone

    from collecte.models import EnregistrementBrut
    from donnees.models import Depute
    from listes import calculs
    from listes.models import Occurrence

    _importer(fichiers)
    url = "https://www.assemblee-nationale.fr/dyn/deputes/PA1"
    Depute.objects.create(
        uid="PA1", prenom="Jean", nom="Untel", url_source=url, identifiant_source="PA1",
        enregistrement_brut=EnregistrementBrut.objects.first(), date_verification=timezone.now(),
    )  # fmt: skip
    Occurrence.objects.filter(categorie=Occurrence.Categorie.DEPUTE).update(acteur="PA1")
    Occurrence.objects.exclude(categorie=Occurrence.Categorie.DEPUTE).update(acteur="PA1")
    calculs._CACHE.clear()
    r = client.get("/api/listes/extraits?liste=disqualifier-les-arbitres").json()
    for o in r["occurrences"]:
        assert o["fiche"] == (url if o["categorie"] == "depute" else ""), o["categorie"]
    assert any(o["fiche"] for o in r["occurrences"])


def test_emplois_par_groupe_pour_100_sieges(fichiers, client):
    """Refonte de l'analyse (04/12/2026) : emplois par groupe nommé, rapportés aux sièges moyens les jours de
    séance ; un groupe renommé compte avec le groupe qu'il suit ; Sénat : pas de tableau."""
    from donnees.models import AppartenanceGroupe

    rn = GroupePolitique.objects.get(uid="PO1")
    udr = _groupe("PO3", "UDR", dt.date(2024, 9, 12), dt.date(2025, 3, 15))
    uddplr = _groupe("PO4", "UDDPLR", dt.date(2025, 3, 16))

    def membre(acteur, groupe, debut, fin=None):
        AppartenanceGroupe.objects.create(
            acteur=acteur, groupe=groupe, qualite="membre", date_debut=debut, date_fin=fin,
            identifiant_source=acteur, enregistrement_brut=rn.enregistrement_brut, date_verification=timezone.now(),
        )  # fmt: skip

    for i in range(4):
        membre(f"PA{i}", rn, dt.date(2024, 7, 18))
    for i in (10, 11):
        membre(f"PA{i}", udr, dt.date(2024, 9, 12), dt.date(2025, 3, 15))
        membre(f"PA{i}", uddplr, dt.date(2025, 3, 16))
    liste = ["I8a hors de la communauté politique"]
    _ajouter(fichiers, [
        _occ("CRSANR5L17S2025O1N3-1-10", liste, ["khmers verts"], groupe="UDR", jour="2025-03-10"),
        _occ("CRSANR5L17S2025O1N4-1-10", liste, ["khmers verts"], groupe="UDDPLR", jour="2025-03-20"),
    ])  # fmt: skip
    _importer(fichiers)
    r = client.get("/api/listes/hors-de-la-communaute-politique").json()
    lignes = {x["groupe"]: x for x in r["par_groupe"]}
    assert set(lignes) == {"RN", "UDR → UDDPLR"}
    assert (lignes["UDR → UDDPLR"]["emplois"], lignes["UDR → UDDPLR"]["sieges_moyens"]) == (2, 2.0)
    assert lignes["UDR → UDDPLR"]["pour_100_sieges"] == 100.0
    assert (lignes["RN"]["emplois"], lignes["RN"]["sieges_moyens"], lignes["RN"]["pour_100_sieges"]) == (
        1,
        4.0,
        25.0,
    )
    assert (
        client.get("/api/listes/hors-de-la-communaute-politique?chambre=senat").json().get("par_groupe")
        is None
    )


@pytest.mark.django_db
def test_memo_valeur_commencee_avant_un_import():
    """Audit de qualité du 14/12/2026, B1 : un calcul commencé avant un import, et fini après qu'un autre fil a vu le
    nouvel import, ne doit pas être servi comme valeur à jour."""
    from listes.models import ImportListes

    def nouvel_import():
        return ImportListes.objects.create(consignes="v7", occurrences=0, fichiers={})

    nouvel_import()
    calculs._CACHE.clear()

    def calcul_lent():
        # pendant le calcul : l'import se termine, et un autre fil lit le mémo avec le nouvel import
        nouvel_import()
        assert calculs._memo("essai", lambda: "nouvelles données") == "nouvelles données"
        return "anciennes données"

    assert calculs._memo("essai", calcul_lent) == "anciennes données"  # la requête en cours reçoit son calcul
    assert (
        calculs._memo("essai", lambda: "recalcul") == "nouvelles données"
    )  # puis la valeur du dernier import
    # la valeur de l'ancien import reste rangée sous son numéro (jamais servie) jusqu'au calcul suivant
    calculs._memo("autre", lambda: "x")
    assert {numero for numero, _ in calculs._CACHE} == {ImportListes.objects.order_by("-date").first().pk}
