"""API : points d'accès principaux sur un jeu de faits minimal."""

import datetime as dt

import pytest
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.models import (
    DecisionCC,
    DossierLegislatif,
    Engagement493,
    Legislature,
    Loi,
    ModeRattachement,
    MotionCensure,
    Scrutin,
    Session,
)
from indicateurs import production
from indicateurs.calcul import calculer


@pytest.fixture
def faits(db):
    c = Collecte.objects.create(
        source=Source.AN_DOSSIERS, url="https://x/a.zip", nom_fichier="a.zip", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.AN_DOSSIERS,
        identifiant_source="x",
        empreinte="0" * 64,
        contenu={},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    t = {"enregistrement_brut": brut, "date_verification": timezone.now(), "url_source": ""}
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 1))
    ses = Session.objects.create(annee_parlementaire="2024-2025", type="ordinaire")
    dos_eng = DossierLegislatif.objects.create(
        uid="DLR5L17N50975",
        titre="Engagement",
        procedure_code="13",
        procedure_libelle="Engagement",
        legislature=leg,
        identifiant_source="DLR5L17N50975",
        **t,
    )
    dos_txt = DossierLegislatif.objects.create(
        uid="DLR5L17N50588",
        titre="PLFSS pour 2025",
        procedure_code="4",
        procedure_libelle="PLFSS",
        legislature=leg,
        identifiant_source="DLR5L17N50588",
        **t,
    )
    eng = Engagement493.objects.create(
        uid="L17-VD222534",
        date=dt.date(2024, 12, 2),
        declaration="DECL",
        dossier_engagement=dos_eng,
        dossier_texte=dos_txt,
        lecture="CMP",
        budgetaire=True,
        session=ses,
        identifiant_source="L17-VD222534",
        **t,
    )
    scr = Scrutin.objects.create(
        uid="VTANR5L17V519",
        numero=519,
        legislature=leg,
        date=dt.date(2024, 12, 4),
        session=ses,
        type_vote="MOC",
        titre="motion … alinéa 3",
        sort="adopté",
        pour=331,
        contre=0,
        abstentions=0,
        seuil=288,
        identifiant_source="V519",
        **t,
    )
    MotionCensure.objects.create(
        identifiant="MIONANR5L17B0638-N2",
        dossier=dos_eng,
        date_depot=dt.date(2024, 12, 2),
        alinea=3,
        statut="votee",
        engagement=eng,
        mode_rattachement_engagement=ModeRattachement.STRUCTUREL,
        scrutin=scr,
        mode_rattachement_scrutin=ModeRattachement.VOTE_REF,
        identifiant_source="m",
        **t,
    )
    loi = Loi.objects.create(
        numero="2024-1",
        date_promulgation=dt.date(2024, 12, 20),
        titre="loi",
        nature="ordinaire",
        presente_an=True,
        identifiant_source="l",
        **t,
    )
    DecisionCC.objects.create(
        ecli="ECLI:FR:CC:2024:2024.1.DC",
        numero="2024-1",
        nature_qualifiee="DC04",
        date=dt.date(2024, 12, 19),
        solution_brute="Non conformité partielle - réserve",
        issue_principale="nc_partielle",
        reserves=True,
        loi=loi,
        legislature=leg,
        identifiant_source="d",
        **t,
    )
    calculer()


def test_indicateur_i1(client, faits):
    r = client.get("/api/indicateurs/I1?periode_type=legislature&periode=17").json()
    valeurs = {v["ventilation"]: float(v["valeur"]) for v in r["valeurs"]}
    assert valeurs["total"] == 1 and valeurs["budgetaire"] == 1
    assert r["definition"]["texte_methode"] and r["collectes"]


