"""Jalon 3 : import des listes de mots (docs/modele_donnees.md, § 7)."""

import datetime as dt
import json

import pytest
from django.core.management import call_command
from django.utils import timezone

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees.models import GroupePolitique, Legislature
from listes.importation import ErreurImport, importer
from listes.models import Classement, Expression, ImportListes, Occurrence, VolumeMensuel

REGISTRE = {
    "fiches": [
        {
            "expression": "gouvernement des juges",
            "liste": "I7 disqualifier les arbitres",
            "variantes": [],
            "motif": "gouvernement des juges",
            "voie": "jeu d'essai",
            "inscription": "2026-11-17",
            "retrospective": True,
            "statut": "active",
            "limites": "",
        },
        {
            "expression": "khmers verts",
            "liste": "I8a hors de la communauté politique",
            "variantes": ["khmer vert"],
            "motif": "khmers? verts?",
            "voie": "lectures",
            "inscription": "2026-11-17",
            "retrospective": True,
            "statut": "active",
            "limites": "",
        },
        {
            "expression": "khmers verts",
            "liste": "famille militants écologistes",
            "variantes": ["khmer vert"],
            "motif": "khmers? verts?",
            "voie": "lectures",
            "inscription": "2026-11-17",
            "retrospective": True,
            "statut": "active",
            "limites": "",
        },
        {
            "expression": "nazi",
            "liste": "I8b régimes autoritaires",
            "variantes": [],
            "motif": "nazi",
            "voie": "lectures",
            "inscription": "2026-11-17",
            "retrospective": True,
            "statut": "retirée",
            "retrait": {"date": "2026-11-19", "raison": "écartée"},
            "limites": "",
        },
        {
            "expression": "wokisme",
            "liste": "hors liste (jeu d'essai)",
            "variantes": [],
            "motif": "wokisme",
            "voie": "jeu d'essai",
            "inscription": "2026-11-16",
            "retrospective": True,
            "statut": "retirée",
            "retrait": {"date": "2026-11-17", "raison": "reportée"},
            "limites": "",
        },
    ]
}


def _occ(uid, listes, expressions, categorie="député", groupe="RN", orateur="M. Untel", jour="2025-03-31"):
    return {
        "id": uid,
        "legislature": "17",
        "jour": jour,
        "seance": uid.rsplit("-", 2)[0],
        "listes": listes,
        "expressions": expressions,
        "forme": expressions[0],
        "orateur": orateur,
        "qualite": "",
        "categorie": categorie,
        "groupe": groupe,
        "interruption": False,
        "extrait": "… " + expressions[0] + " …",
        "position": [2, 2 + len(expressions[0])],
    }


def _cl(uid, classe="emploi"):
    return {
        "id": uid,
        "classe": classe,
        "justification": "j",
        "modele": "claude-haiku-5-5",
        "effort": "medium",
        "consignes": "42466dd3d88a",
    }


@pytest.fixture
def fichiers(db, tmp_path):
    leg = Legislature.objects.create(numero=17, date_debut=dt.date(2024, 7, 18))
    c = Collecte.objects.create(
        source=Source.AN_ACTEURS, url="https://exemple.org", nom_fichier="a", statut="ok"
    )
    brut = EnregistrementBrut.objects.create(
        source=Source.AN_ACTEURS,
        identifiant_source="x",
        empreinte="a" * 64,
        contenu={},
        premiere_collecte=c,
        derniere_collecte=c,
    )
    GroupePolitique.objects.create(
        uid="PO1",
        libelle="Rassemblement national",
        libelle_abrege="RN",
        legislature=leg,
        date_debut=dt.date(2024, 7, 18),
        identifiant_source="PO1",
        enregistrement_brut=brut,
        date_verification=timezone.now(),
    )
    occs = [
        _occ("CRSANR5L17S2025O1N1-1-10", ["I7 disqualifier les arbitres"], ["gouvernement des juges"]),
        _occ(
            "CRSANR5L17S2025O1N1-2-10",
            ["I8a hors de la communauté politique", "famille militants écologistes"],
            ["khmers verts"],
        ),
        _occ("CRSANR5L17S2025O1N2-1-10", ["I8b régimes autoritaires"], ["nazi"]),
        _occ(
            "CRSANR5L17S2025O1N2-2-10",
            ["I7 disqualifier les arbitres"],
            ["gouvernement des juges"],
            categorie="autre orateur",
            groupe=None,
            orateur="Mme Invitée",
        ),
    ]
    (tmp_path / "occurrences.jsonl").write_text("".join(json.dumps(o) + "\n" for o in occs))
    (tmp_path / "classement-v7.jsonl").write_text(
        "".join(
            json.dumps(_cl(o["id"], "mise_a_distance" if o["id"].endswith("N1-1-10") else "emploi")) + "\n"
            for o in occs
        )
    )
    (tmp_path / "mots.json").write_text(
        json.dumps(
            [
                {
                    "legislature": "17",
                    "mois": "2025-03",
                    "mots": 1000,
                    "amendement": 1,
                    "commission": 2,
                    "article": 3,
                }
            ]
        )
    )
    (tmp_path / "registre.json").write_text(json.dumps(REGISTRE))
    (tmp_path / "corrections.csv").write_text(
        'id,classe,motif\nCRSANR5L17S2025O1N1-1-10,emploi,"danger à éviter"\n'
    )
    return tmp_path


def _importer(d, classement="classement-v7.jsonl"):
    return importer(
        d / "occurrences.jsonl",
        d / classement,
        d / "mots.json",
        d / "registre.json",
        d / "corrections.csv",
        "v7",
    )


