# ruff: noqa: E501
"""Décisions DC antérieures à la 12e législature (phase E, fiche 7 de docs/synthese/sources.md) : bornes des
législatures 1 à 11, table à part, reprises de la DILA."""

import datetime as dt

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.decisions_historiques import DEBUTS_LEGISLATURES, legislature
from donnees.models import (
    DecisionCC,
    DecisionHistoriqueCC,
    EngagementHistorique,
    Legislature,
    MotionHistorique,
)
from donnees.transformation import Transformation


def test_bornes_des_legislatures():
    assert legislature(dt.date(1958, 12, 8)) is None
    assert legislature(dt.date(1959, 1, 15)) == 1
    assert legislature(dt.date(1968, 7, 10)) == 3  # entre deux législatures : la sortante
    assert legislature(dt.date(1968, 7, 11)) == 4
    assert legislature(dt.date(2001, 12, 1)) == 11
    assert sorted(DEBUTS_LEGISLATURES) == list(range(1, 12))
    assert list(DEBUTS_LEGISLATURES.values()) == sorted(DEBUTS_LEGISLATURES.values())


def test_bornes_d_accord_avec_l_historique_du_49_3(db):
    """Contrôle sur les données locales quand elles sont chargées : chaque 49.3 et chaque motion des
    législatures 1 à 11 tombe dans la législature lue dans les pages de l'Assemblée."""
    for date, leg in [
        *EngagementHistorique.objects.filter(legislature__lte=11).values_list("date", "legislature"),
        *MotionHistorique.objects.filter(legislature__lte=11).values_list("date_depot", "legislature"),
    ]:
        assert legislature(date) == leg, date


def _xml(ident, numero, jour, solution, nq="DC04", loi='num="78-49" date="1978-01-19"', ecli=None):
    return (
        f"<TEXTE_JURI_CONSTIT><META><META_COMMUN><ID>{ident}</ID><NATURE>DC</NATURE></META_COMMUN>"
        f"<META_SPEC><META_JURI><TITRE>Loi exemple</TITRE><NUMERO>{numero}</NUMERO><DATE_DEC>{jour}</DATE_DEC>"
        f"<SOLUTION>{solution}</SOLUTION><ECLI>{ecli or 'ECLI:FR:CC:' + ident}</ECLI>"
        f"<NATURE_QUALIFIEE>{nq}</NATURE_QUALIFIEE><URL_CC>https://exemple.org/{numero}</URL_CC>"
        f"</META_JURI><LIENS><LOI_DEF {loi}/></LIENS></META_SPEC></META>"
        f"<TEXTE><BLOC_TEXTUEL><CONTENU><p>Texte</p></CONTENU></BLOC_TEXTUEL></TEXTE></TEXTE_JURI_CONSTIT>"
    )


def test_transformation_table_a_part(db):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    for ident, numero, jour, solution, nq, loi in [
        ("CONSTEXT000017665748", "77-82", "1977-07-20", "Rejet", "DC04", 'num="" date=""'),
        # reprise de la DILA : réserve ajoutée, la reprise (plus grand identifiant) est gardée
        ("CONSTEXT000017667929", "98-405", "1998-12-29", "Non conformité partielle", "DC04", 'num="98-1266" date="1998-12-30"'),
        ("CONSTEXT000052372177", "98-405", "1998-12-29", "Non conformité partielle - réserve", "DC04", 'num="98-1266" date="1998-12-30"'),
        ("CONSTEXT000017668000", "2002-460", "2002-06-18", "Conformité", "DC02", 'num="" date=""'),
        ("CONSTEXT000017668100", "2002-461", "2002-08-29", "Non conformité partielle", "DC04", 'num="2002-1094" date="2002-09-09"'),
    ]:  # fmt: skip
        EnregistrementBrut.objects.create(
            source=Source.CONSTIT,
            identifiant_source=ident,
            empreinte=ident[-12:].rjust(64, "0"),
            contenu={"xml": _xml(ident, numero, jour, solution, nq, loi)},
            premiere_collecte=c,
            derniere_collecte=c,
        )
    Legislature.objects.create(numero=12, date_debut=dt.date(2002, 6, 19))
    t = Transformation()
    t.legs = {lg.numero: lg for lg in Legislature.objects.all()}
    t.lois_par_numero = {}
    t.decisions()
    # depuis la 12e : DecisionCC, comme avant ; avant : table à part, que les indicateurs C ne lisent pas
    assert list(DecisionCC.objects.values_list("numero", flat=True)) == ["2002-461"]
    h = {d.numero: d for d in DecisionHistoriqueCC.objects.all()}
    assert sorted(h) == ["2002-460", "77-82", "98-405"]
    assert h["98-405"].identifiant_source == "CONSTEXT000052372177" and h["98-405"].reserves
    assert h["98-405"].issue_principale == DecisionCC.Issue.NC_PARTIELLE
    assert (h["98-405"].loi_numero, h["98-405"].loi_date) == ("98-1266", dt.date(1998, 12, 30))
    assert (h["98-405"].legislature, h["2002-460"].legislature, h["77-82"].legislature) == (11, 11, 5)
    assert h["77-82"].issue_principale == DecisionCC.Issue.AUTRE and h["77-82"].annexe == "rejet"
    assert (h["2002-460"].nature_qualifiee, h["2002-460"].loi_numero, h["2002-460"].loi_date) == (
        "DC02",
        "",
        None,
    )
    assert t.rapport.comptes["decisions_dc_avant_12e_legislature"] == 3
    assert t.rapport.comptes["decisions_dc_avant_12e_reprises"] == 1
    assert "decisions_hors_legislatures_connues" not in t.rapport.comptes


