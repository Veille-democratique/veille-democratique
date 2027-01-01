"""Collecte : extraction, versionnement et contrôle MD5, sans accès réseau."""

import hashlib
import io
import json
import tarfile
import zipfile

import pytest
import requests

from collecte import telechargement
from collecte.enregistrement import enregistrer
from collecte.extraction import objets_archive_an, objets_archive_dila
from collecte.models import Collecte, EnregistrementBrut, Source

SCRUTIN = {
    "scrutin": {
        "uid": "VTANR5L17V519",
        "ventilationVotes": {
            "organe": {
                "groupes": {
                    "groupe": [
                        {
                            "organeRef": "PO845401",
                            "vote": {"decompteVoix": {"pour": "123"}, "decompteNominatif": {"pours": {}}},
                        }
                    ]
                }
            }
        },
    }
}


@pytest.fixture(autouse=True)
def _sans_site_cc(monkeypatch):
    """`collecter()` inclut le site du Conseil (tables, décisions ; 11 et 12/11/2026) : sans ce garde-fou,
    un test de la collecte complète le lirait réellement. Les tests du site appellent ses fonctions
    directement."""
    from collecte import service

    monkeypatch.setattr(service, "collecter_site_cc", lambda *a, **k: [])
    # Légifrance : testée à part (test_legifrance.py), API simulée
    monkeypatch.setattr(service, "collecter_legifrance", lambda *a, **k: [])
    # pages de l'Assemblée « depuis 1958 » : testées à part (test_historique49.py)
    monkeypatch.setattr(service, "collecter_historique_49", lambda *a, **k: [])
    # HUDOC et HUDOC-EXEC : testés à part (test_cedh_collecte.py), réponses simulées
    monkeypatch.setattr(service, "collecter_cedh", lambda *a, **k: [])


def _zip(tmp_path, fichiers):
    chemin = tmp_path / "a.json.zip"
    with zipfile.ZipFile(chemin, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, json.dumps(contenu))
    return chemin


def _collecte(source=Source.AN_SCRUTINS):
    return Collecte.objects.create(source=source, url="https://x/a.zip", nom_fichier="a.zip", statut="ok")


def test_votes_nominatifs_retires(tmp_path):
    chemin = _zip(tmp_path, {"json/VTANR5L17V519.json": SCRUTIN})
    [(identifiant, contenu)] = list(objets_archive_an(chemin, 17, scrutins=True))
    assert identifiant == "L17/VTANR5L17V519"
    vote = contenu["scrutin"]["ventilationVotes"]["organe"]["groupes"]["groupe"][0]["vote"]
    assert "decompteNominatif" not in vote and vote["decompteVoix"]["pour"] == "123"


def test_archive_dila(tmp_path):
    chemin = tmp_path / "CONSTIT_20261019-211152.tar.gz"
    xml = b"<TEXTE_JURI_CONSTIT><NUMERO>2019-794</NUMERO></TEXTE_JURI_CONSTIT>"
    with tarfile.open(chemin, "w:gz") as t:
        info = tarfile.TarInfo("x/constit/global/CONS/TEXT/CONSTEXT000039795179.xml")
        info.size = len(xml)
        t.addfile(info, io.BytesIO(xml))
    assert list(objets_archive_dila(chemin)) == [("CONSTEXT000039795179", {"xml": xml.decode()})]


@pytest.mark.django_db
def test_versionnement_sur_trois_collectes():
    c1 = _collecte()
    b1 = enregistrer(c1, [("L17/A", {"v": 1}), ("L17/B", {"v": 1})])
    assert (b1.nouveaux, b1.modifies, b1.inchanges) == (2, 0, 0)

    c2 = _collecte()
    b2 = enregistrer(c2, [("L17/A", {"v": 1}), ("L17/B", {"v": 2})])
    assert (b2.nouveaux, b2.modifies, b2.inchanges) == (0, 1, 1)

    a = EnregistrementBrut.objects.get(identifiant_source="L17/A")
    assert a.premiere_collecte == c1 and a.derniere_collecte == c2
    b_courant = EnregistrementBrut.objects.get(identifiant_source="L17/B", est_courant=True)
    assert b_courant.contenu == {"v": 2} and b_courant.remplace.contenu == {"v": 1}

    c3 = _collecte()
    b3 = enregistrer(c3, [("L17/B", {"v": 2})])
    assert (b3.nouveaux, b3.modifies, b3.inchanges) == (0, 0, 1)
    assert EnregistrementBrut.objects.filter(identifiant_source="L17/B").count() == 2


