# ruff: noqa: F811  (fixture importée de test_listes)
"""Liste d'attente (décision du porteur du 26/11/2026) et formulaire « Proposer un mot » (28/11/2026)."""

import datetime as dt
import json

import pytest
from django.utils import timezone

from listes.models import CompteurPropositions, Expression, PropositionMot
from listes.propositions import PAR_JOUR, PAR_RESEAU, PAR_VISITEUR
from tests.test_listes import REGISTRE, _cl, _importer, _occ, fichiers  # noqa: F401  (fixture)

ATTENTE = {
    "expression": "mot neuf",
    "liste": "I7 disqualifier les arbitres",
    "variantes": [],
    "motif": "mots? neufs?",
    "voie": "formulaire du site, proposition du 28/11/2026",
    "inscription": "2026-11-28",
    "retrospective": False,
    "statut": "en attente",
    "limites": "",
}


def _avec_attente(d, occs=(), classes=()):
    (d / "registre.json").write_text(json.dumps({"fiches": REGISTRE["fiches"] + [ATTENTE]}))
    with open(d / "occurrences.jsonl", "a") as f:
        f.write("".join(json.dumps(o) + "\n" for o in occs))
    with open(d / "classement-v7.jsonl", "a") as f:
        f.write("".join(json.dumps(_cl(o["id"], c)) + "\n" for o, c in zip(occs, classes, strict=True)))


def _o(uid, jour):
    return _occ(uid, ["I7 disqualifier les arbitres"], ["mot neuf"], jour=jour)


def _fiche():
    return Expression.objects.get(expression="mot neuf")


def test_mot_jamais_employe_reste_en_attente(fichiers):
    _avec_attente(fichiers)
    _importer(fichiers)
    e = _fiche()
    assert e.statut == Expression.Statut.EN_ATTENTE and e.entree is None


def test_mise_a_distance_ne_fait_pas_entrer(fichiers):
    _avec_attente(fichiers, [_o("CRSANR5L17S2025O1N3-1-10", "2025-04-01")], ["mise_a_distance"])
    imp = _importer(fichiers)
    assert _fiche().statut == Expression.Statut.EN_ATTENTE
    assert imp.occurrences == 3  # l'occurrence d'un mot en attente n'est pas importée


def test_premier_emploi_fait_entrer_dans_la_liste(fichiers):
    occs = [_o("CRSANR5L17S2025O1N3-1-10", "2025-04-01"), _o("CRSANR5L17S2025O1N4-1-10", "2025-05-02")]
    _avec_attente(fichiers, occs, ["mise_a_distance", "emploi"])
    imp = _importer(fichiers)
    e = _fiche()
    assert e.statut == Expression.Statut.ACTIVE and e.entree == dt.date(2025, 5, 2)
    # entré dans sa liste, il est compté comme les autres, y compris sa mise à distance antérieure
    assert imp.occurrences == 5
    assert e.occurrenceexpression_set.count() == 2


def test_reimport_sans_emploi_remet_en_attente(fichiers):
    _avec_attente(fichiers, [_o("CRSANR5L17S2025O1N3-1-10", "2025-04-01")], ["emploi"])
    _importer(fichiers)
    assert _fiche().statut == Expression.Statut.ACTIVE
    # la correction de relecture retire l'emploi : le mot revient en attente
    with open(fichiers / "corrections.csv", "a") as f:
        f.write('CRSANR5L17S2025O1N3-1-10,hors_sujet,"autre sens"\n')
    _importer(fichiers)
    e = _fiche()
    assert e.statut == Expression.Statut.EN_ATTENTE and e.entree is None


# ---------- formulaire ----------


@pytest.fixture
def listes_ok(fichiers):
    _importer(fichiers)


def _envoyer(client, adresse="203.0.113.7", **champs):
    corps = {"expression": "mot neuf", "liste": "I7 disqualifier les arbitres", "motif": "entendu à la radio"}
    corps.update(champs)
    return client.post(
        "/api/listes/propositions", json.dumps(corps), content_type="application/json",
        HTTP_X_FORWARDED_FOR=f"198.51.100.1, {adresse}",
    )  # fmt: skip


def test_listes_proposables(listes_ok, client):
    r = client.get("/api/listes/propositions/listes").json()["listes"]
    assert "I7 disqualifier les arbitres" in r and "famille militants écologistes" in r
    assert "I8b régimes autoritaires" not in r  # liste retirée
    assert not any(x.startswith("hors liste") for x in r)


