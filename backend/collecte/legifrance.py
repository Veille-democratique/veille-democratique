"""Client de l'API Légifrance (PISTE) : règles d'usage de `docs/sources/legifrance_api.md`, § 3.

- une requête à la fois, au moins 1,1 s entre deux requêtes ; budget par nuit (400 requêtes), au-delà la suite
  attend la nuit suivante ; plafond de sûreté (500) qui arrête la tâche avec une alerte ;
- jamais deux fois la même question : chaque réponse 200 ou 4xx (hors 401, 403 et 429) est gardée comme brut
  versionné (source LEGIFRANCE : adresse, question, code, date, empreinte, réponse) et réutilisée ; une
  réponse 429 ou 5xx n'est pas gardée, la question sera reposée une autre nuit ; les tables des matières des
  codes sont réduites à la liste de leurs articles (`articles_table`) ;
- 429 ou erreur serveur : un seul nouvel essai après 60 s, puis arrêt jusqu'à la nuit suivante ;
- jeton OAuth réutilisé jusqu'à son expiration ;
- identifiants lus dans l'environnement (`PISTE_CLIENT_ID`, `PISTE_CLIENT_SECRET` : `/etc/observatoire/
  backend.env` sur le VPS, `.env` sur le poste), jamais journalisés ni gardés ;
- `hors_ligne` : lecture des seules réponses gardées (transformation), aucun appel.

Écrit le 12/11/2026 à partir de `explorations/legifrance_qpc.py` (classe Api)."""

import collections
import hashlib
import json
import os
import time
import urllib.parse
from collections.abc import Callable

import requests
from django.utils import timezone

from .enregistrement import enregistrer
from .models import Collecte, EnregistrementBrut, Source

BASE = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app"
JETON = "https://oauth.piste.gouv.fr/api/oauth/token"
INTERVALLE = 1.1
BUDGET_NUIT = 400
PLAFOND = 500
ATTENTE_REESSAI = 60


def articles_table(rep) -> dict:
    """Table des matières d'un code réduite à ses articles (numéro, identifiant). La réponse complète pèse
    jusqu'à 20 Mo (456 Mo pour 93 questions dans l'exploration) ; seule la liste des articles sert
    (`donnees.legifrance.chercher`). L'empreinte gardée est celle de la réponse complète."""
    res, pile = [], [rep]
    while pile:
        x = pile.pop()
        if isinstance(x, dict):
            if str(x.get("id", "")).startswith("LEGIARTI"):
                res.append({"num": x.get("num") or "", "id": x["id"]})
            pile.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            pile.extend(x)
    # même parcours que `chercher`, qui dépile par la fin : liste inversée pour garder l'ordre de visite (un
    # numéro présent deux fois donne le même article sur la réponse complète et sur la réponse réduite)
    return {"articles": res[::-1]}


REDUCTIONS = {"/consult/legi/tableMatieres": articles_table}


class Arret(Exception):
    """Fin des appels pour cette nuit. `nature` : « budget » (reprise normale la nuit suivante),
    « indisponible » (429 ou erreur serveur deux fois), « plafond » ou « jeton » (alerte immédiate)."""

    def __init__(self, nature: str, message: str):
        super().__init__(message)
        self.nature = nature


def identifiants() -> tuple[str, str] | None:
    cid, secret = os.environ.get("PISTE_CLIENT_ID", ""), os.environ.get("PISTE_CLIENT_SECRET", "")
    return (cid, secret) if cid and secret else None


def _envoyer_http(url: str, donnees: bytes, entetes: dict) -> tuple[int, bytes]:
    r = requests.post(url, data=donnees, headers=entetes, timeout=60)
    return r.status_code, r.content


def identifiant_question(chemin: str, corps: dict) -> str:
    donnees = json.dumps(corps, sort_keys=True, ensure_ascii=False)
    return f"{chemin}:{hashlib.sha256(f'{chemin} {donnees}'.encode()).hexdigest()[:24]}"