def test_md5_publie_an():
    html = (
        '<a href="/x/Scrutins.json.zip">JSON</a> MD5 <b>d9235adb8e8d598e9c1a82f62e50f817</b>'
        ' <a href="/x/Scrutins.xml.zip">'
    )
    assert telechargement.md5_publie_an(html, "Scrutins.json.zip") == "d9235adb8e8d598e9c1a82f62e50f817"


def _octets_zip(fichiers: dict[str, bytes]) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)
    return tampon.getvalue()


class _ReponseFactice:
    def __init__(self, donnees):
        self.donnees, self.headers = donnees, {"Last-Modified": "Sun, 01 Nov 2026 11:16:29 GMT"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, taille):
        yield self.donnees


@pytest.mark.django_db
@pytest.mark.parametrize("md5_ok", [True, False])
def test_controle_md5(tmp_path, settings, monkeypatch, md5_ok):
    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    donnees = _octets_zip({"a.json": b"{}"})
    monkeypatch.setattr(telechargement.requests, "get", lambda *a, **k: _ReponseFactice(donnees))
    attendu = hashlib.md5(donnees).hexdigest() if md5_ok else "0" * 32
    collecte, chemin = telechargement.telecharger(
        Source.AN_SCRUTINS, "https://x/Scrutins.json.zip", 17, attendu
    )
    assert collecte.statut == ("ok" if md5_ok else "md5_discordant")
    assert (chemin is not None) == md5_ok
    archive = tmp_path / "AN_SCRUTINS" / "L17" / "Scrutins.json.zip"  # sous-dossier par législature
    assert archive.exists() == md5_ok  # une archive non conforme ne remplace jamais la précédente
    assert not list(tmp_path.rglob("*.partiel"))
    assert collecte.last_modified is not None


@pytest.mark.django_db
def test_retour_a_un_contenu_deja_publie():
    """A → B → A (ordre de liste inversé puis rétabli par la source) : trois versions, A redevient courant."""
    for v in ("A", "B", "A"):
        enregistrer(_collecte(), [("L17/X", {"v": v})])
    versions = EnregistrementBrut.objects.filter(identifiant_source="L17/X")
    assert versions.count() == 3
    courant = versions.get(est_courant=True)
    assert courant.contenu == {"v": "A"} and courant.remplace.contenu == {"v": "B"}


@pytest.mark.django_db
def test_objet_en_double_dans_une_archive():
    """Même identifiant deux fois dans une archive : la dernière occurrence l'emporte, sans erreur."""
    bilan = enregistrer(_collecte(), [("L17/Y", {"v": 1}), ("L17/Y", {"v": 2})])
    assert bilan.nouveaux == 1
    assert EnregistrementBrut.objects.get(identifiant_source="L17/Y").contenu == {"v": 2}


@pytest.mark.django_db
def test_fichier_defaillant_sans_bloquer_les_autres(tmp_path, settings, monkeypatch):
    """Archive illisible : collecte en échec avec sa cause, les fichiers suivants sont traités."""
    from collecte import service
    from collecte.sources import FichierAN

    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    reponse = _ReponseFactice(_octets_zip({"json/a.json": b"pas du JSON"}))
    reponse.text = ""  # page du MD5 : aucun MD5 publié
    monkeypatch.setattr(telechargement.requests, "get", lambda *a, **k: reponse)
    fichiers = [
        FichierAN(Source.AN_SCRUTINS, 17, f"https://x/{n}.json.zip", "https://x/page") for n in ("a", "b")
    ]
    monkeypatch.setattr(service, "FICHIERS_AN", fichiers)
    monkeypatch.setattr(service, "FONDS_DILA", {})
    monkeypatch.setattr(service, "FICHIERS_SENAT", [])
    monkeypatch.setattr(service, "BASES_SENATEURS", [])
    resultats = service.collecter()
    assert [c.statut for c in resultats] == ["echec", "echec"]
    assert all(c.message.startswith("intégration impossible : JSONDecodeError") for c in resultats)