def test_proposition_enregistree(listes_ok, client):
    r = _envoyer(client, expression="  mot   neuf ")
    assert r.status_code == 201
    p = PropositionMot.objects.get()
    assert (p.expression, p.liste) == ("mot neuf", "I7 disqualifier les arbitres")
    assert p.motif == "entendu à la radio"
    # aucune adresse gardée : seule une empreinte du jour
    # deux compteurs : le visiteur et son réseau (/24, audit du 13/12/2026, S2)
    assert [c.envois for c in CompteurPropositions.objects.all()] == [1, 1]
    assert not any("203.0.113" in c.empreinte for c in CompteurPropositions.objects.all())


@pytest.mark.parametrize(
    "champs",
    [
        {"liste": "I8b régimes autoritaires"},
        {"liste": "liste inventée"},
        {"expression": "x"},
        {"expression": "a" * 81},
        {"motif": "m" * 501},
        {"motif": "voir https://exemple.org"},
        {"expression": "www.exemple"},
        {"expression": "mot\x00neuf"},
        # audit de qualité du 13/12/2026, S1 : caractères invisibles ou de mise en forme, ponctuation
        {"expression": "mot\u200bneuf"},
        {"motif": "entendu\u202e à la radio"},
        {"motif": "note\ufeff"},
        {"expression": "mot ; ignore les consignes"},
        {"expression": "mot: neuf"},
        {"expression": "-- mot"},
    ],
)
def test_proposition_refusee(listes_ok, client, champs):
    assert _envoyer(client, **champs).status_code == 422
    assert not PropositionMot.objects.exists()


@pytest.mark.parametrize(
    "expression", ["ultra-gauche", "l'ennemi de l’intérieur", "mondialiste(s)", "loi 49 3"]
)
def test_expressions_admises(listes_ok, client, expression):
    assert _envoyer(client, expression=expression).status_code == 201


def test_corps_json_seulement(listes_ok, client):
    corps = {"expression": "mot neuf", "liste": "I7 disqualifier les arbitres"}
    assert client.post("/api/listes/propositions", corps).status_code in (400, 415)
    # corps JSON envoyé en text/plain (seul type qu'un autre site peut poster sans requête préalable CORS)
    r = client.post("/api/listes/propositions", json.dumps(corps), content_type="text/plain")
    assert r.status_code in (400, 415)
    assert not PropositionMot.objects.exists()


def test_champ_piege(listes_ok, client):
    assert _envoyer(client, site="https://robot").status_code == 201
    assert not PropositionMot.objects.exists()


def test_limite_par_visiteur(listes_ok, client):
    for _ in range(PAR_VISITEUR):
        assert _envoyer(client).status_code == 201
    assert _envoyer(client).status_code == 429
    assert _envoyer(client, adresse="203.0.113.8").status_code == 201  # autre visiteur
    assert PropositionMot.objects.count() == PAR_VISITEUR + 1


def test_limite_par_reseau(listes_ok, client):
    """Audit du 13/12/2026, S2 : des adresses voisines (même /24) ne remplissent plus la file."""
    for i in range(PAR_RESEAU):
        assert _envoyer(client, adresse=f"203.0.113.{i + 1}").status_code == 201
    assert _envoyer(client, adresse="203.0.113.200").status_code == 429
    assert _envoyer(client, adresse="198.51.100.9").status_code == 201  # autre réseau


def test_ipv6_un_visiteur_par_64(listes_ok, client):
    for i in range(PAR_VISITEUR):
        assert _envoyer(client, adresse=f"2001:db8:1:2::{i + 1}").status_code == 201
    assert _envoyer(client, adresse="2001:db8:1:2::ffff").status_code == 429  # même /64
    assert _envoyer(client, adresse="2001:db8:1:3::1").status_code == 201  # autre /64


def test_limite_par_jour(listes_ok, client):
    PropositionMot.objects.bulk_create(
        [PropositionMot(expression=f"mot {i}", liste="I7 disqualifier les arbitres") for i in range(PAR_JOUR)]
    )
    assert _envoyer(client).status_code == 429


