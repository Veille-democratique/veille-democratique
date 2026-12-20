# ruff: noqa: E501
"""IndexNow : signaler aux moteurs participants (Bing, Yandex, Seznam, Naver, Yep, Amazon ; pas Google) les pages
du site qui changent (plan de communication, action I1 ; décision du porteur du 19/12/2026).

Règle d'envoi, après le calcul de chaque nuit :
- première fois (aucune liste gardée) : toutes les adresses du plan du site ;
- ensuite : les adresses NOUVELLES du plan du site (comparé à la liste de la veille), et les pages de chiffres
  (`PAGES_DE_CHIFFRES` : accueil, synthèse, rubriques, pages d'indicateurs) si les résultats du dernier lot de calcul
  diffèrent du précédent ;
- rien sinon (IndexNow déconseille de signaler des pages inchangées).

La clé est publique par nature (fichier servi à la racine du site, `frontend/public/<clé>.txt`) : elle prouve
seulement que les adresses signalées sont les nôtres. Un envoi refusé n'arrête pas la tâche de nuit : la liste
n'est pas mise à jour, et les mêmes adresses sont signalées la nuit suivante.
"""

import json
import re
import time
import unicodedata
from pathlib import Path

import requests
from django.conf import settings

from collecte.telechargement import ENTETES, SITE
from indicateurs.models import LotCalcul, ResultatIndicateur

CLE = "f72d4025027e7b909326dd0b46968608"
HOTE = "veille-democratique.fr"
POINT_ENTREE = "https://api.indexnow.org/IndexNow"
PLAN_DU_SITE = f"{SITE}/sitemap.xml"
MAXIMUM = 10_000  # adresses par envoi (protocole IndexNow)
DELAI = 60

# En-têtes en ASCII : `requests` envoie les en-têtes en Latin-1, et le « é » de « données » du User-Agent de la
# collecte devient un octet invalide en UTF-8, qu'IndexNow refuse (HTTP 400, corps vide). Constaté le 20/12/2026 :
# même requête acceptée (202) depuis curl, qui envoie de l'UTF-8, et refusée (400) depuis Python, avec une adresse
# comme avec 403.
ENTETES_ASCII = {
    nom: unicodedata.normalize("NFKD", valeur).encode("ascii", "ignore").decode()
    for nom, valeur in ENTETES.items()
}

PAGES_DE_CHIFFRES = (
    "/",
    "/synthese",
    "/gouvernement-et-parlement",
    "/conseil-constitutionnel",
    "/regards-exterieurs",
    "/debats",
    "/registre-des-actes",
)


def fichier_etat() -> Path:
    """Liste des adresses du plan du site au dernier envoi réussi (hors dépôt, avec les archives brutes, comme
    `volumes-nuit.json` ; réécrite chaque nuit, donc jamais purgée par `purger_archives`)."""
    return Path(settings.DONNEES_BRUTES_DIR) / "indexnow-adresses.txt"


def adresses_du_plan(xml: str) -> list[str]:
    return [a for a in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml) if a.startswith(SITE + "/")]


def est_page_de_chiffres(adresse: str) -> bool:
    chemin = adresse[len(SITE) :] or "/"
    return chemin in PAGES_DE_CHIFFRES or re.fullmatch(r"/indicateurs/[\w-]+", chemin) is not None


def resultats_changes() -> bool:
    """Vrai si le dernier lot de calcul diffère du précédent (ou s'il n'y a pas de lot précédent)."""
    lots = list(LotCalcul.objects.order_by("-date_calcul").values_list("id", flat=True)[:2])
    if len(lots) < 2:
        return True

    def valeurs(lot):
        return set(
            ResultatIndicateur.objects.filter(lot=lot).values_list(
                "definition__code", "periode_type", "periode", "ventilation", "valeur"
            )
        )

    return valeurs(lots[0]) != valeurs(lots[1])


def a_signaler(actuelles: list[str], precedentes: set[str] | None, changes: bool) -> list[str]:
    if precedentes is None:
        return actuelles
    nouvelles = [a for a in actuelles if a not in precedentes]
    chiffres = [a for a in actuelles if changes and est_page_de_chiffres(a) and a not in nouvelles]
    return nouvelles + chiffres


def envoyer(adresses: list[str]) -> requests.Response:
    corps = {"host": HOTE, "key": CLE, "keyLocation": f"{SITE}/{CLE}.txt", "urlList": adresses[:MAXIMUM]}
    reponse = requests.post(
        POINT_ENTREE,
        data=json.dumps(corps),
        headers={**ENTETES_ASCII, "Content-Type": "application/json; charset=utf-8"},
        timeout=DELAI,
    )
    return reponse


def motif(reponse) -> str:
    """Début du corps d'une réponse refusée, sur une ligne : IndexNow y donne la raison d'un 400 (« Invalid format »
    ne suffit pas à trouver la cause ; premier envoi refusé le 20/12/2026 sans que le corps soit gardé)."""
    return " ".join((reponse.text or "").split())[:300]


def lire_plan(essais: int = 6, attente: float = 10) -> str:
    """Plan du site, lu juste après le redémarrage de Nuxt : quelques essais le temps qu'il réponde."""
    for essai in range(essais):
        try:
            reponse = requests.get(PLAN_DU_SITE, headers=ENTETES_ASCII, timeout=DELAI)
            if reponse.status_code == 200:
                return reponse.text
        except requests.RequestException:
            pass  # site en cours de redémarrage : nouvel essai
        if essai < essais - 1:
            time.sleep(attente)
    return ""


def signaler() -> str:
    """Une nuit : lit le plan du site, signale ce qui doit l'être, garde la liste après un envoi accepté."""
    actuelles = adresses_du_plan(lire_plan())
    if not actuelles:
        return "plan du site vide ou illisible : rien signalé"
    etat = fichier_etat()
    precedentes = set(etat.read_text().split()) if etat.exists() else None
    liste = a_signaler(actuelles, precedentes, resultats_changes())
    if not liste:
        etat.write_text("\n".join(actuelles) + "\n")
        return f"rien à signaler ({len(actuelles)} adresses au plan du site)"
    reponse = envoyer(liste)
    statut = reponse.status_code
    if statut not in (200, 202):
        return (
            f"envoi refusé par IndexNow (HTTP {statut}) : {len(liste)} adresses, à refaire la nuit suivante ; "
            f"réponse : {motif(reponse) or '(vide)'}"
        )
    etat.write_text("\n".join(actuelles) + "\n")
    return f"{len(liste)} adresses signalées (HTTP {statut}) sur {len(actuelles)} au plan du site"