@pytest.mark.django_db
def test_en_tete_last_modified_illisible(tmp_path, settings, monkeypatch):
    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    reponse = _ReponseFactice(b"x")
    reponse.headers = {"Last-Modified": "pas une date"}
    monkeypatch.setattr(telechargement.requests, "get", lambda *a, **k: reponse)
    collecte, chemin = telechargement.telecharger(Source.AN_SCRUTINS, "https://x/S.json.zip", 17)
    assert collecte.statut == "echec" and chemin is None
    assert not list(tmp_path.rglob("*.partiel"))


@pytest.mark.django_db
def test_purger_archives(tmp_path, settings):
    import os
    import time

    from django.core.management import call_command

    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    (tmp_path / "DOLE").mkdir()
    ancien, recent = tmp_path / "DOLE" / "DOLE_20260901.tar.gz", tmp_path / "DOLE" / "DOLE_20261101.tar.gz"
    partiel = tmp_path / "DOLE" / "DOLE_20261103.tar.gz.partiel"
    for f, jours in ((ancien, 40), (recent, 3), (partiel, 2)):
        f.write_bytes(b"x")
        os.utime(f, (time.time() - jours * 86400,) * 2)
    # Archive AN inchangée depuis 40 jours, encore la dernière de son fichier : gardée (revue n° 2, M1)
    an = tmp_path / "AN_SCRUTINS" / "L16" / "Scrutins.json.zip"
    an.parent.mkdir(parents=True)
    an.write_bytes(b"x")
    os.utime(an, (time.time() - 40 * 86400,) * 2)
    Collecte.objects.create(
        source=Source.AN_SCRUTINS,
        legislature=16,
        url="u",
        nom_fichier=an.name,
        statut="ok",
        chemin_local=str(an),
    )
    call_command("purger_archives", jours=30)
    assert not ancien.exists() and recent.exists() and not partiel.exists() and an.exists()


@pytest.mark.django_db
def test_verifier_collecte():
    from django.core.management import call_command

    with pytest.raises(SystemExit):  # aucune collecte récente
        call_command("verifier_collecte")
    _collecte()
    call_command("verifier_collecte")  # tout est OK
    Collecte.objects.create(
        source=Source.DOLE, url="https://x/d.tar.gz", nom_fichier="d.tar.gz", statut="echec", message="réseau"
    )
    with pytest.raises(SystemExit):
        call_command("verifier_collecte")


def _collecte_dila(nom, message="intégré : test"):
    return Collecte.objects.create(
        source=Source.DOLE, url=f"https://x/{nom}", nom_fichier=nom, statut="ok", message=message
    )


def test_horodatage_dila():
    from collecte.service import horodatage_dila

    assert horodatage_dila("Freemium_dole_global_20250713-140000.tar.gz") == "20250713-140000"
    assert horodatage_dila("DOLE_20250711-212007.tar.gz") == "20250711-212007"


@pytest.mark.django_db
def test_increments_anterieurs_au_stock_ecartes_a_chaque_collecte(monkeypatch):
    """Correctif du 04/11/2026 : DOLE_20250711 (antérieur au stock du 13/07) ne doit jamais s'appliquer."""
    from collecte import service

    _collecte_dila("Freemium_dole_global_20250713-140000.tar.gz")
    _collecte_dila("DOLE_20250715-205701.tar.gz")
    listes = [
        "Freemium_dole_global_20250713-140000.tar.gz",
        "DOLE_20250711-212007.tar.gz",
        "DOLE_20250713-120000.tar.gz",  # jour du stock, mais 2 h avant lui (revue du 05/11/2026, I2)
        "DOLE_20250713-160000.tar.gz",  # jour du stock, 2 h après lui : à appliquer
        "DOLE_20250715-205701.tar.gz",
        "DOLE_20261103-214151.tar.gz",
    ]
    monkeypatch.setattr(service, "lister_fichiers_dila", lambda url: listes)
    telecharges = []
    monkeypatch.setattr(
        service, "telecharger", lambda source, url: (telecharges.append(url), (_collecte(), None))[1]
    )
    service.collecter_fonds_dila(Source.DOLE)
    assert [u.rsplit("/", 1)[-1] for u in telecharges] == [
        "DOLE_20250713-160000.tar.gz",
        "DOLE_20261103-214151.tar.gz",
    ]