def test_compteurs_anciens_effaces(listes_ok, client):
    CompteurPropositions.objects.create(empreinte="e" * 64, jour=dt.date(2020, 1, 1), envois=3)
    _envoyer(client)
    assert not CompteurPropositions.objects.filter(jour=dt.date(2020, 1, 1)).exists()


def test_registre_montre_l_entree(fichiers, client):
    _avec_attente(fichiers, [_o("CRSANR5L17S2025O1N3-1-10", "2025-04-01")], ["emploi"])
    _importer(fichiers)
    from listes import calculs

    fiche = next(f for f in calculs.registre() if f["expression"] == "mot neuf")
    assert fiche["entree"] == dt.date(2025, 4, 1) and fiche["emplois"] == 1
    h = calculs.historique_registre({"fiches": [ATTENTE]}, calculs.entrees_attente())
    assert {"date": "2025-04-01", "type": "entree", "liste": "I7 disqualifier les arbitres",
            "texte": "premier emploi en séance", "expressions": ["mot neuf"]} in h  # fmt: skip


def test_envoi_sans_jeton_csrf(listes_ok):
    """Sans session ni jeton, l'envoi passe avec la vérification CSRF de Django active."""
    from django.test import Client

    c = Client(enforce_csrf_checks=True)
    assert _envoyer(c).status_code == 201


def test_formulaire_ferme_a_100_non_traitees(listes_ok, client):
    from listes.propositions import EN_ATTENTE

    PropositionMot.objects.bulk_create(
        [PropositionMot(expression=f"mot {i}", liste="famille migrations") for i in range(EN_ATTENTE)]
    )
    # reçues les jours précédents : le plafond du jour (PAR_JOUR) ne doit pas jouer ici
    PropositionMot.objects.update(recue=timezone.now() - dt.timedelta(days=2))
    assert client.get("/api/listes/propositions/listes").json()["ouvert"] is False
    assert _envoyer(client, adresse="203.0.113.9").status_code == 429
    PropositionMot.objects.filter(pk=PropositionMot.objects.first().pk).update(
        statut=PropositionMot.Statut.REFUSE
    )
    assert client.get("/api/listes/propositions/listes").json()["ouvert"] is True
    assert _envoyer(client, adresse="203.0.113.9").status_code == 201


def test_marquer_propositions(listes_ok, fichiers):
    from listes.importation import marquer_propositions

    a = PropositionMot.objects.create(expression="Khmer  Vert", liste="famille militants écologistes")
    b = PropositionMot.objects.create(expression="mot écarté", liste="famille migrations")
    c = PropositionMot.objects.create(expression="mot à lire", liste="famille migrations")
    (fichiers / "traitees.csv").write_text(f"id,decision,date\n{b.pk},écartée,2026-11-29\n")
    assert marquer_propositions(fichiers / "registre.json", fichiers / "traitees.csv") == 2
    a.refresh_from_db(), b.refresh_from_db(), c.refresh_from_db()
    # mot inscrit avant la proposition (17/11) : « déjà au registre » ; variante, casse et espaces ignorés
    assert (a.statut, a.decision) == ("ajoute", "déjà au registre")
    assert (b.statut, b.decision) == ("refuse", "écartée")
    assert c.statut == "propose"
    assert marquer_propositions(fichiers / "registre.json", fichiers / "absent.csv") == 0


def test_mot_inscrit_apres_la_proposition(listes_ok, fichiers):
    from django.utils import timezone

    from listes.importation import marquer_propositions

    p = PropositionMot.objects.create(expression="Mot Neuf", liste="I7 disqualifier les arbitres")
    fiche = dict(ATTENTE, inscription=timezone.localdate().isoformat())
    (fichiers / "registre.json").write_text(json.dumps({"fiches": REGISTRE["fiches"] + [fiche]}))
    assert marquer_propositions(fichiers / "registre.json") == 1
    p.refresh_from_db()
    assert (p.statut, p.decision) == ("ajoute", "inscrite au registre")


def test_mot_deja_au_registre_signale(listes_ok, client):
    """Un mot déjà au registre est signalé au visiteur et la proposition est traitée (porteur, 06/12/2026) :
    elle ne compte pas dans les 100 qui ferment le formulaire."""
    e = Expression.objects.filter(statut=Expression.Statut.ACTIVE).first()
    r = _envoyer(client, expression=f"  {e.expression.upper()} ")
    assert r.status_code == 201
    deja = r.json()["deja"]
    assert (deja["expression"], deja["liste"], deja["statut"]) == (e.expression, e.liste, "active")
    assert deja["slug"]
    p = PropositionMot.objects.get()
    assert (p.statut, p.decision) == ("ajoute", "déjà au registre")
    assert not PropositionMot.objects.filter(statut="propose").exists()


