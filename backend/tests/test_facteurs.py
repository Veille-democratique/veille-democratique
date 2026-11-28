"""Facteurs confondants de H : taux de saisine, volume législatif, activité QPC (définitions, § 1)."""

import datetime as dt

from indicateurs import facteurs

D = dt.date


def _periodes(jour):
    return [("legislature", "14" if jour < D(2017, 6, 21) else "15")]


def test_saisine_volume_et_qpc():
    lois = {
        "a": (D(2013, 1, 1), "ordinaire"),
        "b": (D(2014, 1, 1), "ordinaire"),
        "c": (D(2015, 1, 1), "ordinaire"),
        "o": (D(2015, 2, 1), "organique"),
        "dc:2013-1": (D(2013, 5, 1), "ordinaire"),  # censurée en totalité, jamais promulguée
        "ancienne": (D(2005, 1, 1), "ordinaire"),
        "x": (D(2018, 1, 1), "ordinaire"),
    }
    deferees = {"a", "o", "dc:2013-1", "ancienne"}
    qpc = [D(2012, 1, 1), D(2016, 1, 1), D(2018, 1, 1), D(2009, 1, 1)]
    r = {(x["periode"], x["ventilation"]): x for x in facteurs.resultats(lois, deferees, qpc, _periodes)}
    assert r[("14", "lois")]["numerateur"] == 5  # loi ancienne hors champ
    assert r[("14", "lois_organiques")]["numerateur"] == 1
    assert r[("14", "lois_organiques_deferees")]["numerateur"] == 1
    saisine = r[("14", "taux_saisine")]
    assert (saisine["numerateur"], saisine["denominateur"]) == (2, 4)  # organique à part
    assert saisine["bornes"][0] < 0.5 < saisine["bornes"][1]
    assert r[("14", "decisions_qpc")]["numerateur"] == 2  # 2009 hors champ
    assert r[("15", "taux_saisine")]["numerateur"] == 0
    assert r[("15", "decisions_qpc")]["numerateur"] == 1


def test_loi_organique_numerotee_comme_la_loi_ordinaire_dans_constit():
    """2010-619 DC et 2011-626 DC : CONSTIT donne le numéro de la loi ordinaire du même jour (14/11/2026)."""
    from donnees.models import Loi
    from donnees.transformation import Transformation

    t = object.__new__(Transformation)
    jour = D(2010, 12, 7)
    titre = "du 7 décembre 2010 relative au Département de Mayotte"
    ordinaire = Loi(
        numero="2010-1487", date_promulgation=jour, nature="ordinaire", titre=f"LOI n° 2010-1487 {titre}"
    )
    organique = Loi(
        numero="2010-1486",
        date_promulgation=jour,
        nature="organique",
        titre=f"LOI organique n° 2010-1486 {titre}",
    )
    t.lois_par_numero = {lo.numero: lo for lo in (ordinaire, organique)}
    assert t._organique_homonyme(ordinaire, "Loi organique relative au Département de Mayotte") is organique
    assert t._organique_homonyme(ordinaire, "Loi relative au Département de Mayotte") is None
    assert t._organique_homonyme(organique, "Loi organique relative au Département de Mayotte") is None


def test_saisine_sans_examen():
    """Saisine irrecevable ou Conseil incompétent : la loi n'est ni déférée ni examinée (14/11/2026)."""
    import re

    from indicateurs.c3 import SANS_EXAMEN

    for s in ("Irrecevabilité", "Incompétence pour statuer", "se déclare incompétent"):
        assert re.search(SANS_EXAMEN, s, re.I)
    for s in ("Non conformité partielle - réserve", "partiellement conforme", "conforme", "Conformité"):
        assert not re.search(SANS_EXAMEN, s, re.I)