@pytest.mark.django_db
def test_nouveau_stock_integre_quand_la_dila_supprime_les_increments(monkeypatch):
    """09/11/2026 : la DILA publie un stock et supprime tous ses incréments ; le stock est intégré, puis
    seuls les incréments postérieurs s'appliquent."""
    from collecte import service

    _collecte_dila("Freemium_dole_global_20250713-140000.tar.gz")
    _collecte_dila("DOLE_20261106-215213.tar.gz")
    listes = ["Freemium_dole_global_20261108-140000.tar.gz", "DOLE_20261109-210000.tar.gz"]
    monkeypatch.setattr(service, "lister_fichiers_dila", lambda url: listes)
    telecharges = []
    monkeypatch.setattr(
        service, "telecharger", lambda source, url: (telecharges.append(url), (_collecte(), None))[1]
    )
    service.collecter_fonds_dila(Source.DOLE)
    assert [u.rsplit("/", 1)[-1] for u in telecharges] == listes


@pytest.mark.django_db
def test_stock_plus_ancien_que_le_dernier_increment_non_applique(monkeypatch):
    from collecte import service

    _collecte_dila("Freemium_dole_global_20250713-140000.tar.gz")
    _collecte_dila("DOLE_20261106-215213.tar.gz")
    listes = ["Freemium_dole_global_20261101-140000.tar.gz", "DOLE_20261107-210000.tar.gz"]
    monkeypatch.setattr(service, "lister_fichiers_dila", lambda url: listes)
    telecharges = []
    monkeypatch.setattr(
        service, "telecharger", lambda source, url: (telecharges.append(url), (_collecte(), None))[1]
    )
    service.collecter_fonds_dila(Source.DOLE)
    assert [u.rsplit("/", 1)[-1] for u in telecharges] == ["DOLE_20261107-210000.tar.gz"]


def test_url_publique_des_archives_dila():
    c = Collecte(source=Source.DOLE, url="https://echanges.dila.gouv.fr/OPENDATA/DOLE/DOLE_1.tar.gz")
    assert c.url_publique == "https://echanges.dila.gouv.fr/OPENDATA/DOLE/"
    assert Collecte(source=Source.AN_SCRUTINS, url="https://x/f.zip").url_publique == "https://x/f.zip"


def test_url_publique_de_l_api_legifrance():
    """L'adresse de l'API PISTE (400 à une simple visite) n'est jamais affichée : renvoi à Légifrance."""
    c = Collecte(source=Source.LEGIFRANCE, url="https://api.piste.gouv.fr/dila/legifrance/lf-engine-app")
    assert c.url_publique == "https://www.legifrance.gouv.fr/"


@pytest.mark.django_db
def test_reparation_d_un_increment_anterieur_applique():
    from collecte.reparation import reparer_increments_anterieurs

    stock = _collecte_dila("Freemium_dole_global_20250713-140000.tar.gz")
    enregistrer(stock, [("JORFDOLE1", {"v": "stock"}), ("JORFDOLE2", {"v": "stock"})])
    recent = _collecte_dila("DOLE_20250715-205701.tar.gz")
    enregistrer(recent, [("JORFDOLE2", {"v": "recent"})])
    fautif = _collecte_dila("DOLE_20250711-212007.tar.gz")  # appliqué à tort après le stock
    enregistrer(fautif, [("JORFDOLE1", {"v": "ancien"}), ("JORFDOLE2", {"v": "ancien"})])

    assert reparer_increments_anterieurs(Collecte, EnregistrementBrut) == [
        "DOLE DOLE_20250711-212007.tar.gz : 2 version(s) rétablie(s)"
    ]
    courants = {e.identifiant_source: e for e in EnregistrementBrut.objects.filter(est_courant=True)}
    assert courants["JORFDOLE1"].contenu == {"v": "stock"} and courants["JORFDOLE2"].contenu == {
        "v": "recent"
    }
    assert courants["JORFDOLE1"].remplace.contenu == {"v": "ancien"}  # historique conservé, linéaire
    fautif.refresh_from_db()
    assert fautif.message.startswith("écarté")
    # Une modification ultérieure de la source s'enregistre normalement (chaîne des versions intacte)
    bilan = enregistrer(_collecte_dila("DOLE_20261103-214151.tar.gz"), [("JORFDOLE1", {"v": "nouveau"})])
    assert bilan.modifies == 1
    assert reparer_increments_anterieurs(Collecte, EnregistrementBrut) == []  # idempotent


