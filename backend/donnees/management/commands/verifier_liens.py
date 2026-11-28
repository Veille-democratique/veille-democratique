"""Vérifie les liens vers les sources primaires affichés par le site (phase E5).

Usage : manage.py verifier_liens [--max N] [--fichiers chemin ...] [--json]

Liens contrôlés : sources des engagements, motions, scrutins des motions, dossiers des textes, lois déférées
(Légifrance) et décisions (Conseil constitutionnel), fiches des députés (page Composition), dossiers du Sénat
(pages de thème), fichiers sources (page de transparence), plus les adresses https trouvées dans les fichiers
donnés (glossaire, crédits du frontend). Requêtes espacées par hôte, identifiées par un User-Agent explicite.

Légifrance protège son site contre les accès automatisés (403 « Just a moment… », limitations) : tout échec
sur Légifrance est classé « non vérifiable automatiquement », et non en erreur. Une erreur **passagère**
(délai, coupure, 429, 5xx) est retentée une fois, après les autres liens ; n'est « cassé » qu'un lien en
échec deux fois, ou en 4xx (revue du 05/11/2026, M2). Code de sortie 1 si au moins un lien est cassé.
"""

import json
import re
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import requests
from django.core.management.base import BaseCommand

from collecte.models import Collecte
from donnees.models import DecisionCC, Depute, Engagement493, LoiTheme, MotionCensure

UA = "veille-democratique-liens/1.0 (site citoyen non officiel; +https://veille-democratique.fr)"
NON_VERIFIABLES = ("www.legifrance.gouv.fr",)
DELAI_PAR_HOTE = 0.5
DELAI_NOUVEL_ESSAI = 60  # secondes, avant de retenter les erreurs passagères


def liens_du_site() -> dict[str, str]:
    """{url: origine} pour les faits affichés par le site."""
    liens = {}
    for e in Engagement493.objects.select_related("dossier_texte"):
        liens[e.url_source] = f"engagement {e.uid}"
        if e.dossier_texte and e.dossier_texte.url_source:
            liens[e.dossier_texte.url_source] = f"texte de l'engagement {e.uid}"
    for m in MotionCensure.objects.select_related("scrutin"):
        liens[m.url_source] = f"motion {m.identifiant_source}"
        if m.scrutin:
            liens[m.scrutin.url_source] = f"scrutin {m.scrutin.uid}"
    # QPC (jalon 2) : leurs liens seront vérifiés quand leurs pages existeront
    for d in DecisionCC.objects.filter(nature=DecisionCC.Nature.DC).select_related("loi"):
        liens[d.url_cc] = f"décision {d.numero}"
        if d.loi and d.loi.url_legifrance:
            liens[d.loi.url_legifrance] = f"loi {d.loi.numero}"
    # Ajoutés depuis le 05/11/2026 (revue n° 4, M2)
    for uid, url in Depute.objects.values_list("uid", "url_source"):
        liens[url] = f"député {uid}"
    for numero, url in LoiTheme.objects.values_list("loi__numero", "url_source").distinct():
        liens[url] = f"dossier du Sénat, loi {numero}"
    # Adresse affichée par le site : dossier du fonds pour la DILA, qui supprime ses archives (09/11/2026)
    for c in Collecte.objects.filter(statut=Collecte.Statut.OK).only("source", "url"):
        liens[c.url_publique] = "fichier source"
    liens.pop("", None)
    return liens


def liens_des_fichiers(chemins) -> dict[str, str]:
    liens = {}
    for chemin in chemins:
        # Les adresses sont entre guillemets dans les fichiers : les parenthèses en font partie
        # (« …Paris_(2011).jpg »), seuls les guillemets, espaces et chevrons les terminent.
        for url in re.findall(r"https://[^\s'\"`<>]+", Path(chemin).read_text(encoding="utf-8")):
            liens.setdefault(url.rstrip(".,;"), Path(chemin).name)
    return liens


def passager(code: int) -> bool:
    return code == 429 or code >= 500