def test_indicateur_i3_parts(client, faits):
    r = client.get("/api/indicateurs/I3?periode_type=legislature&periode=17").json()
    valeurs = {v["ventilation"]: v for v in r["valeurs"]}
    assert float(valeurs["part_censures_deferees"]["valeur"]) == 1.0
    assert valeurs["part_censures_promulguees"]["denominateur"] == 1
    r = client.get("/api/indicateurs/I3?periode_type=legislature_annee").json()
    valeurs = {(v["periode"], v["ventilation"]): float(v["valeur"]) for v in r["valeurs"]}
    assert valeurs[("17/2024-2025", "deferees")] == 1 and valeurs[("17/2024-2025", "lois_promulguees")] == 1
    [d] = client.get("/api/decisions?legislature=17").json()
    assert d["annee_parlementaire"] == "2024-2025" and d["source"]["verifie_le"]
    r = client.get("/api/indicateurs/I3?periode_type=legislature_session").json()
    assert {v["periode"] for v in r["valeurs"]} == {"17/2024-2025/ordinaire"}


def test_motion_ecart_au_seuil(client, faits):
    [m] = client.get("/api/motions?legislature=17").json()
    assert m["scrutin"]["ecart_au_seuil"] == 288 - 331 and m["rattachement_scrutin"] == "vote_ref"
    assert m["annee_parlementaire"] == "2024-2025"


def test_engagements_et_csv(client, faits):
    [e] = client.get("/api/engagements?legislature=17").json()
    assert e["texte"] == "PLFSS pour 2025" and e["nombre_motions"] == 1
    csv = client.get("/api/export/decisions.csv").content.decode("utf-8-sig")
    assert csv.splitlines()[0].startswith("numero;ecli") and "2024-1" in csv


def test_indicateur_inconnu(client, db):
    assert client.get("/api/indicateurs/I9").status_code == 404