class _Entetes:
    def __init__(self, entetes):
        self.headers = entetes


@pytest.mark.django_db
@pytest.mark.parametrize(
    "entetes, md5_publie, attendu",
    [
        ({"Last-Modified": "Thu, 09 Jun 2022 13:16:57 GMT", "Content-Length": "15220496"}, "a" * 32, True),
        ({"Last-Modified": "Thu, 09 Jun 2022 13:16:57 GMT", "Content-Length": "15220496"}, "", True),
        ({"Last-Modified": "Thu, 09 Jun 2022 13:16:57 GMT", "Content-Length": "15220497"}, "a" * 32, False),
        ({"Last-Modified": "Fri, 10 Jun 2022 13:16:57 GMT", "Content-Length": "15220496"}, "a" * 32, False),
        ({"Last-Modified": "Thu, 09 Jun 2022 13:16:57 GMT", "Content-Length": "15220496"}, "b" * 32, False),
        ({"Content-Length": "15220496"}, "a" * 32, False),  # en-tête absent : on télécharge
    ],
)
def test_archive_inchangee_non_retelechargee(monkeypatch, entetes, md5_publie, attendu):
    """Décision du 04/11/2026 : date, taille et MD5 identiques : non retéléchargée."""
    import email.utils

    from collecte import service
    from collecte.sources import FichierAN

    fichier = FichierAN(Source.AN_DOSSIERS, 15, "https://x/Dossiers_Legislatifs_XV.json.zip", "https://x/p")
    Collecte.objects.create(
        source=Source.AN_DOSSIERS,
        legislature=15,
        url=fichier.url,
        nom_fichier=fichier.nom_fichier,
        statut="ok",
        md5_calcule="a" * 32,
        taille=15220496,
        last_modified=email.utils.parsedate_to_datetime("Thu, 09 Jun 2022 13:16:57 GMT"),
        message="intégré : 1 nouveaux, 0 modifiés, 0 inchangés",
    )
    monkeypatch.setattr(service.requests, "head", lambda *a, **k: _Entetes(entetes))
    resultat = service.archive_inchangee(fichier, md5_publie)
    assert (resultat is not None) == attendu
    if attendu:
        assert resultat.statut == "ok" and resultat.message.startswith("archive inchangée")
        assert resultat.md5_calcule == "a" * 32


@pytest.mark.django_db
def test_premiere_collecte_toujours_telechargee(monkeypatch):
    from collecte import service
    from collecte.sources import FichierAN

    monkeypatch.setattr(service.requests, "head", lambda *a, **k: pytest.fail("aucune requête attendue"))
    fichier = FichierAN(Source.AN_DOSSIERS, 15, "https://x/D.json.zip", "https://x/p")
    assert service.archive_inchangee(fichier, "") is None


@pytest.mark.django_db
def test_verifier_collecte_ignore_un_echec_rattrape():
    """Seule la dernière collecte de chaque fichier compte (correctif du 04/11/2026)."""
    from django.core.management import call_command

    def collecte(statut):
        Collecte.objects.create(
            source=Source.AN_DOSSIERS,
            legislature=15,
            url="https://x/XV.zip",
            nom_fichier="XV.zip",
            statut=statut,
        )

    collecte("echec")
    collecte("ok")
    call_command("verifier_collecte")  # échec rattrapé : pas d'alerte
    collecte("echec")
    with pytest.raises(SystemExit):
        call_command("verifier_collecte")


