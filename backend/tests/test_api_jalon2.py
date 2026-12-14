# ruff: noqa: E501  (jeux de données de test sur une ligne)
"""API du jalon 2 (page H et facteurs confondants, 14/11/2026) : séries, marges et période incomplète dans les
valeurs ; export CSV des résultats ; membres du Conseil qui ont siégé."""

import datetime as dt
from decimal import Decimal

from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.models import DecisionCC, Legislature, MembreConseil, PresenceDecision
from indicateurs.calcul import definitions
from indicateurs.models import LotCalcul, ResultatIndicateur


def _resultat(code="H"):
    d = definitions()[code]
    return ResultatIndicateur.objects.create(
        lot=LotCalcul.objects.create(), definition=d, periode_type="legislature", periode="15", serie="decision_cite_loi",
        ventilation="ensemble_5ans/part_promulguees", valeur=Decimal("0.1486"), numerateur=37, denominateur=249,
        borne_basse=Decimal("0.1098"), borne_haute=Decimal("0.1981"), incomplet=True,
    )  # fmt: skip


def test_valeurs_avec_serie_marge_et_periode_incomplete(db, client):
    _resultat()
    v = client.get("/api/indicateurs/H?periode_type=legislature").json()["valeurs"][0]
    assert v["serie"] == "decision_cite_loi" and v["incomplet"] is True
    assert (Decimal(v["borne_basse"]), Decimal(v["borne_haute"])) == (Decimal("0.1098"), Decimal("0.1981"))
    # jalon 1 : mêmes clés, valeurs par défaut
    i1 = ResultatIndicateur.objects.create(
        lot=LotCalcul.objects.create(),
        definition=definitions()["I1"],
        periode_type="legislature",
        periode="17",
        valeur=3,
    )
    w = client.get("/api/indicateurs/I1").json()["valeurs"][0]
    assert (w["serie"], w["borne_basse"], w["incomplet"]) == ("", None, False) and i1.pk


def test_export_csv_des_resultats(db, client):
    _resultat()
    r = client.get("/api/export/indicateurs/h.csv")
    lignes = r.content.decode("utf-8-sig").splitlines()
    assert r.status_code == 200 and lignes[0].startswith("code;version;lot;")
    assert lignes[1].split(";")[6:] == [
        "decision_cite_loi", "ensemble_5ans/part_promulguees", "0.1486", "37", "249", "0.1098", "0.1981", "True",
    ]  # fmt: skip
    assert client.get("/api/export/indicateurs/I9.csv").status_code == 404


def test_membres_qui_ont_siege(db, client):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.CONSTIT, identifiant_source="x", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    source = "https://www.conseil-constitutionnel.fr/les-membres-depuis-1959"
    president = MembreConseil.objects.create(nom="A", qualite="nomme", source_officielle=source)
    membre = MembreConseil.objects.create(nom="B", qualite="nomme", source_officielle=source)
    MembreConseil.objects.create(nom="C", qualite="nomme", source_officielle=source)  # n'a pas siégé
    for i, jour in enumerate((dt.date(2025, 3, 1), dt.date(2025, 6, 1))):
        d = DecisionCC.objects.create(
            ecli=f"ECLI:FR:CC:2025:2025.{i}.QPC", numero=f"2025-{i}", nature=DecisionCC.Nature.QPC, date=jour,
            solution_brute="Conformité", issue_principale=DecisionCC.Issue.CONFORMITE, legislature=leg,
            identifiant_source=f"x{i}", enregistrement_brut=brut, date_verification=timezone.now(),
        )  # fmt: skip
        PresenceDecision.objects.create(decision=d, membre=president, role="president")
        PresenceDecision.objects.create(decision=d, membre=membre)
    r = {m["nom"]: m for m in client.get("/api/conseil/membres").json()}
    assert set(r) == {"A", "B"}
    assert (r["A"]["decisions"], r["A"]["presidences"], r["B"]["presidences"]) == (2, 2, 0)
    assert (r["B"]["premiere_seance"], r["B"]["derniere_seance"]) == ("2025-03-01", "2025-06-01")


