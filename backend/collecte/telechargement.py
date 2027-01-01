"""Téléchargement des fichiers sources, contrôle d'intégrité et enregistrement de la collecte."""

import email.utils
import hashlib
import re
import zipfile
from pathlib import Path

import requests
from django.conf import settings

from .models import Collecte

DELAI = 120  # secondes
# Taille maximale d'un fichier téléchargé : le disque du VPS est partagé avec d'autres sites. Le plus gros
# fichier, le stock global du JORF, faisait 1,75 Go le 21/12/2026 (audit de qualité du 14/12/2026, S4).
PLAFOND_OCTETS = 5_000_000_000
# Client identifié, avec l'adresse du site pour que les sources puissent nous joindre (04/11/2026)
SITE = "https://veille-democratique.fr"
ENTETES = {"User-Agent": f"veille-democratique/1.0 (collecte de données publiques; +{SITE})"}


def repertoire_archives() -> Path:
    chemin = Path(settings.DONNEES_BRUTES_DIR)
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def md5_publie_an(html: str, nom_fichier: str) -> str:
    """MD5 publié par l'AN : premier hash de 32 caractères qui suit le lien vers le fichier."""
    position = html.find(nom_fichier)
    if position < 0:
        return ""
    trouve = re.search(r"\b[0-9a-f]{32}\b", html[position:])
    return trouve.group(0) if trouve else ""


def lister_fichiers_dila(url_repertoire: str) -> list[str]:
    """Noms des archives .tar.gz listées dans l'index du serveur DILA, triés (ordre chronologique)."""
    html = requests.get(url_repertoire, headers=ENTETES, timeout=DELAI).text
    return sorted(set(re.findall(r'href="([^"/]+\.tar\.gz)"', html)))


def controler_contenu(fichier: Path, nom: str) -> None:
    """Refuse un fichier qui n'est pas l'archive attendue, avant qu'il remplace la dernière bonne copie (revue
    n° 55, F1) : en maintenance, l'Assemblée sert une page HTML en code 200 à la place des archives."""
    with fichier.open("rb") as entree:
        debut = entree.read(512)
    if not debut:
        raise ValueError("fichier vide publié par la source")
    if nom.endswith(".zip"):
        valide = zipfile.is_zipfile(fichier)
    elif nom.endswith(".tar.gz"):
        valide = debut.startswith(b"\x1f\x8b")
    else:
        return
    if not valide:
        page = re.match(rb"(\xef\xbb\xbf)?\s*<(!doctype html|html)", debut, re.IGNORECASE)
        raise ValueError(
            "page web reçue à la place de l'archive (site de la source en maintenance ?)"
            if page
            else "archive illisible (fichier incomplet ou d'un autre format)"
        )


def coupee(erreur: Exception) -> bool:
    """Connexion coupée par la source : un nouvel essai peut suffire (revue n° 54, F2). Ni une réponse en
    erreur (404, 503), ni un délai dépassé : le même essai échouerait sans doute encore."""
    return isinstance(
        erreur, requests.ConnectionError | requests.exceptions.ChunkedEncodingError
    ) and not isinstance(erreur, requests.Timeout)


def telecharger(
    source: str, url: str, legislature: int | None = None, md5_attendu: str = ""
) -> tuple[Collecte, Path | None]:
    """Télécharge `url`, calcule le MD5 et enregistre la collecte.

    Renvoie la collecte et le chemin local du fichier (None en cas d'échec).
    `collecte.coupee`, non enregistré : vrai si la connexion a été coupée.
    """
    nom = url.rsplit("/", 1)[-1]
    # Sous-dossier par législature : les archives de la 16e et de la 17e portent le même nom
    # (Scrutins.json.zip…) et s'écrasaient (revue n° 4, M1)
    destination = repertoire_archives() / source / (f"L{legislature}" if legislature else "") / nom
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Fichier temporaire : l'archive précédente n'est remplacée qu'après le contrôle du MD5.
    partiel = destination.with_name(nom + ".partiel")
    collecte = Collecte(
        source=source, legislature=legislature, url=url, nom_fichier=nom, md5_publie=md5_attendu
    )
    collecte.coupee = False
    try:
        with requests.get(url, headers=ENTETES, timeout=DELAI, stream=True) as reponse:
            reponse.raise_for_status()
            if lm := reponse.headers.get("Last-Modified"):
                collecte.last_modified = email.utils.parsedate_to_datetime(lm)
            annoncee = reponse.headers.get("Content-Length", "")
            if annoncee.isdigit() and int(annoncee) > PLAFOND_OCTETS:
                raise ValueError(f"fichier annoncé à {int(annoncee)} octets, au-delà du plafond")
            md5 = hashlib.md5()
            taille = 0
            with partiel.open("wb") as sortie:
                for bloc in reponse.iter_content(1 << 20):
                    taille += len(bloc)
                    if taille > PLAFOND_OCTETS:
                        raise ValueError("fichier au-delà du plafond de taille")
                    sortie.write(bloc)
                    md5.update(bloc)
    except (requests.RequestException, OSError, ValueError, TypeError) as erreur:
        # Réseau, disque (plein, droits) ou en-tête Last-Modified illisible : collecte en échec, archive
        # précédente conservée.
        partiel.unlink(missing_ok=True)
        collecte.coupee = coupee(erreur)
        collecte.statut = Collecte.Statut.ECHEC
        collecte.message = str(erreur)[:2000]
        collecte.save()
        return collecte, None

    collecte.md5_calcule = md5.hexdigest()
    collecte.taille = taille
    collecte.chemin_local = str(destination)
    if md5_attendu and md5_attendu != collecte.md5_calcule:
        collecte.statut = Collecte.Statut.MD5_DISCORDANT
        collecte.message = f"MD5 publié {md5_attendu}, calculé {collecte.md5_calcule}"
        partiel.unlink(missing_ok=True)
        collecte.save()
        return collecte, None
    try:
        controler_contenu(partiel, nom)
    except (OSError, ValueError) as erreur:
        partiel.unlink(missing_ok=True)
        collecte.statut = Collecte.Statut.ECHEC
        collecte.message = str(erreur)[:2000]
        collecte.save()
        return collecte, None
    partiel.replace(destination)
    collecte.statut = Collecte.Statut.OK
    collecte.save()
    return collecte, destination


def deja_traite(source: str, nom_fichier: str, md5: str) -> bool:
    """Vrai si une collecte réussie antérieure du même fichier a le même MD5 (rien de neuf)."""
    return (
        Collecte.objects.filter(
            source=source, nom_fichier=nom_fichier, md5_calcule=md5, statut=Collecte.Statut.OK
        )
        .exclude(message="")
        .filter(message__startswith="intégré")
        .exists()
    )