# ---------- indicateur HC (règle de indicateurs/censures_dc.py) ----------


def _d(jour, leg, nature="DC04", issue=""):
    return {
        "date": dt.date.fromisoformat(jour), "legislature": leg, "nature": nature,
        "censure": issue in ("nc_partielle", "nc_totale"), "totale": issue == "nc_totale",
    }  # fmt: skip


def test_hc_regle():
    from indicateurs.censures_dc import resultats

    decisions = [
        _d("1975-01-10", 5, issue="nc_partielle"),
        _d("1975-02-10", 5),
        _d("1975-03-10", 5, "DC03", "nc_partielle"),  # organique : à part
        _d("1979-01-10", 6, issue="nc_totale"),  # jamais promulguée : comptée parmi les promulguées
    ]
    promulguees = [
        {"date": dt.date(1977, 6, 1), "legislature": 5},
        {"date": dt.date(1979, 2, 1), "legislature": 6},
    ]
    r = {
        (x["periode_type"], x["periode"], x["ventilation"]): x
        for x in resultats(decisions, promulguees, dt.date(2026, 12, 1))
    }
    leg5 = {
        v: r[("legislature", "5", v)]["numerateur"]
        for v in (
            "decisions_lois_ordinaires",
            "censures_lois_ordinaires",
            "decisions_lois_organiques",
            "censures_lois_organiques",
        )
    }
    assert leg5 == {
        "decisions_lois_ordinaires": 2,
        "censures_lois_ordinaires": 1,
        "decisions_lois_organiques": 1,
        "censures_lois_organiques": 1,
    }
    assert (r[("legislature", "5", "part_censure_ordinaires")]["denominateur"]) == 2
    # avant la 6e législature et l'année 1978-1979 : pas de part des lois promulguées
    assert ("legislature", "5", "part_promulguees_censurees") not in r
    assert ("annee_parlementaire", "1976-1977", "lois_ordinaires_promulguees") not in r
    p6 = r[("legislature", "6", "part_promulguees_censurees")]
    assert (p6["numerateur"], p6["denominateur"]) == (1, 2)
    assert r[("legislature", "6", "decisions_lois_ordinaires")]["incomplet"]  # dernière législature
    assert not r[("legislature", "5", "decisions_lois_ordinaires")]["incomplet"]


def test_hc_api_depuis_1959(db, client):
    c = Collecte.objects.create(
        source=Source.CONSTIT, url="https://exemple.org/c", nom_fichier="c", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.CONSTIT,
        identifiant_source="x",
        empreinte="0" * 64,
        contenu={},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    trace = {"enregistrement_brut": brut, "date_verification": c.date_collecte, "url_source": ""}
    for i, (numero, jour, nq, issue, annexe) in enumerate([
        ("85-204", "1986-01-16", "DC04", "nc_partielle", ""),
        ("86-1", "1986-02-01", "DC02", "conformite", ""),  # règlement : hors liste
        ("86-2", "1986-03-01", "DC04", "autre", "rejet"),  # annexe : hors liste
        ("97-1", "1997-01-10", "DC03", "conformite", ""),
    ]):  # fmt: skip
        DecisionHistoriqueCC.objects.create(
            identifiant_source=f"C{i}", ecli=f"E{i}", numero=numero, nature_qualifiee=nq, date=dt.date.fromisoformat(jour),
            legislature=legislature(dt.date.fromisoformat(jour)), solution_brute="x", issue_principale=issue, annexe=annexe,
            loi_numero="86-76" if i == 0 else "", url_cc=f"https://exemple.org/{numero}", **trace,
        )  # fmt: skip
    tout = client.get("/api/conseil-constitutionnel/depuis-1959").json()
    assert [x["numero"] for x in tout] == ["97-1", "85-204"]
    assert tout[1]["censure"] and tout[1]["loi_numero"] == "86-76" and tout[1]["legislature"] == 7
    assert [
        x["numero"] for x in client.get("/api/conseil-constitutionnel/depuis-1959?censure=false").json()
    ] == ["97-1"]
    assert [
        x["numero"] for x in client.get("/api/conseil-constitutionnel/depuis-1959?annee=1985-1986").json()
    ] == ["85-204"]
    assert (
        client.get("/api/conseil-constitutionnel/depuis-1959?nature=loi organique").json()[0]["numero"]
        == "97-1"
    )


def test_hc_lois_de_traites_de_la_liste_du_senat():
    """Épreuve du 02/12/2026 : titres courts de la liste du Sénat ; nature de l'Assemblée quand elle connaît la loi."""
    from indicateurs.censures_dc import est_traite

    assert est_traite("projet de loi Accords France-Turkménistan et France-États-Unis", None)
    assert est_traite("projet de loi Convention fiscale France - République tchèque", None)
    assert est_traite("projet de loi approbation de l'avenant à la convention du 29 janvier 1951", None)
    assert est_traite("projet de loi autorisant la ratification du traité", None)
    assert not est_traite("proposition de loi autorisant l'accord local de représentation des communes", None)
    assert not est_traite("projet de loi relatif à la protection de l'environnement en Antarctique", None)
    # l'Assemblée l'emporte sur le titre, dans les deux sens
    assert est_traite("projet de loi Traitement automatisé des données à caractère personnel", "traite")
    assert not est_traite("projet de loi Convention citoyenne", "ordinaire")
