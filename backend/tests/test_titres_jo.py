# ruff: noqa: E501
"""Titres du Journal officiel qui portent un mot du registre des listes (étude du 06/12/2026,
docs/jalon3/titres-journal-officiel.md) : filtre de collecte, relecture versionnée et transformation."""

import csv
import datetime as dt
from pathlib import Path

import pytest
from django.conf import settings

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import titres_jo as t
from donnees.models import TitreJournalOfficiel
from donnees.transformation import Transformation

DOSSIER = Path(settings.RACINE_DEPOT) / "docs/jalon3"
MOTIFS = t.motifs(DOSSIER / "registre.json")


def _version(titre, ident="JORFTEXT000000615568", nature="LOI", publi="2007-03-07", num="2007-297"):
    return (
        f"<TEXTE_VERSION><META><META_COMMUN><ID>{ident}</ID><NATURE>{nature}</NATURE></META_COMMUN><META_SPEC>"
        f"<META_TEXTE_CHRONICLE><NUM>{num}</NUM><DATE_TEXTE>2007-03-05</DATE_TEXTE><DATE_PUBLI>{publi}</DATE_PUBLI>"
        f"</META_TEXTE_CHRONICLE><META_TEXTE_VERSION><TITREFULL>{titre}</TITREFULL></META_TEXTE_VERSION></META_SPEC>"
        f"</META></TEXTE_VERSION>"
    )


LOI_2007 = "LOI n° 2007-297 du 5 mars 2007 relative à la prévention de la délinquance (1)"


def test_mots_regles_des_debats():
    # casse ignorée, motif précédé de \b, ordre du registre
    assert t.mots("DÉCRET RELATIF À LA VIDÉOPROTECTION", MOTIFS) == [
        {"liste": "famille surveillance de l'espace public", "expression": "vidéoprotection"}
    ]
    assert t.mots("Arrêté fixant les tarifs des transports", MOTIFS) == []
    assert [m["expression"] for m in t.mots(LOI_2007, MOTIFS)] == ["délinquance"]


def test_filtre_versions():
    assert t.garder_version(_version(LOI_2007), MOTIFS)
    # avant 1990, sans mot, date non renseignée, article et non texte : écartés
    assert not t.garder_version(_version(LOI_2007, publi="1989-12-31"), MOTIFS)
    assert not t.garder_version(_version("Loi relative aux transports"), MOTIFS)
    assert not t.garder_version(_version(LOI_2007, publi="2999-01-01"), MOTIFS)
    assert not t.garder_version(_version(LOI_2007, ident="JORFARTI000000001"), MOTIFS)


def test_lire_version():
    v = t.lire_version(_version("Décret relatif à la vid&#233;oprotection  et   aux caméras"))
    assert v["titre"] == "Décret relatif à la vidéoprotection et aux caméras"
    assert (v["nature"], v["numero"]) == ("LOI", "2007-297")
    assert (v["date"], v["date_publication"]) == (dt.date(2007, 3, 5), dt.date(2007, 3, 7))


