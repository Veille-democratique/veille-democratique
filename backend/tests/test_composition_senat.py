"""Composition du Sénat (23/11/2026) : base des sénateurs (export_sens.zip, dump PostgreSQL), groupes,
libellés datés, appartenances coupées aux mandats de sénateur, API sans couleur ni ordre d'hémicycle."""

import zipfile

import pytest

from collecte.models import Collecte, Source

N = "\\N"


def _copy(table, colonnes, lignes):
    corps = "".join("\t".join(x) + "\n" for x in lignes)
    return f"COPY {table} ({', '.join(colonnes)}) FROM stdin;\n{corps}\\.\n\n"


def _dump(tmp_path):
    sen = ["senmat", "quacod", "sennomuse", "senprenomuse", "sendatnai", "senema", "sennomusecap"]
    grppol = ["grppolcod", "grppoldatcre", "grppoldatfin", "grppolliccou", "grppollilcou"]
    lib = ["grppolcod", "libgrppoldatdeb", "libgrppoldatfin", "evelic", "evelib", "evelil"]
    mem = ["memgrppolid", "grppolcod", "typapppolcod", "memgrppoldatdeb", "memgrppoldatfin", "senmat"]
    elu = ["eluid", "eludatdeb", "eludatfin", "typmancod", "senmat"]
    texte = (
        "-- dump\n"
        + _copy(
            "sen",
            sen,
            [
                ["1A", "Mme", "Dupont", "Anne", "1960-01-01 00:00:00", "a@senat.fr", "DUPONT"],
                ["2B", "M.", "Martin", "Paul", "1950-01-01 00:00:00", "p@senat.fr", "MARTIN"],
                ["3C", "M.", "Ancien", "Luc", "1940-01-01 00:00:00", N, "ANCIEN"],
            ],
        )
        + _copy(
            "grppol",
            grppol,
            [
                ["SOC", "2015-06-11 00:00:00", N, "SER", "Groupe SER"],
                ["NI", "1899-12-31 00:00:00", N, "NI", "Non-inscrits"],
            ],
        )
        + _copy(
            "libgrppol",
            lib,
            [
                [
                    "SOC",
                    "2015-07-09 00:00:00",
                    "2020-10-04 00:00:00",
                    "SOCR",
                    "Groupe SOCR",
                    "Groupe socialiste",
                ],
                ["SOC", "2020-10-05 00:00:00", N, "SER", "Groupe SER", "Groupe SER long"],
            ],
        )
        + _copy(
            "memgrppol",
            mem,
            [
                # appartenance sans date de début, qui dure au-delà du mandat (fin 2020-10-01)
                ["10", "SOC", "N", N, N, "1A"],
                ["11", "NI", "A", "2017-10-02 00:00:00", N, "2B"],
                ["12", "SOC", "N", N, "2009-12-31 00:00:00", "3C"],  # finie avant 2010 : non gardée
            ],
        )
        + _copy(
            "elusen",
            elu,
            [
                ["1", "2014-10-01 00:00:00", "2020-09-30 00:00:00", "SENAT", "1A"],
                ["2", "2017-10-02 00:00:00", N, N, "2B"],  # type vide (mandats récents)
            ],
        )
    )
    chemin = tmp_path / "export_sens.zip"
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("export_sens.sql", texte)
    return chemin


def test_extraction_sans_donnees_personnelles_inutiles(tmp_path):
    from collecte.extraction import objets_senateurs

    objets = dict(objets_senateurs(_dump(tmp_path)))
    assert set(objets) == {"groupe-SOC", "groupe-NI", "senateur-1A", "senateur-2B"}
    a = objets["senateur-1A"]
    assert a["nom"] == "Dupont" and a["mandats"] == [{"debut": "2014-10-01", "fin": "2020-09-30"}]
    assert "sendatnai" not in str(a) and "@" not in str(a)  # ni date de naissance ni courriel
    assert [x["abrege"] for x in objets["groupe-SOC"]["libelles"]] == ["SOCR", "SER"]
    assert objets["senateur-2B"]["mandats"][0]["fin"] is None


@pytest.fixture
def senat(db, tmp_path):
    from collecte.enregistrement import enregistrer
    from collecte.extraction import objets_senateurs
    from donnees.transformation import Transformation

    c = Collecte.objects.create(
        source=Source.SENAT_SENATEURS, url="u", nom_fichier="export_sens.zip", statut="ok"
    )
    fiches = {"1A": "https://www.senat.fr/senateur/dupont_anne00001a.html"}
    enregistrer(c, objets_senateurs(_dump(tmp_path), fiches))
    t = Transformation()
    t.composition_senat()
    return t


def test_appartenances_coupees_au_mandat(senat):
    from donnees.models import AppartenanceGroupeSenat

    a = AppartenanceGroupeSenat.objects.get(senateur__matricule="1A")
    assert str(a.date_debut) == "2014-10-01" and str(a.date_fin) == "2020-09-30"
    assert AppartenanceGroupeSenat.objects.get(senateur__matricule="2B").qualite == "apparente"


def test_api_composition_et_senateurs(senat, client):
    r = client.get("/api/senat/composition?date=2019-03-01").json()
    assert [(g["abrege"], g["effectif"]) for g in r] == [("SOCR", 1), ("NI", 1)]  # non-inscrits en dernier
    assert r[1]["apparentes"] == 1 and "couleur" not in r[0]
    # après la fin du mandat, l'appartenance sans date de fin ne compte plus
    assert [g["code"] for g in client.get("/api/senat/composition?date=2021-01-01").json()] == ["NI"]
    s = client.get("/api/senateurs?date=2019-03-01&groupe=SOC").json()
    assert [(x["prenom"], x["nom"]) for x in s] == [("Anne", "Dupont")]
    assert s[0]["url"] == "https://www.senat.fr/senateur/dupont_anne00001a.html"
    # sénateur absent des listes du Sénat : pas de lien
    assert client.get("/api/senateurs?date=2019-03-01&groupe=NI").json()[0]["url"] == ""


def test_adresses_des_fiches_lues_dans_les_listes():
    from collecte.extraction import fiches_senateurs

    html = '<a href="/senateur/de_la_provote_sonia19735d.html">x</a> <a href="/senateurs/senatl.html">y</a>'
    assert fiches_senateurs(html) == {
        "19735D": "https://www.senat.fr/senateur/de_la_provote_sonia19735d.html"
    }


@pytest.mark.django_db
def test_base_illisible_en_echec(tmp_path, monkeypatch):
    """Moins de 300 sénateurs lus : format changé, collecte en échec et non « OK » muette."""
    from collecte import service

    chemin = _dump(tmp_path)

    def telecharger(source, url):
        return Collecte.objects.create(
            source=source, url=url, nom_fichier=chemin.name, statut="ok", md5_calcule="x"
        ), chemin

    monkeypatch.setattr(service, "telecharger", telecharger)
    monkeypatch.setattr(service, "LISTES_SENATEURS", [])
    c = service.collecter_senateurs()
    c.refresh_from_db()
    assert c.statut == Collecte.Statut.ECHEC and "moins de 300" in c.message and "sénateurs lus" in c.message
