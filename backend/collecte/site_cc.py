"""Site du Conseil constitutionnel : plan du site, tables analytiques et décisions absentes de CONSTIT.

Règles (décision du porteur du 12/11/2026, `docs/sources/site_cc.md`) :
- le site n'est parcouru que par son **plan** (`sitemap.xml`, que son robots.txt désigne aux robots) et
  par des pages que le robots.txt n'interdit pas : pages « actualités » des tables, pages `/decision/…`,
  fichiers PDF ;
  la page `/les-decisions/tables-analytiques` et les listes de décisions, interdites aux robots, ne sont plus
  lues ;
- une requête à la fois, au moins 2 s entre deux requêtes ; au plus `PAGES_DECISIONS_NUIT` pages de décisions
  par nuit ;
- une page de décision est lue une seule fois et gardée comme brut (source CC_DECISIONS) ; la
  transformation ne
  s'en sert que tant que CONSTIT ne publie pas la décision.
"""

import re
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from urllib.parse import urlparse

import requests

from .models import Collecte, EnregistrementBrut, Source
from .telechargement import DELAI, ENTETES

HOTE_CC = "www.conseil-constitutionnel.fr"
SITE_CC = f"https://{HOTE_CC}"
PLAN = f"{SITE_CC}/sitemap.xml"
INTERVALLE = 2.0
PAGES_DECISIONS_NUIT = 50
DEBUT = 2010  # période du jalon 2
DECISION = re.compile(r"/decision/(\d{4})/(\d{4})(\d+(?:_\d+)*)(QPC|DC)\.htm$")  # jointes : 20261230_1231QPC
ACTUALITE_TABLES = re.compile(r"/actualites/[^/]*tables-analytiques[^/]*$")
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

# Tables annuelles déjà intégrées en production le 12/11/2026, lues alors sur la page des tables (aujourd'hui
# interdite aux robots) : les pages « actualités » du plan du site ne remontent qu'à 2018 ; sans cette liste,
# une base reconstruite depuis les sources perdrait les tables de 2010 à 2017.
TABLES_CONNUES = {
    2010: "/sites/default/files/2018-07/2010_tables.pdf",
    2011: "/sites/default/files/2018-07/2011_tables.pdf",
    2012: "/sites/default/files/2018-07/2012_tables.pdf",
    2013: "/sites/default/files/2018-07/2013_tables.pdf",
    2014: "/sites/default/files/2018-07/2014_tables.pdf",
    2015: "/sites/default/files/2018-07/2015_tables.pdf",
    2016: "/sites/default/files/2018-07/2016_tables.pdf",
    2017: "/sites/default/files/2018-07/2017_tables.pdf",
    2018: "/sites/default/files/2021-11/201810_tables.pdf",
    2019: "/sites/default/files/2021-11/2019_tables.pdf",
    2020: "/sites/default/files/2021-11/2020_tables.pdf",
    2021: "/sites/default/files/2022-05/2021_tables.pdf",
    2022: "/sites/default/files/2023-04/2022_tables_analytiques-v2.pdf",
    2023: "/sites/default/files/2024-04/2023tables.pdf",
    2024: "/sites/default/files/2026-01/202412_tables.pdf",
}


class Lecteur:
    """Requêtes GET espacées d'au moins `INTERVALLE` secondes ; compte les requêtes."""

    def __init__(self, obtenir: Callable[[str], str] | None = None, dormir=time.sleep, entetes=None):
        self._obtenir, self._dormir, self.dernier, self.requetes = obtenir, dormir, 0.0, 0
        self.entetes = ENTETES if entetes is None else entetes

    def get(self, url: str) -> str:
        ecart = time.monotonic() - self.dernier
        if self.requetes and ecart < INTERVALLE:
            self._dormir(INTERVALLE - ecart)
        self.dernier = time.monotonic()
        self.requetes += 1
        if self._obtenir is not None:
            return self._obtenir(url)
        r = requests.get(url, headers=self.entetes, timeout=DELAI)
        r.raise_for_status()
        return r.text