def test_import_complet(fichiers):
    imp = _importer(fichiers)
    assert imp.occurrences == 3 and set(imp.fichiers) >= {"occurrences.jsonl", "registre.json"}
    assert Expression.objects.count() == 5
    assert Expression.objects.get(expression="nazi").statut == "retiree"
    assert Expression.objects.get(expression="wokisme").statut == "hors_liste"
    # l'occurrence d'I8 b (liste retirée) n'est pas importée
    assert not Occurrence.objects.filter(uid="CRSANR5L17S2025O1N2-1-10").exists()
    # « khmers verts » est rattaché à ses deux listes
    assert Occurrence.objects.get(uid="CRSANR5L17S2025O1N1-2-10").expressions.count() == 2
    assert VolumeMensuel.objects.get().mois == dt.date(2025, 3, 1)


def test_orateur_et_groupe(fichiers):
    _importer(fichiers)
    d = Occurrence.objects.get(uid="CRSANR5L17S2025O1N1-1-10")
    assert d.orateur == "M. Untel" and d.groupe.uid == "PO1"
    autre = Occurrence.objects.get(uid="CRSANR5L17S2025O1N2-2-10")
    assert autre.categorie == "autre" and autre.orateur == "" and autre.groupe is None
    assert d.seance.url_compte_rendu.endswith("/dyn/17/comptes-rendus/seance/CRSANR5L17S2025O1N1")


def test_correction_de_relecture(fichiers):
    _importer(fichiers)
    c = Classement.objects.get(occurrence__uid="CRSANR5L17S2025O1N1-1-10")
    assert c.classe == "emploi" and c.corrige and c.motif_correction == "danger à éviter"
    assert not Classement.objects.get(occurrence__uid="CRSANR5L17S2025O1N1-2-10").corrige


def test_reimport_remplace(fichiers):
    _importer(fichiers)
    _importer(fichiers)
    assert Occurrence.objects.count() == 3 and Expression.objects.count() == 5
    assert ImportListes.objects.count() == 2


def test_classement_incomplet_refuse(fichiers):
    lignes = (fichiers / "classement-v7.jsonl").read_text().splitlines()
    (fichiers / "partiel.jsonl").write_text("\n".join(lignes[:2]) + "\n")
    with pytest.raises(ErreurImport):
        _importer(fichiers, "partiel.jsonl")
    assert Occurrence.objects.count() == 0


def test_commande_fichier_absent(db, tmp_path):
    from django.core.management.base import CommandError

    with pytest.raises(CommandError):
        call_command("importer_listes", str(tmp_path))


def test_sigle_sans_groupe_signale(fichiers):
    # groupe renommé : sigle du référentiel du poste absent de la base du VPS (UDDPLR / UDR, 19/11/2026)
    lignes = [json.loads(x) for x in (fichiers / "occurrences.jsonl").read_text().splitlines()]
    lignes[0]["groupe"] = "UDDPLR"
    (fichiers / "occurrences.jsonl").write_text("".join(json.dumps(o) + "\n" for o in lignes))
    imp = _importer(fichiers)
    assert imp.non_rattaches == {"UDDPLR": 1}
    o = Occurrence.objects.get(uid=lignes[0]["id"])
    assert o.groupe is None and o.groupe_sigle == "UDDPLR"


def test_correction_orpheline_signalee(fichiers):
    # séance révisée par l'Assemblée : l'identifiant corrigé n'existe plus
    with open(fichiers / "corrections.csv", "a") as f:
        f.write('CRSANR5L17S2025O1N9-9-10,emploi,"disparue"\n')
    imp = _importer(fichiers)
    assert imp.corrections_orphelines == ["CRSANR5L17S2025O1N9-9-10"]


def _organe_rn(brut, uid="PO1"):
    brut.contenu = {
        "organe": {
            "uid": uid,
            "codeType": "GP",
            "libelle": "Rassemblement national",
            "libelleAbrev": "RN",
            "legislature": "17",
            "viMoDe": {"dateDebut": "2024-07-18"},
        }
    }
    brut.est_courant = True
    brut.save()


def test_transformation_apres_import_garde_les_groupes(fichiers):
    """Revue de nuit n° 17, M1 : la transformation recrée les groupes, que les occurrences référencent
    (ProtectedError en production les 20 et 21/11/2026). Les liens doivent survivre, par uid."""
    from donnees.transformation import transformer

    _importer(fichiers)
    _organe_rn(GroupePolitique.objects.get().enregistrement_brut)
    ancien = GroupePolitique.objects.get().pk
    rapport = transformer()
    nouveau = GroupePolitique.objects.get(uid="PO1")
    assert nouveau.pk != ancien
    occ = Occurrence.objects.get(uid="CRSANR5L17S2025O1N1-1-10")
    assert occ.groupe == nouveau
    assert rapport.comptes["groupes_rattaches_listes.occurrence.groupe"] == 2
    assert Occurrence.objects.filter(uid="CRSANR5L17S2025O1N2-2-10", groupe=None).exists()
    assert not rapport.alertes or not any("disparu" in a for a in rapport.alertes)


def test_transformation_retire_le_lien_d_un_groupe_disparu(fichiers):
    from donnees.transformation import transformer

    _importer(fichiers)
    _organe_rn(GroupePolitique.objects.get().enregistrement_brut, uid="PO2")
    rapport = transformer()
    assert not Occurrence.objects.filter(groupe__isnull=False).exists()
    assert any("2 listes.occurrence.groupe dont le groupe a disparu" in a for a in rapport.alertes)