def test_liste_des_lois_censurees_repond(db, client):
    r = client.get("/api/droits-et-libertes/lois?legislature=15")
    assert r.status_code == 200 and r.json() == []


def test_code_sans_tenir_compte_de_la_casse(db, client):
    """« C3a » : la mise en majuscules donnait « C3A », inconnu (404) ; corrigé le 14/11/2026."""
    d = definitions()["C3a"]
    ResultatIndicateur.objects.create(
        lot=LotCalcul.objects.create(),
        definition=d,
        periode_type="annee_promulgation",
        periode="2015",
        ventilation="lois",
        valeur=44,
    )
    for code in ("C3a", "c3a", "C3A"):
        assert client.get(f"/api/indicateurs/{code}").status_code == 200
        assert client.get(f"/api/export/indicateurs/{code}.csv").status_code == 200


def test_table_de_correspondance_publiee(db, client):
    r = client.get("/api/droits-et-libertes/correspondance").json()
    assert len(r) > 80 and all(x["famille"] for x in r)
    assert {x["famille"] for x in r} >= {"1", "2", "3", "4", "5", "6", "ignorée"}
    assert r[0]["titre"].startswith("Titre")


def test_dernier_resultat_toutes_versions(db):
    """Audit du 13/12/2026, P1 : le dernier résultat est cherché version par version (index
    « resultat_dernier ») ; il reste le plus récent, quelle que soit la version de la définition."""
    from indicateurs.models import DefinitionIndicateur

    v1 = DefinitionIndicateur.objects.create(
        code="ZZ", version=1, date="2026-12-01", intitule="x", texte_methode="x"
    )
    v2 = DefinitionIndicateur.objects.create(
        code="ZZ", version=2, date="2026-12-10", intitule="x", texte_methode="x"
    )
    assert ResultatIndicateur.dernier("ZZ") is None
    ancien = ResultatIndicateur.objects.create(
        lot=LotCalcul.objects.create(), definition=v2, periode_type="legislature", periode="17", valeur=1
    )
    recent = ResultatIndicateur.objects.create(
        lot=LotCalcul.objects.create(), definition=v1, periode_type="legislature", periode="17", valeur=2
    )
    ResultatIndicateur.objects.filter(pk=ancien.pk).update(date_calcul=timezone.now() - dt.timedelta(days=1))
    assert ResultatIndicateur.dernier("ZZ") == recent


def test_lot_de_calcul_et_purge(db):
    """Audit du 13/12/2026, A2 : les collectes sont reliées au lot, pas à chaque résultat. Purge (décision
    du porteur du 14/12/2026) : 30 jours avant le DERNIER lot ; sans lot nouveau, rien n'est supprimé."""
    from indicateurs.calcul import calculer

    lot = LotCalcul.objects.get(id=calculer())
    assert lot.resultats.count() > 100
    d = definitions()["I1"]
    maintenant = timezone.now()
    for jours in (45, 31, 29):
        ancien = LotCalcul.objects.create(date_calcul=maintenant - dt.timedelta(days=jours))
        ResultatIndicateur.objects.create(
            lot=ancien, definition=d, periode_type="legislature", periode="17", valeur=1
        )
    LotCalcul.objects.filter(id=lot.id).update(date_calcul=maintenant - dt.timedelta(days=60))
    # le dernier lot a 29 jours : rien de plus de 30 jours avant lui, sauf le lot de 60 jours
    assert LotCalcul.purger(30) == 1 and not LotCalcul.objects.filter(id=lot.id).exists()
    assert not ResultatIndicateur.objects.filter(lot_id=lot.id).exists()
    # aucun calcul réussi depuis 29 jours : les lots de 45 et 31 jours restent (moins de 30 jours avant le dernier)
    assert LotCalcul.purger(30) == 0 and LotCalcul.objects.count() == 3
    # un calcul réussit de nouveau : les lots de 45 et 31 jours partent, celui de 29 jours reste
    LotCalcul.objects.create()
    assert LotCalcul.purger(30) == 2 and LotCalcul.objects.count() == 2
