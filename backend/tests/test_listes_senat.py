"""Jalon 5 : comptes rendus du Sénat dans les listes de mots (décision du porteur du 22/11/2026 : chiffres
séparés par chambre, jamais additionnés ; Assemblée par défaut)."""

import json

from django.test import Client

from listes import calculs
from listes.models import Occurrence, Seance, VolumeMensuel

from .test_listes import _cl, _importer, _occ, fichiers  # noqa: F401 (fixture)


def _senat(uid, categorie="sénateur", groupe="UC", jour="2025-03-12"):
    o = _occ(uid, ["I7 disqualifier les arbitres"], ["gouvernement des juges"], categorie, groupe, jour=jour)
    o.update(
        chambre="senat",
        legislature=None,
        seance=uid.split("-")[0],
        url=f"https://www.senat.fr/seances/s202503/s20250312/s20250312_mono.html#{uid.split('-')[1]}",
    )
    return o


def _ajouter_senat(d):
    occs = [_senat("SEN20250312-par_5-10"), _senat("SEN20250312-par_9-10", "Gouvernement", None)]
    with open(d / "occurrences.jsonl", "a") as f:
        f.writelines(json.dumps(o) + "\n" for o in occs)
    with open(d / "classement-v7.jsonl", "a") as f:
        f.writelines(json.dumps(_cl(o["id"])) + "\n" for o in occs)
    mots = json.loads((d / "mots.json").read_text())
    mots.append(
        {"chambre": "senat", "mois": "2025-03", "mots": 500, "amendement": 0, "commission": 0, "article": 0}
    )
    (d / "mots.json").write_text(json.dumps(mots))


def test_import_du_senat(fichiers):  # noqa: F811
    _ajouter_senat(fichiers)
    _importer(fichiers)
    s = Seance.objects.get(uid="SEN20250312")
    assert s.chambre == "senat" and s.legislature is None
    assert s.url_compte_rendu.endswith("s20250312_mono.html")  # sans l'ancre
    o = Occurrence.objects.get(uid="SEN20250312-par_5-10")
    assert o.categorie == Occurrence.Categorie.SENATEUR and o.groupe_sigle == "UC" and o.groupe is None
    assert VolumeMensuel.objects.filter(chambre="senat", legislature=None).count() == 1


def test_chambres_jamais_additionnees(fichiers):  # noqa: F811
    _ajouter_senat(fichiers)
    _importer(fichiers)
    an, senat = calculs.l7(), calculs.l7("senat")
    # Assemblée : inchangée par l'ajout du Sénat (une occurrence corrigée en emploi, une d'un autre orateur)
    assert an["emploi"] == 2
    assert {x.seance.chambre for x in calculs.extraits_liste(calculs.L7)} == {"an"}
    assert {x.seance.chambre for x in calculs.extraits_liste(calculs.L7, chambre="senat")} == {"senat"}
    assert senat["emploi"] == 2 and senat["gouvernement"] == 1
    assert [x["legislature"] for x in senat["par_legislature"]] == [None]
    assert [x["annee"] for x in senat["par_annee_orateurs"]] == [2025]
    # sénateur compté parmi les parlementaires de sa chambre
    assert senat["par_annee_orateurs"][0]["orateurs"]["deputes"] == 1
    assert calculs.temoins("senat")[0]["mots"] == 500 and calculs.temoins()[0]["mots"] == 1000


def test_api_par_chambre(fichiers):  # noqa: F811
    _ajouter_senat(fichiers)
    _importer(fichiers)
    c = Client()
    r = c.get("/api/listes/disqualifier-les-arbitres?chambre=senat").json()
    assert r["chambre"] == "senat" and r["emploi"] == 2
    assert c.get("/api/listes/disqualifier-les-arbitres").json()["chambre"] == "an"
    assert c.get("/api/listes/disqualifier-les-arbitres?chambre=parlement").status_code == 404
    occ = c.get("/api/listes/expressions/gouvernement-des-juges/occurrences?chambre=senat").json()
    assert occ["total"] == 2 and {x["groupe"] for x in occ["occurrences"]} == {"UC", ""}


def test_relecture_par_chambre(fichiers, tmp_path):  # noqa: F811
    _ajouter_senat(fichiers)
    _importer(fichiers)
    d = tmp_path / "relecture"
    d.mkdir()
    (d / "relecture.json").write_text(
        json.dumps(
            {
                "listes": {"I7 disqualifier les arbitres": "2026-01-01"},
                "senat": {"I7 disqualifier les arbitres": "2025-01-01"},
            }
        )
    )
    # Assemblée : séance du 31/03/2025, déjà relue ; Sénat : deux occurrences du 12/03/2025 à relire
    assert calculs.relecture(d)["L7"]["a_relire"] == 0
    assert calculs.relecture(d, "senat")["L7"] == {"jusqu_au": "2025-01-01", "a_relire": 2}


def test_groupe_renomme_compte_une_fois(fichiers):  # noqa: F811
    # SOCR devenu SER le 05/10/2020 : un seul groupe dans l'année, comme à l'Assemblée
    occs = [
        _senat("SEN20200915-par_1-10", groupe="SOCR", jour="2020-09-15"),
        _senat("SEN20201110-par_1-10", groupe="SER", jour="2020-11-10"),
    ]
    for o in occs:
        o["listes"], o["expressions"] = ["I8a hors de la communauté politique"], ["khmers verts"]
        o["expression_par_liste"] = {"I8a hors de la communauté politique": "khmers verts"}
    with open(fichiers / "occurrences.jsonl", "a") as f:
        f.writelines(json.dumps(o) + "\n" for o in occs)
    with open(fichiers / "classement-v7.jsonl", "a") as f:
        f.writelines(json.dumps(_cl(o["id"])) + "\n" for o in occs)
    mots = json.loads((fichiers / "mots.json").read_text())
    mots += [
        {"chambre": "senat", "mois": m, "mots": 500, "amendement": 0, "commission": 0, "article": 0}
        for m in ("2020-09", "2020-11")
    ]
    (fichiers / "mots.json").write_text(json.dumps(mots))
    _importer(fichiers)
    annee = [a for a in calculs.l8a("senat")["par_annee"] if a["annee"] == 2020]
    assert annee and annee[0]["emploi"] == 2 and annee[0]["groupes"] == 1


def test_frise_deux_chambres(fichiers):  # noqa: F811
    """Frise d'une expression (06/12/2026) : emplois par année dans chaque chambre, jamais additionnés ;
    premier emploi par chambre, pour les parlementaires et pour le Gouvernement."""
    _ajouter_senat(fichiers)
    _importer(fichiers)
    c = Client()
    f = c.get("/api/listes/expressions/gouvernement-des-juges/frise").json()
    an = calculs.expression("gouvernement-des-juges")["emploi"]
    assert sum(a["assemblee"] for a in f["annees"]) == an
    assert {a["annee"]: a["senat"] for a in f["annees"]}[2025] == 2
    assert f["premier_emploi_senat"]["chambre"] == "senat"
    assert str(f["premier_emploi_senat"]["jour"]) == "2025-03-12"
    g = f["premier_emploi_gouvernement_senat"]
    assert g["categorie"] == "gouvernement" and g["chambre"] == "senat"
    assert f["premier_emploi_gouvernement_assemblee"] is None  # aucun emploi du Gouvernement à l'Assemblée
    assert f["premier_titre_jo"] is None and f["titres_jo"] == 0
    assert c.get("/api/listes/expressions/inconnue/frise").status_code == 404