class Api:
    def __init__(
        self,
        collecte: Collecte | None = None,
        *,
        hors_ligne: bool = False,
        budget: int = BUDGET_NUIT,
        envoyer: Callable[[str, bytes, dict], tuple[int, bytes]] = _envoyer_http,
        dormir: Callable[[float], None] = time.sleep,
    ):
        self.collecte, self.hors_ligne, self.budget = collecte, hors_ligne, min(budget, PLAFOND)
        self._envoyer_brut, self._dormir = envoyer, dormir
        self.jeton, self.expire, self.dernier = None, 0.0, 0.0
        self.requetes: collections.Counter = collections.Counter()
        self.gardees: dict[str, dict] = {}  # réponses déjà lues, pour cette exécution

    def _attendre(self, chemin: str):
        if self.requetes.total() >= PLAFOND:
            raise Arret("plafond", f"plafond de sûreté de {PLAFOND} requêtes atteint")
        if self.requetes.total() >= self.budget and chemin != JETON:
            raise Arret("budget", f"budget de {self.budget} requêtes atteint, suite la nuit suivante")
        ecart = time.monotonic() - self.dernier
        if ecart < INTERVALLE:
            self._dormir(INTERVALLE - ecart)
        self.dernier = time.monotonic()

    def _envoyer(self, url: str, donnees: bytes, entetes: dict, nom: str) -> tuple[int, bytes]:
        for essai in (1, 2):
            self._attendre(url)
            self.requetes[nom] += 1
            try:
                code, brut = self._envoyer_brut(url, donnees, entetes)
            except requests.RequestException as e:
                code, brut = 599, type(e).__name__.encode()  # réseau : traité comme une erreur serveur
            if code == 429 or code >= 500:
                if essai == 1:
                    self._dormir(ATTENTE_REESSAI)
                    continue
                raise Arret("indisponible", f"{nom} : HTTP {code} deux fois")
            return code, brut
        raise AssertionError

    def _token(self) -> str:
        if self.jeton and time.time() < self.expire - 60:
            return self.jeton
        ids = identifiants()
        if ids is None:
            raise Arret("jeton", "identifiants PISTE absents")
        corps = {"grant_type": "client_credentials", "client_id": ids[0], "client_secret": ids[1]}
        corps["scope"] = "openid"
        code, brut = self._envoyer(
            JETON,
            urllib.parse.urlencode(corps).encode(),
            {"Content-Type": "application/x-www-form-urlencoded"},
            "jeton",
        )
        if code != 200:
            # le corps de la réponse n'est pas recopié : il pourrait rappeler la requête
            raise Arret("jeton", f"jeton refusé : HTTP {code}")
        o = json.loads(brut)
        self.jeton, self.expire = o["access_token"], time.time() + int(o.get("expires_in", 3600))
        return self.jeton

    def post(self, chemin: str, corps: dict) -> tuple[int | None, dict | None]:
        """(code HTTP, réponse JSON), prise parmi les réponses gardées si la question a déjà été posée ;
        (None, None) hors ligne pour une question jamais posée."""
        ident = identifiant_question(chemin, corps)
        if ident not in self.gardees:
            brut = EnregistrementBrut.objects.filter(
                source=Source.LEGIFRANCE, identifiant_source=ident, est_courant=True
            ).first()
            if brut is not None:
                self.gardees[ident] = brut.contenu
        if ident in self.gardees:
            o = self.gardees[ident]
            return o["code"], o["reponse"]
        if self.hors_ligne or self.collecte is None:
            return None, None
        donnees = json.dumps(corps, sort_keys=True, ensure_ascii=False).encode()
        entetes = {
            "Authorization": f"Bearer {self._token()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        code, brut = self._envoyer(BASE + chemin, donnees, entetes, chemin)
        if code in (401, 403):
            # jeton ou abonnement refusé : rien n'est gardé, la question sera reposée
            raise Arret("jeton", f"{chemin} : HTTP {code}")
        try:
            rep = json.loads(brut)
        except ValueError:
            rep = None
        contenu = {
            "adresse": BASE + chemin,
            "question": corps,
            "code": code,
            "date": timezone.now().isoformat(timespec="seconds"),
            "empreinte_sha256": hashlib.sha256(brut).hexdigest(),  # de la réponse complète
            "reponse": rep,
        }
        if chemin in REDUCTIONS and code == 200 and rep:
            contenu["reponse"], contenu["reponse_reduite"] = REDUCTIONS[chemin](rep), True
        enregistrer(self.collecte, [(ident, contenu)])
        self.gardees[ident] = contenu
        return code, rep