def test_cellule_csv_neutralise_les_formules():
    from api.routes.exports import _cellule_csv

    assert _cellule_csv("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert _cellule_csv("-1+2") == "'-1+2"
    assert _cellule_csv("Loi de finances") == "Loi de finances"
    assert _cellule_csv(42) == 42


def test_legislatures(client, faits):
    r = client.get("/api/legislatures").json()
    assert r == [{"numero": 17, "date_debut": "2024-07-01", "date_fin": None}]


def test_deputes_a_une_date(client, faits):
    """Liste nominative de la page Composition : groupe, siège, circonscription, tri par siège."""
    from donnees.models import AppartenanceGroupe, Depute, GroupePolitique

    t = {
        "enregistrement_brut": EnregistrementBrut.objects.first(),
        "date_verification": timezone.now(),
        "identifiant_source": "x",
    }
    g = GroupePolitique.objects.create(uid="PO1", libelle="Groupe A", libelle_abrege="A", **t)
    for uid, siege, prenom in (("PA2", 12, "Zoé"), ("PA1", None, "Albert"), ("PA3", 3, "Marc")):
        Depute.objects.create(
            uid=uid, civilite="M.", prenom=prenom, nom=f"Nom{uid}", url_source=f"u/{uid}", **t
        )
        AppartenanceGroupe.objects.create(
            acteur=uid,
            groupe=g,
            qualite="membre",
            place_hemicycle=siege,
            circonscription="Ain (1re)",
            date_debut=dt.date(2024, 7, 18),
            **t,
        )
    AppartenanceGroupe.objects.filter(acteur="PA3").update(date_fin=dt.date(2025, 1, 1))
    r = client.get("/api/deputes?date=2025-06-01&groupe=PO1").json()
    assert [d["uid"] for d in r] == ["PA2", "PA1"]  # PA3 sorti ; siège inconnu en dernier
    assert (
        r[0]["circonscription"] == "Ain (1re)" and r[0]["url"] == "u/PA2" and r[1]["place_hemicycle"] is None
    )
    assert len(client.get("/api/deputes?date=2024-12-01").json()) == 3


def test_lecture_des_mandats_amo30():
    import datetime as dt

    from donnees.transformation.outils import _circonscription, _mandat_a, _siege, _texte

    assert _texte({"@xsi:nil": "true"}) == "" and _texte(" Lamblin ") == "Lamblin"
    assert _siege({"mandature": {"placeHemicycle": "245"}}) == 245
    assert _siege({"mandature": {"placeHemicycle": None}}) is None
    lieu = {"election": {"lieu": {"departement": "Meurthe-et-Moselle", "numCirco": "4"}}}
    assert _circonscription(lieu) == "Meurthe-et-Moselle (4e)"
    assert _circonscription({"election": {"lieu": {"departement": "Ain", "numCirco": "1"}}}) == "Ain (1re)"
    mandats = [(dt.date(2017, 6, 21), dt.date(2022, 6, 21), 10, "A"), (dt.date(2022, 6, 22), None, 20, "B")]
    assert (
        _mandat_a(mandats, dt.date(2023, 1, 1))[2] == 20 and _mandat_a(mandats, dt.date(2010, 1, 1)) is None
    )


def test_production_d_un_indicateur(client, faits):
    """Transparence (06/11/2026) : parcours des données et code réellement exécuté."""
    r = client.get("/api/indicateurs/I3/production").json()
    assert r["code"] == "I3" and r["resultats"]["nombre"] > 0
    libelles = {f["libelle"].split(" (")[0]: f["nombre"] for f in r["faits"]}
    assert libelles["retenues : lois ordinaires et organiques"] == 1
    sources = {c["nom"]: c["source"] for c in r["code_source"]}
    assert (
        sources["calculer() — bloc I3"].startswith("# I3 —")
        and "# I1 —" not in sources["calculer() — bloc I3"]
    )
    assert sources["periodes"].startswith("def periodes(")
    assert client.get("/api/indicateurs/I9/production").status_code == 404


@pytest.mark.parametrize("code", sorted(production.SOURCES))
def test_production_de_chaque_indicateur(client, faits, code):
    """B2 (audit du 14/12/2026) : la page « Comment ce chiffre est produit » découpe calculer() d'après ses
    commentaires. Un commentaire renommé ou déplacé ferait répondre 500 à un seul code : on les essaie tous,
    et chaque bloc doit s'arrêter avant celui d'un autre indicateur."""
    r = client.get(f"/api/indicateurs/{code}/production")
    assert r.status_code == 200
    r = r.json()
    nom = production.CODES.get(code, code)
    marque = production.BLOCS.get(nom, nom)
    bloc = r["code_source"][-1]
    assert bloc["nom"] == f"calculer() — bloc {marque}" and bloc["source"].startswith(f"# {marque} ")
    autres = {production.BLOCS.get(n, n) for n in (production.CODES.get(c, c) for c in production.SOURCES)}
    autres.discard(marque)
    entetes = [ligne for ligne in bloc["source"].splitlines()[1:] if ligne.startswith("# ")]
    assert not [e for e in entetes if any(e.startswith(f"# {m} ") for m in autres)]
    assert r["faits"] and all(isinstance(f["nombre"], int) for f in r["faits"])


@pytest.mark.parametrize(
    "code, bloc, absent",
    [
        ("C1", "# C1 —", "# H —"),
        ("H", "# H —", "# C5 —"),
        ("C3a", "# C3a, C3b —", "# Facteurs"),
        ("c3b", "# C3a, C3b —", "# Facteurs"),
        ("C5", "# C5 —", "# C3a"),
        ("FC", "# Facteurs confondants", "collectes ="),
    ],
)
def test_production_des_indicateurs_du_jalon_2(client, faits, code, bloc, absent):
    """Même transparence que pour les indicateurs I (demande du porteur du 15/11/2026) : chaque bloc de calcul
    s'arrête au bloc suivant, et le code de lecture des censures est montré."""
    r = client.get(f"/api/indicateurs/{code}/production").json()
    assert r["code"] == {"c3b": "C3b"}.get(code, code)
    calcul = r["code_source"][-1]["source"]
    assert calcul.startswith(bloc) and absent not in calcul
    assert r["faits"] and all(isinstance(f["nombre"], int) for f in r["faits"])
    noms = {c["nom"] for c in r["code_source"]}
    if code in ("C1", "H", "c3b", "C5"):
        assert "censures" in noms  # donnees.censures.censures : repérage des motifs


def test_themes_du_senat(client, faits):
    from donnees.models import Loi, LoiTheme, Theme

    loi = Loi.objects.get()
    t = Theme.objects.create(libelle="Sécurité sociale", slug="securite-sociale")
    LoiTheme.objects.create(
        loi=loi,
        theme=t,
        identifiant_source=loi.numero,
        url_source="http://www.senat.fr/d.html",
        enregistrement_brut=EnregistrementBrut.objects.first(),
        date_verification=timezone.now(),
    )
    assert client.get("/api/themes").json() == [
        {
            "slug": "securite-sociale",
            "libelle": "Sécurité sociale",
            "lois": 1,
            "lois_49_3": 0,
            "lois_deferees": 1,
            "lois_cavaliers": 0,
            "lois_qpc": 0,
            "lois_qpc_probables": 0,
        }
    ]
    r = client.get("/api/themes/securite-sociale").json()
    [lo] = r["lois"]
    assert lo["url_senat"] == "http://www.senat.fr/d.html" and lo["decision"]["issue"]
    [d] = client.get("/api/decisions?legislature=17").json()
    assert d["themes"] == [{"slug": "securite-sociale", "libelle": "Sécurité sociale"}]
    assert client.get("/api/themes/inconnu").status_code == 404
    # Nom de thème hors format (revue n° 5, M1) : 404, sans requête en base
    for mauvais in ("..", "Securite-Sociale", "a b", "x" * 101):
        assert client.get(f"/api/themes/{mauvais}").status_code == 404


def test_themes_d_un_engagement_toutes_les_lois_du_texte(client, faits):
    """Un dossier peut produire plusieurs lois : l'engagement porte les thèmes de toutes (revue n° 5, M3)."""
    from donnees.models import Engagement493, Loi, LoiTheme, Theme

    eng = Engagement493.objects.get()
    trace = {
        "url_source": "https://www.senat.fr/d.html",
        "enregistrement_brut": EnregistrementBrut.objects.first(),
        "date_verification": timezone.now(),
    }
    loi = Loi.objects.get()
    loi.dossier = eng.dossier_texte
    loi.save()
    autre = Loi.objects.create(
        numero="2024-2",
        date_promulgation=dt.date(2024, 12, 20),
        titre="loi organique",
        nature="organique",
        presente_an=True,
        identifiant_source="l2",
        dossier=eng.dossier_texte,
        url_source="",
        enregistrement_brut=trace["enregistrement_brut"],
        date_verification=trace["date_verification"],
    )
    for lo, libelle in ((loi, "Budget"), (autre, "Collectivités territoriales"), (autre, "Budget")):
        theme, _ = Theme.objects.get_or_create(libelle=libelle, slug=libelle.lower()[:6])
        LoiTheme.objects.create(loi=lo, theme=theme, identifiant_source=lo.numero, **trace)
    [e] = client.get("/api/engagements").json()
    assert [t["libelle"] for t in e["themes"]] == ["Budget", "Collectivités territoriales"]
    assert e["texte_uid"] == eng.dossier_texte.uid and e["lois"] == sorted([loi.numero, "2024-2"])
    # Liste des thèmes : lois avec au moins un 49.3 sur leur texte, comptées une fois par thème
    budget = next(t for t in client.get("/api/themes").json() if t["slug"] == "budget")
    assert (budget["lois"], budget["lois_49_3"]) == (2, 2)


def test_complements_jalon2_par_loi():
    """Pages Thèmes (15/11/2026) : articles cavaliers par loi (C5) et censures QPC par décision (C3b)."""
    from api.routes.themes import complements_jalon2

    c5 = [{"loi_id": 1, "total": 2}, {"loi_id": 1, "total": 1}, {"loi_id": None, "total": 4}]
    j = dt.date(2021, 5, 1)
    censure = {"date": j, "url": "u"}
    c3b = [
        {"cle": 1, "censures": [
            {**censure, "decision": "2021-1 QPC", "mode": "historique_legifrance"},
            {**censure, "decision": "2021-1 QPC", "mode": "decision_numero"},  # une ligne qui cite : citée
            {**censure, "decision": "2020-9 QPC", "date": dt.date(2020, 1, 1), "mode": "decision_date"},
        ]},
        {"cle": 2, "censures": [{**censure, "decision": "2021-2 QPC", "mode": "historique_legifrance"}]},
    ]  # fmt: skip
    cavaliers, qpc = complements_jalon2(c5, c3b)
    assert cavaliers == {1: 3}
    assert [(q["decision"], q["probable"]) for q in qpc[1]] == [("2020-9 QPC", False), ("2021-1 QPC", False)]
    assert [(q["decision"], q["probable"]) for q in qpc[2]] == [("2021-2 QPC", True)]


def test_themes_avec_cavaliers_et_qpc(client, faits, monkeypatch):
    """La liste et la page d'un thème comptent les lois avec cavaliers et censurées en QPC (deux séries)."""
    import api.routes.themes as module
    from donnees.models import Loi, LoiTheme, Theme

    loi = Loi.objects.get()
    t = Theme.objects.create(libelle="Justice", slug="justice")
    LoiTheme.objects.create(
        loi=loi, theme=t, identifiant_source=loi.numero, url_source="",
        enregistrement_brut=EnregistrementBrut.objects.first(), date_verification=timezone.now(),
    )  # fmt: skip
    q = {"decision": "2025-1 QPC", "date": dt.date(2025, 3, 1), "url": "u", "mode": "historique_legifrance"}
    listes = {"C5": [{"loi_id": loi.id, "total": 2}], "C3b": [{"cle": loi.id, "censures": [q]}]}
    monkeypatch.setattr(module, "_detail_lois", lambda code, *_a, **_k: listes[code])
    [r] = client.get("/api/themes").json()
    assert (r["lois_cavaliers"], r["lois_qpc"], r["lois_qpc_probables"]) == (1, 0, 1)
    [lo] = client.get("/api/themes/justice").json()["lois"]
    assert lo["cavaliers"] == 2 and lo["qpc"] == [
        {"decision": "2025-1 QPC", "date": "2025-03-01", "url": "u", "probable": True}
    ]


def test_collectes_donnent_un_libelle_lisible(faits, client):
    """Page Sources et corrections (13/12/2026) : libellé de la source à côté de son code interne."""
    r = client.get("/api/collectes").json()
    c = next(x for x in r if x["source"] == "AN_DOSSIERS")
    assert c["source_libelle"] == "Assemblée nationale — dossiers législatifs"


def test_collecte_en_anomalie_remonte_a_la_derniere_verifiee(db, client):
    """Demande du porteur du 13/12/2026 : sous une collecte en anomalie, la dernière vérifiée et le nombre
    d'anomalies successives."""
    maintenant = timezone.now()
    for jours, statut in ((5, "ok"), (4, "ok"), (2, "echec"), (1, "md5_discordant"), (0, "echec")):
        c = Collecte.objects.create(
            source=Source.AN_SCRUTINS,
            url="https://x/s.zip",
            nom_fichier="s.zip",
            statut=statut,
            md5_calcule=f"md5-{jours}",
        )
        Collecte.objects.filter(pk=c.pk).update(date_collecte=maintenant - dt.timedelta(days=jours))
    Collecte.objects.create(source=Source.AN_ACTEURS, url="https://x/a.zip", nom_fichier="a.zip", statut="ok")
    r = {x["nom_fichier"]: x for x in client.get("/api/collectes").json()}
    assert r["s.zip"]["statut"] == "echec" and r["s.zip"]["echecs_successifs"] == 3
    assert r["s.zip"]["derniere_reussie"]["md5_calcule"] == "md5-4"
    assert r["a.zip"]["echecs_successifs"] == 0 and r["a.zip"]["derniere_reussie"] is None