def verifier(url: str, session: requests.Session) -> tuple[str, str]:
    """(statut, détail) : ok, casse, passager (à retenter), non_verifiable. Une ancre (#article_49) doit
    exister dans la page."""
    hote = urlparse(url).hostname or ""
    statut, detail = _verifier(url, session)
    if statut in ("casse", "passager") and hote in NON_VERIFIABLES:
        return "non_verifiable", f"{detail} (protection contre les robots)"
    return statut, detail


def _verifier(url: str, session: requests.Session) -> tuple[str, str]:
    ancre = urlparse(url).fragment
    if ancre:
        try:
            r = session.get(url, timeout=20)
        except requests.RequestException as exc:
            return "passager", type(exc).__name__
        if r.status_code >= 400:
            return ("passager" if passager(r.status_code) else "casse"), str(r.status_code)
        if f'id="{ancre}"' not in r.text:
            return "casse", f"ancre #{ancre} absente"
        return "ok", f"{r.status_code}, ancre trouvée"
    try:
        r = session.head(url, allow_redirects=True, timeout=15)
        if r.status_code in (403, 405, 501) or r.status_code >= 500:
            r = session.get(url, allow_redirects=True, timeout=20, stream=True)
    except requests.RequestException as exc:
        return "passager", type(exc).__name__
    if r.status_code < 400:
        return "ok", str(r.status_code)
    return ("passager" if passager(r.status_code) else "casse"), str(r.status_code)


class Command(BaseCommand):
    help = "Vérifie les liens vers les sources primaires (codes HTTP)."

    def add_arguments(self, parser):
        parser.add_argument("--max", type=int, default=0, help="nombre maximal de liens (0 = tous)")
        parser.add_argument(
            "--fichiers", nargs="*", default=[], help="fichiers où chercher des adresses https"
        )
        parser.add_argument("--json", action="store_true", help="rapport au format JSON")

    def handle(self, *args, **opts):
        liens = {**liens_des_fichiers(opts["fichiers"]), **liens_du_site()}
        urls = sorted(liens)[: opts["max"] or None]
        resultats = defaultdict(list)
        verrou = threading.Lock()

        def passe_hote(liste):
            """Liens d'un même hôte, l'un après l'autre : une requête au plus toutes les DELAI_PAR_HOTE s."""
            session = requests.Session()
            session.headers["User-Agent"] = UA
            dernier_appel = 0.0
            for url in liste:
                attente = DELAI_PAR_HOTE - (time.monotonic() - dernier_appel)
                if attente > 0:
                    time.sleep(attente)
                dernier_appel = time.monotonic()  # début de la requête : l'espacement inclut sa durée
                statut, detail = verifier(url, session)
                with verrou:
                    resultats[statut].append({"url": url, "origine": liens[url], "detail": detail})

        def passe(liste):
            # Hôtes vérifiés en parallèle (un fil par hôte) : la durée totale est celle de l'hôte le plus
            # chargé (Assemblée nationale), et non la somme (75 min pour 4 820 liens le 09/11/2026,
            # au-delà de la
            # limite d'une heure du service).
            par_hote = defaultdict(list)
            for url in liste:
                par_hote[urlparse(url).hostname or ""].append(url)
            with ThreadPoolExecutor(max_workers=len(par_hote) or 1) as pool:
                list(pool.map(passe_hote, par_hote.values()))

        passe(urls)
        # Erreurs passagères : un seul nouvel essai, différé ; un second échec compte comme cassé
        a_refaire = [r["url"] for r in resultats.pop("passager", [])]
        if a_refaire:
            time.sleep(DELAI_NOUVEL_ESSAI)
            passe(a_refaire)
            for r in resultats.pop("passager", []):
                r["detail"] += " (deux essais)"
                resultats["casse"].append(r)
        if opts["json"]:
            self.stdout.write(json.dumps(resultats, ensure_ascii=False, indent=1))
        else:
            self.stdout.write(
                f"{len(urls)} liens : {len(resultats['ok'])} valides, {len(resultats['casse'])} cassés, "
                f"{len(resultats['non_verifiable'])} non vérifiables automatiquement (Légifrance)"
            )
            for r in resultats["casse"]:
                self.stdout.write(f"  CASSÉ {r['detail']} {r['url']} ({r['origine']})")
        if resultats["casse"]:
            raise SystemExit(1)