def test_relecture_versionnee_propre():
    """Chaque ligne a une classe connue ; tout hors sujet dit pourquoi ; un texte n'y figure qu'une fois."""
    with open(DOSSIER / "titres-jo-relecture.csv", newline="", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    assert len({x["id"] for x in lignes}) == len(lignes)
    assert all(x["classe"] in t.CLASSES for x in lignes)
    assert all(x["raison"] for x in lignes if x["classe"] != "emploi")
    # chaque titre relu porte bien un mot du registre (sinon la relecture ne correspond plus aux motifs)
    assert all(t.mots(x["titre"], MOTIFS) for x in lignes)
    assert len(t.lire_relecture(DOSSIER / "titres-jo-relecture.csv")) == len(lignes)


def test_classe():
    relecture = {"JORFTEXT1": ("emploi", "")}
    assert t.classe("JORFTEXT1", "x", relecture) == ("emploi", "")
    assert t.classe("JORFTEXT2", "Arrêté relatif à la vidéosurveillance (rectificatif)", relecture) == (
        "hors sujet",
        "rectificatif",
    )
    assert t.classe("JORFTEXT3", "Décret relatif à la vidéoprotection", relecture) == ("à relire", "")


def test_relecture_classe_inconnue(tmp_path):
    f = tmp_path / "r.csv"
    f.write_text(
        "id,date_publication,classe,raison,titre\nJORFTEXT1,2020-01-01,peut-être,,x\n", encoding="utf-8"
    )
    with pytest.raises(ValueError):
        t.lire_relecture(f)


@pytest.fixture
def bruts(db):
    c = Collecte.objects.create(source=Source.JORF_TITRES, url="https://x", nom_fichier="x", statut="ok")

    def creer(ident, xml):
        return EnregistrementBrut.objects.create(
            source=Source.JORF_TITRES, identifiant_source=ident, empreinte=ident.ljust(64, "0")[:64],
            contenu={"xml": xml}, premiere_collecte=c, derniere_collecte=c,
        )  # fmt: skip

    return creer


def test_transformation(bruts):
    # emploi relu, hors sujet relu, pas encore relu
    bruts("JORFTEXT000000615568", _version(LOI_2007))
    vichy = "Arrêté du 20 février 1990 accordant à la Société commerciale d'eaux minérales du bassin de Vichy l'autorisation d'embouteiller une eau minérale"
    bruts(
        "JORFTEXT000000351273",
        _version(vichy, ident="JORFTEXT000000351273", nature="ARRETE", publi="1990-04-28"),
    )
    nouveau = "Décret n° 2027-1 du 2 janvier 2027 relatif à la vidéoprotection"
    bruts("JORFTEXT999", _version(nouveau, ident="JORFTEXT999", nature="DECRET", publi="2027-01-03"))
    tr = Transformation()
    tr.titres_journal_officiel()
    assert TitreJournalOfficiel.objects.count() == 3
    loi = TitreJournalOfficiel.objects.get(identifiant_source="JORFTEXT000000615568")
    assert (loi.classe, loi.publie, loi.nature) == ("emploi", True, "LOI")
    assert loi.mots == [{"liste": "famille insécurité", "expression": "délinquance"}]
    assert loi.url_source == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000615568"
    v = TitreJournalOfficiel.objects.get(identifiant_source="JORFTEXT000000351273")
    assert (v.classe, v.raison, v.publie) == ("hors sujet", "Vichy : ville ou établissement", False)
    n = TitreJournalOfficiel.objects.get(identifiant_source="JORFTEXT999")
    assert (n.classe, n.publie) == ("à relire", False)
    assert tr.rapport.comptes["titres_journal_officiel_publies"] == 1
    assert tr.rapport.comptes["titres_journal_officiel_a_relire"] == 1


def test_api_titres(client, bruts):
    assert (
        client.get("/api/journal-officiel/titres").status_code == 503
    )  # rien collecté : pas une page à zéro
    bruts("JORFTEXT000000615568", _version(LOI_2007))
    vichy = "Arrêté du 20 février 1990 relatif à une eau minérale du bassin de Vichy"
    bruts("JORFTEXT000000351273", _version(vichy, ident="JORFTEXT000000351273", publi="1990-04-28"))
    nouveau = "Décret n° 2027-1 du 2 janvier 2027 relatif à la vidéoprotection"
    bruts("JORFTEXT999", _version(nouveau, ident="JORFTEXT999", nature="DECRET", publi="2027-01-03"))
    Transformation().titres_journal_officiel()
    r = client.get("/api/journal-officiel/titres").json()
    assert [x["numero"] for x in r["textes"]] == ["2007-297"]  # seul l'emploi relu est publié
    assert r["textes"][0]["mots"] == [
        {"liste": "famille insécurité", "expression": "délinquance", "slug": "delinquance"}
    ]
    assert r["textes"][0]["url"] == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000615568"
    assert r["ecartes"] == [{"classe": "hors sujet", "raison": "Vichy : ville ou établissement", "nombre": 1}]
    assert [x["identifiant"] for x in r["a_relire"]] == ["JORFTEXT999"]
