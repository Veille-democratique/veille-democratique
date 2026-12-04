# ruff: noqa: E501  (jeux de données sur une ligne)
"""G7 (PA) : lois adoptées en procédure accélérée (étude des autres procédures du 04/12/2026)."""

import datetime as dt
from types import SimpleNamespace

from donnees.models import DossierLegislatif, Loi
from indicateurs import procedure_acceleree as pa

LEGS = [SimpleNamespace(numero=n, date_debut=d) for n, d in ((15, dt.date(2017, 6, 21)), (16, dt.date(2022, 6, 22)), (17, dt.date(2024, 7, 18)))]  # fmt: skip


def _loi(nature, jour, acceleree=None, dossier=True):
    d = DossierLegislatif(date_procedure_acceleree=acceleree) if dossier else None
    return Loi(nature=nature, date_promulgation=jour, dossier=d)


def test_classement():
    assert pa.classer(_loi(Loi.Nature.ORDINAIRE, dt.date(2020, 1, 1), dt.date(2019, 5, 1))) == "acceleree"
    assert pa.classer(_loi(Loi.Nature.ORGANIQUE, dt.date(2020, 1, 1))) == "non_acceleree"
    assert pa.classer(_loi(Loi.Nature.ORDINAIRE, dt.date(2020, 1, 1), dossier=False)) == "sans_dossier"
    assert pa.classer(_loi(Loi.Nature.TRAITE, dt.date(2020, 1, 1))) == "ecartees_traites"
    assert (
        pa.classer(_loi(Loi.Nature.FINANCEMENT_SS, dt.date(2020, 1, 1), dt.date(2020, 1, 1)))
        == "ecartees_finances"
    )


def test_resultats_par_legislature():
    lois = [
        _loi(Loi.Nature.ORDINAIRE, dt.date(2023, 3, 1), dt.date(2022, 10, 1)),
        _loi(Loi.Nature.ORDINAIRE, dt.date(2023, 4, 1)),
        _loi(Loi.Nature.ORDINAIRE, dt.date(2023, 5, 1), dossier=False),
        _loi(Loi.Nature.FINANCES, dt.date(2022, 12, 30), dt.date(2022, 9, 26)),
        _loi(Loi.Nature.ORDINAIRE, dt.date(2025, 1, 1), dt.date(2024, 10, 1)),
    ]
    lignes = pa.resultats(lois, LEGS, dt.date(2025, 6, 1))
    r = {(x["periode"], x["ventilation"]): x for x in lignes}
    assert (r[("16", "lois")]["numerateur"], r[("16", "acceleree")]["numerateur"]) == (2, 1)
    assert (r[("16", "part_acceleree")]["numerateur"], r[("16", "part_acceleree")]["denominateur"]) == (1, 2)
    assert r[("16", "sans_dossier")]["numerateur"] == 1 and r[("16", "ecartees_finances")]["numerateur"] == 1
    assert not r[("16", "lois")]["incomplet"] and r[("17", "lois")]["incomplet"]
    assert ("15", "part_acceleree") not in r  # aucune loi retenue : pas de part
    # drill-down par année parlementaire (04/12/2026) : la loi du 30/12/2022 est de 2022-2023
    assert (
        r[("16/2022-2023", "lois")]["numerateur"],
        r[("16/2022-2023", "ecartees_finances")]["numerateur"],
    ) == (2, 1)
    assert r[("16/2022-2023", "lois")]["periode_type"] == "legislature_annee"
    assert r[("17/2024-2025", "lois")]["incomplet"] and not r[("16/2022-2023", "lois")]["incomplet"]