def du_site(adresse: str) -> bool:
    """Adresse HTTPS du site du Conseil (S4, audit du 14/12/2026) : un plan détourné ou erroné n'envoie pas
    la collecte ailleurs."""
    u = urlparse(adresse)
    return u.scheme == "https" and u.hostname == HOTE_CC


def _adresses(xml: str) -> list[str]:
    return [a for e in ET.fromstring(xml).iter(f"{NS}loc") if e.text and du_site(a := e.text.strip())]


def plan_du_site(lecteur: Lecteur) -> list[str]:
    """Adresses du plan du site (index, puis chacune de ses pages), sur le seul site du Conseil."""
    xml = lecteur.get(PLAN)
    pages = _adresses(xml)
    if ET.fromstring(xml).tag == f"{NS}urlset":
        return pages
    adresses = []
    for page in pages:
        adresses += _adresses(lecteur.get(page))
    if not adresses:
        raise ValueError("plan du site vide (format modifié ?)")
    return adresses


def decisions_du_plan(adresses: list[str]) -> dict[tuple[str, str], str]:
    """{(nature, « AAAA-N »): adresse} des pages de décisions DC et QPC rendues depuis 2010 ; décisions
    jointes en « AAAA-N1/N2 »."""
    res = {}
    for a in adresses:
        m = DECISION.search(a)
        if m and int(m.group(1)) >= DEBUT:
            res[(m.group(4), f"{m.group(2)}-{m.group(3).replace('_', '/')}")] = a
    return res


def numeros_connus(paires) -> set[tuple[str, str]]:
    """(nature, « AAAA-N ») de chaque numéro de décisions connues, y compris les décisions jointes
    (« 2017-627/628 » → 2017-627 et 2017-628)."""
    res = set()
    for numero, nature in paires:
        m = re.match(r"(\d{4})-([\d/]+)", numero)
        if m:
            res |= {(nature, f"{m.group(1)}-{n}") for n in m.group(2).split("/") if n}
    return res


def est_connue(cle: tuple[str, str], connues: set[tuple[str, str]]) -> bool:
    """Vrai si l'un des numéros de la décision (nature, « AAAA-N1/N2 ») est déjà en base."""
    nature, numero = cle
    return bool(numeros_connus([(numero, nature)]) & connues)


def tables_des_actualites(html: str, debut: int = DEBUT) -> dict[int, str]:
    """{année: chemin} des tables annuelles liées par une page « actualités » (table cumulée écartée)."""
    res = {}
    for chemin in re.findall(
        r'href="(?:https://www\.conseil-constitutionnel\.fr)?(/sites/default/files/[^"]+\.pdf)"', html
    ):
        nom = chemin.rsplit("/", 1)[-1]
        m = re.match(r"(\d{4})(?!-)", nom)
        if m and int(m.group(1)) >= debut and "tables" in nom:
            res[int(m.group(1))] = chemin
    return res


def deja_gardee(adresse: str, source: str = Source.CC_DECISIONS) -> bool:
    return EnregistrementBrut.objects.filter(source=source, identifiant_source=adresse).exists()


LISTE_MEMBRES = f"{SITE_CC}/les-membres-depuis-1959"
FICHE_MEMBRE = re.compile(r"^https://www\.conseil-constitutionnel\.fr/membres/[a-z0-9-]+$")
FICHES_MEMBRES_NUIT = 100


def fiches_du_plan(adresses: list[str]) -> list[str]:
    """Adresses des fiches des membres (« /membres/… ») du plan du site."""
    return sorted(a for a in adresses if FICHE_MEMBRE.match(a))


def actualites_lues() -> dict[str, str]:
    """{adresse de la page « actualités »: message} des pages déjà lues avec succès."""
    return dict(
        Collecte.objects.filter(source=Source.CC_TABLES, nom_fichier="actualite", statut=Collecte.Statut.OK)
        .order_by("date_collecte")
        .values_list("url", "message")
    )
