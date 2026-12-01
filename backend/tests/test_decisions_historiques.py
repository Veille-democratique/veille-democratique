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