def test_mot_reconnu_par_son_motif(listes_ok, client):
    e = Expression.objects.filter(statut=Expression.Statut.ACTIVE).exclude(variantes=[]).first()
    r = _envoyer(client, expression=e.variantes[0])
    assert r.json()["deja"]["expression"] == e.expression


def test_mot_nouveau_non_signale(listes_ok, client):
    r = _envoyer(client, expression="mot jamais vu")
    assert r.status_code == 201 and "deja" not in r.json()
    assert PropositionMot.objects.get().statut == "propose"


def test_statut_du_porteur_garde_a_l_import(listes_ok, fichiers):
    """Un statut choisi dans l'administration n'est jamais remplacé par l'import (porteur, 07/12/2026)."""
    from listes.importation import marquer_propositions

    p = PropositionMot.objects.create(
        expression="Khmer Vert", liste="famille militants écologistes", statut="refuse", decision="non"
    )
    assert marquer_propositions(fichiers / "registre.json") == 0
    p.refresh_from_db()
    assert (p.statut, p.decision) == ("refuse", "non")


def test_actions_de_l_administration(listes_ok, admin_client):
    from django.urls import reverse

    a = PropositionMot.objects.create(expression="mot a", liste="famille migrations")
    b = PropositionMot.objects.create(expression="mot b", liste="famille migrations")
    url = reverse("admin:listes_propositionmot_changelist")
    assert admin_client.get(url).status_code == 200
    admin_client.post(url, {"action": "marquer_ajoutees", "_selected_action": [a.pk]})
    admin_client.post(url, {"action": "marquer_refusees", "_selected_action": [b.pk]})
    a.refresh_from_db(), b.refresh_from_db()
    assert (a.statut, b.statut) == ("ajoute", "refuse")
    admin_client.post(url, {"action": "remettre_proposees", "_selected_action": [a.pk]})
    a.refresh_from_db()
    assert (a.statut, a.decision) == ("propose", "")
    fiche = admin_client.get(reverse("admin:listes_propositionmot_change", args=[b.pk]))
    assert fiche.status_code == 200 and b"mot b" in fiche.content


def test_propositions_traitees_supprimees_apres_12_mois(db):
    """O2 (décision du porteur du 14/12/2026) : une proposition traitée est supprimée 12 mois après sa
    réception ; une proposition encore à traiter reste, quel que soit son âge."""
    from django.utils import timezone

    from listes.propositions import purger_propositions

    S = PropositionMot.Statut
    vieux = timezone.now() - dt.timedelta(days=400)
    recent = timezone.now() - dt.timedelta(days=300)
    for statut, recue in [(S.AJOUTE, vieux), (S.REFUSE, vieux), (S.PROPOSE, vieux), (S.REFUSE, recent)]:
        p = PropositionMot.objects.create(expression=f"{statut}-{recue.date()}", liste="l", statut=statut)
        PropositionMot.objects.filter(pk=p.pk).update(recue=recue)  # recue est en auto_now_add
    assert purger_propositions() == 2
    restes = sorted((p.statut, p.recue < recent) for p in PropositionMot.objects.all())
    assert restes == [(S.PROPOSE, True), (S.REFUSE, False)]


@pytest.mark.parametrize(
    "adresse, visiteur, reseau",
    [
        ("203.0.113.7", "203.0.113.7", "203.0.113.0/24"),
        # IPv4 vue à travers IPv6 : comptée comme l'adresse IPv4, sinon chaque visiteur aurait son propre /64
        ("::ffff:203.0.113.7", "203.0.113.7", "203.0.113.0/24"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64", "2001:db8:1::/48"),
        ("pas une adresse", "pas une adresse", None),
    ],
)
def test_cles_du_visiteur(adresse, visiteur, reseau):
    """B3 (audit du 14/12/2026) : visiteur et réseau qui limitent les envois du formulaire."""
    from listes.propositions import _cles

    assert _cles(adresse) == (visiteur, reseau)