@pytest.mark.django_db
def test_md5_discordant_nouvelle_tentative(settings, monkeypatch):
    """MD5 publié en retard par l'AN (05-06/11/2026) : nouvelle tentative, puis verifier_collecte passe."""
    from django.core.management import call_command

    from collecte import service
    from collecte.sources import FichierAN

    settings.COLLECTE_DELAI_NOUVELLE_TENTATIVE = 0
    fichiers = [
        FichierAN(Source.AN_SCRUTINS, 17, f"https://x/{n}.json.zip", "https://x/page") for n in ("a", "b")
    ]
    monkeypatch.setattr(service, "FICHIERS_AN", fichiers)
    monkeypatch.setattr(service, "FONDS_DILA", {})
    monkeypatch.setattr(service, "FICHIERS_SENAT", [])
    monkeypatch.setattr(service, "BASES_SENATEURS", [])
    monkeypatch.setattr(service, "collecter_decisions_ce", lambda: [])
    appels = []

    def collecte_factice(f):
        appels.append(f.nom_fichier)
        statut = (
            Collecte.Statut.MD5_DISCORDANT
            if appels.count(f.nom_fichier) == 1 and f.nom_fichier == "a.json.zip"
            else "ok"
        )
        return Collecte.objects.create(
            source=f.source, legislature=17, url=f.url, nom_fichier=f.nom_fichier, statut=statut
        )

    monkeypatch.setattr(service, "collecter_fichier_an", collecte_factice)
    resultats = service.collecter()
    assert appels == ["a.json.zip", "b.json.zip", "a.json.zip"]
    assert [c.statut for c in resultats] == ["md5_discordant", "ok", "ok"]
    call_command("verifier_collecte")  # dernière collecte de chaque fichier : ok, pas d'alerte


@pytest.mark.django_db
@pytest.mark.parametrize(
    "contenu, statut",
    [
        ("Numéro de la loi;Thèmes\n2026-1;Budget\n", Collecte.Statut.OK),
        # Colonne renommée par le Sénat : aucune loi lue → échec explicite, pas une collecte « OK » muette
        ("Numero;Themes\n2026-1;Budget\n", Collecte.Statut.ECHEC),
    ],
)
def test_fichier_du_senat_illisible_en_echec(tmp_path, monkeypatch, contenu, statut):
    """Revue n° 5, M2."""
    from collecte import service

    chemin = tmp_path / "promulguees.csv"
    chemin.write_bytes(contenu.encode("latin-1"))

    def telecharger(source, url):
        c = Collecte.objects.create(
            source=source, url=url, nom_fichier="promulguees.csv", statut="ok", md5_calcule="x"
        )
        return c, chemin

    monkeypatch.setattr(service, "telecharger", telecharger)
    c = service.collecter_themes_senat("https://data.senat.fr/data/dosleg/promulguees.csv")
    c.refresh_from_db()
    assert c.statut == statut
    if statut == Collecte.Statut.ECHEC:
        assert "aucune loi lue" in c.message


def _lecteur(pages):
    from collecte import site_cc

    return site_cc.Lecteur(obtenir=lambda url: pages[url], dormir=lambda s: None)


@pytest.mark.django_db
def test_tables_cc_seules_les_adresses_nouvelles(tmp_path, settings, monkeypatch):
    """Une table déjà intégrée n'est pas retéléchargée ; le texte du PDF devient un objet brut par année.
    Une page « actualités » du plan du site est lue une fois ; la table qu'elle donne s'ajoute aux connues."""
    from collecte import service, site_cc

    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    monkeypatch.setattr(site_cc, "TABLES_CONNUES", {2010: "/sites/default/files/2018-07/2010_tables.pdf"})
    actualite = site_cc.SITE_CC + "/actualites/tables-analytiques-actualisees-au-31-decembre-2025"
    page = '<a href="https://www.conseil-constitutionnel.fr/sites/default/files/2026-12/202512_tables.pdf">'
    monkeypatch.setattr(service.requests, "get", lambda url, **k: _ReponseFactice(b"%PDF-1.4 factice"))
    monkeypatch.setattr(service, "texte_pdf", lambda chemin: "Texte (2010-1 QPC, 28 mai 2010, cons. 5)")
    lecteur = _lecteur({actualite: page})
    a, t2010, t2025 = service.collecter_tables_cc([actualite, site_cc.PLAN], lecteur)
    assert (
        a.nom_fichier == "actualite"
        and a.message == "tables : 2025=/sites/default/files/2026-12/202512_tables.pdf"
    )
    assert t2010.message.startswith("intégré") and t2025.url.endswith("202512_tables.pdf")
    assert sorted(
        EnregistrementBrut.objects.filter(source=Source.CC_TABLES).values_list(
            "identifiant_source", flat=True
        )
    ) == ["tables-2010", "tables-2025"]
    # la nuit suivante : rien n'est relu ni retéléchargé, même sans plan du site
    assert service.collecter_tables_cc([actualite], lecteur) == [] and lecteur.requetes == 1
    assert service.collecter_tables_cc(None, lecteur) == []


