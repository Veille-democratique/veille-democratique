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


def test_api_procedure_acceleree(client, db):
    """B3 (audit du 14/12/2026) : liste des lois de l'indicateur, de la plus récente à la plus ancienne, avec
    les filtres par législature et par année parlementaire ; les lois antérieures à la 15e sont hors liste."""
    from django.utils import timezone

    from collecte.models import Collecte, EnregistrementBrut, Source
    from donnees.models import Legislature

    c = Collecte.objects.create(source=Source.AN_DOSSIERS, url="https://x", nom_fichier="x", statut="ok")
    brut = EnregistrementBrut.objects.create(
        source=Source.AN_DOSSIERS, identifiant_source="x", empreinte="0" * 64, contenu={},
        premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip
    t = {"enregistrement_brut": brut, "date_verification": timezone.now(), "url_source": "https://an/x"}
    legs = {lg.numero: Legislature.objects.create(numero=lg.numero, date_debut=lg.date_debut) for lg in LEGS}
    Legislature.objects.create(numero=14, date_debut=dt.date(2012, 6, 20))
    dossier = DossierLegislatif.objects.create(
        uid="D1", titre="d", procedure_code="1", procedure_libelle="p", legislature=legs[16],
        date_procedure_acceleree=dt.date(2022, 10, 1), identifiant_source="D1", **t,
    )  # fmt: skip
    for numero, jour, nature, d in (
        ("2023-1", dt.date(2023, 3, 1), Loi.Nature.ORDINAIRE, dossier),
        ("2023-2", dt.date(2023, 12, 29), Loi.Nature.FINANCES, None),
        ("2025-1", dt.date(2025, 1, 1), Loi.Nature.ORGANIQUE, None),
        ("2016-1", dt.date(2016, 1, 1), Loi.Nature.ORDINAIRE, None),  # 14e législature
    ):
        Loi.objects.create(numero=numero, date_promulgation=jour, titre=numero, nature=nature, dossier=d,
                           identifiant_source=numero, **t)  # fmt: skip
    r = client.get("/api/procedure-acceleree").json()
    assert [(x["numero"], x["legislature"], x["categorie"]) for x in r] == [
        ("2025-1", 17, "sans_dossier"),
        ("2023-2", 16, "ecartees_finances"),
        ("2023-1", 16, "acceleree"),
    ]
    assert r[2]["date_procedure_acceleree"] == "2022-10-01" and r[2]["dossier_url"] == "https://an/x"
    assert r[2]["annee_parlementaire"] == "2022-2023" and r[1]["annee_parlementaire"] == "2023-2024"
    assert [x["numero"] for x in client.get("/api/procedure-acceleree?legislature=16").json()] == [
        "2023-2",
        "2023-1",
    ]
    assert [x["numero"] for x in client.get("/api/procedure-acceleree?annee=2022-2023").json()] == ["2023-1"]