@pytest.mark.django_db
def test_tables_cc_sans_pdftotext(tmp_path, settings, monkeypatch):
    """Outil absent sur le serveur : échec explicite, avec la commande à lancer (pas d'échec silencieux)."""
    import shutil

    from collecte import service, site_cc

    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    monkeypatch.setattr(site_cc, "TABLES_CONNUES", {2010: "/sites/default/files/2018-07/2010_tables.pdf"})
    monkeypatch.setattr(service.requests, "get", lambda url, **k: _ReponseFactice(b"%PDF"))
    monkeypatch.setattr(shutil, "which", lambda nom: None)
    (c,) = service.collecter_tables_cc([], _lecteur({}))
    assert c.statut == "echec" and "poppler-utils" in c.message


def test_adresse_publique_des_textes_de_revision():
    """Session VPS, 14/12/2026 : « …/dyn/docs/.raw » (404) faisait échouer le contrôle des liens le dimanche,
    y compris pour les collectes déjà enregistrées : l'adresse publique remplace celle de la base."""
    ancienne = Collecte(source=Source.TEXTES_REVISION, url="https://www.assemblee-nationale.fr/dyn/docs/.raw")
    assert ancienne.url_publique == "https://www.assemblee-nationale.fr/"


@pytest.mark.django_db
@pytest.mark.parametrize("annonce", [True, False])
def test_plafond_de_taille(tmp_path, settings, monkeypatch, annonce):
    """S4 (audit du 14/12/2026) : un fichier au-delà du plafond n'est pas gardé, qu'il soit annoncé trop gros
    (Content-Length) ou qu'il le devienne pendant la lecture ; l'archive précédente reste en place."""
    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    monkeypatch.setattr(telechargement, "PLAFOND_OCTETS", 10)
    archive = tmp_path / "AN_SCRUTINS" / "L17" / "S.json.zip"
    archive.parent.mkdir(parents=True)
    archive.write_bytes(b"precedente")
    reponse = _ReponseFactice(b"x" * 11)
    if annonce:
        reponse.headers = {"Content-Length": "11"}
        reponse.iter_content = lambda taille: pytest.fail("lecture d'un fichier annoncé trop gros")
    monkeypatch.setattr(telechargement.requests, "get", lambda *a, **k: reponse)
    collecte, chemin = telechargement.telecharger(Source.AN_SCRUTINS, "https://x/S.json.zip", 17)
    assert collecte.statut == "echec" and chemin is None and "plafond" in collecte.message
    assert archive.read_bytes() == b"precedente" and not list(tmp_path.rglob("*.partiel"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "nom, donnees, cause",
    [
        ("S.json.zip", b"<!DOCTYPE html><title>Maintenance</title>", "page web"),
        ("S.json.zip", b"\n <html><body>Maintenance</body></html>", "page web"),
        ("S.json.zip", b"PK\x03\x04 tronque", "archive illisible"),
        ("S.json.zip", b"", "fichier vide"),
        ("s.tar.gz", b"<html></html>", "page web"),
    ],
)
def test_page_web_a_la_place_d_une_archive(tmp_path, settings, monkeypatch, nom, donnees, cause):
    """Maintenance de l'Assemblée (31/12/2026, revue n° 55, F1) : page HTML servie en code 200. La dernière
    bonne archive reste sur le disque, et le message dit ce qui a été reçu."""
    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    archive = tmp_path / "AN_SCRUTINS" / "L17" / nom
    archive.parent.mkdir(parents=True)
    archive.write_bytes(b"precedente")
    monkeypatch.setattr(telechargement.requests, "get", lambda *a, **k: _ReponseFactice(donnees))
    collecte, chemin = telechargement.telecharger(Source.AN_SCRUTINS, f"https://x/{nom}", 17)
    assert collecte.statut == "echec" and chemin is None and cause in collecte.message
    assert archive.read_bytes() == b"precedente" and not list(tmp_path.rglob("*.partiel"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "erreur, essais",
    [
        # 29/12/2026 : « IncompleteRead(14498457 bytes read, 17867684 more expected) »
        (requests.exceptions.ChunkedEncodingError("Connection broken: IncompleteRead"), 2),
        (requests.ConnectionError("Connection reset by peer"), 2),
        (requests.ConnectTimeout("délai dépassé"), 1),
        (requests.HTTPError("503 Service Unavailable"), 1),
    ],
)
def test_connexion_coupee_nouvel_essai(tmp_path, settings, monkeypatch, erreur, essais):
    """Revue n° 54, F2 : un téléchargement coupé est refait une fois, pas une réponse en erreur."""
    from collecte import service
    from collecte.sources import FichierAN

    settings.DONNEES_BRUTES_DIR = str(tmp_path)
    settings.COLLECTE_DELAI_NOUVELLE_TENTATIVE = 0
    fichier = FichierAN(Source.AN_SCRUTINS, 17, "https://x/S.json.zip", "https://x/page")
    monkeypatch.setattr(service, "FICHIERS_AN", [fichier])
    telechargements = []

    def obtenir(url, **options):
        reponse = _ReponseFactice(_octets_zip({"a.json": b"{}"}))
        reponse.text = ""
        if url == fichier.url:
            telechargements.append(url)
            if len(telechargements) == 1:

                def coupure(taille):
                    yield b"PK"
                    raise erreur

                reponse.iter_content = coupure
        return reponse

    monkeypatch.setattr(telechargement.requests, "get", obtenir)
    monkeypatch.setattr(service, "objets_archive_an", lambda *a, **k: [("L17/A", {"v": 1})])
    resultats = service.collecter(Source.AN_SCRUTINS)
    assert len(telechargements) == essais
    assert [c.statut for c in resultats] == ["echec", "ok"][:essais]


@pytest.mark.django_db
def test_message_d_echec_publie_sans_detail(client):
    """S5 (audit du 14/12/2026) : l'API publie la nature d'un échec, jamais le texte de l'exception."""
    for nom, message in (
        ("a.zip", "intégration impossible : OperationalError : /srv/observatoire/x SELECT …"),
        ("b.zip", "[Errno 28] No space left on device: '/srv/observatoire/donnees/b.zip'"),
        ("d", "intégré : 3 nouveaux, 0 modifiés, 0 inchangés ; pages illisibles : https://x/d"),
    ):
        Collecte.objects.create(source=Source.AN_SCRUTINS, url=f"https://x/{nom}", nom_fichier=nom,
                                statut="echec", message=message)  # fmt: skip
    Collecte.objects.create(
        source=Source.AN_DOSSIERS, url="https://x/c.zip", nom_fichier="c.zip", statut="ok",
        message="12 nouveaux, 3 modifiés",
    )  # fmt: skip
    messages = {c["nom_fichier"]: c["message"] for c in client.get("/api/collectes").json()}
    assert messages == {
        "a.zip": "intégration impossible (archive illisible ou donnée inattendue)",
        "b.zip": "téléchargement impossible (source indisponible ou fichier refusé)",
        "c.zip": "12 nouveaux, 3 modifiés",
        # échec partiel : bilan gardé
        "d": "intégré : 3 nouveaux, 0 modifiés, 0 inchangés ; pages illisibles : https://x/d",
    }
    assert Collecte.objects.get(nom_fichier="b.zip").message.startswith("[Errno 28]")  # détail gardé en base
