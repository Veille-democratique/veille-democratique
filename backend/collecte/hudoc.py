"""Cour européenne des droits de l'homme : arrêts contre la France (HUDOC) et leur exécution (HUDOC-EXEC).

Règles (réponse du greffe du 15/12/2026, décisions du porteur des 16 et 17/12/2026 ; étude
`docs/synthese/etude-sources-europeennes.md`, § 6 bis à 6 quater) :
- usage non commercial, lien direct vers le document HUDOC à côté de toute reprise ;
- pas de collecte en masse : documents lus **un par un**, une requête à la fois, **au moins 2 s** entre deux
  requêtes (`site_cc.Lecteur`) ; **au plus `DOCUMENTS_NUIT` requêtes par nuit**, toutes requêtes comprises ;
- listes des arrêts tirées des **flux RSS** de HUDOC, le moyen prévu par la Cour pour suivre les nouveautés :
  flux des 30 derniers jours chaque nuit, puis un flux par année, de l'année en cours à `DEBUT`, lu une fois ;
- fiche de chaque arrêt lue une fois (`/app/query/results`, un identifiant, `length=1`) ; un arrêt publié en
  français et en anglais n'est lu qu'une fois (version française de préférence, règle D1) ;
- fiche HUDOC-EXEC de chaque arrêt de violation, cherchée par numéro de requête ; sans résultat (arrêt pas
  encore transmis au Comité des Ministres), redemandée après `RELECTURE_EXEC_JOURS` jours ;
- une erreur arrête les requêtes de la nuit, sans nouvelle tentative : reprise la nuit suivante.

Le brut garde tel quel ce que la source publie ; la transformation (étape suivante) en tire ArretCedh et
ExecutionCedh.
"""

import datetime as dt
import email.utils
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET

import requests

HUDOC = "https://hudoc.echr.coe.int"
HUDOC_EXEC = "https://hudoc.exec.coe.int"
DEBUT = 2010  # historique depuis 2010 (décision du porteur du 17/12/2026)
DOCUMENTS_NUIT = 50  # requêtes par nuit au plus (décision du porteur du 17/12/2026)
FLUX_JOURS = 30
RELECTURE_EXEC_JOURS = 30
# En-tête générique de la bibliothèque (« python-requests/… »), pour HUDOC et HUDOC-EXEC seulement : ils
# refusent (403) l'en-tête qui annonce notre collecte, constaté le 17/12/2026 (l'en-tête de curl passe).
# Décision du porteur du 17/12/2026 : en-tête d'outil générique, sans imiter un navigateur ; rythme, volume
# et lien direct restent ceux demandés par le greffe.
ENTETES = {"User-Agent": requests.utils.default_user_agent()}

# Champs de la fiche d'un arrêt (lecture de l'étape a, 15/12/2026)
CHAMPS_ARRET = (
    "itemid,docname,doctype,appno,conclusion,importance,originatingbody,typedescription,kpdate,judgementdate,"
    "respondent,separateopinion,article,violation,nonviolation,documentcollectionid2,languageisocode,ecli"
)
# Champs d'une fiche HUDOC-EXEC (lecture d'essai du 16/12/2026), en minuscules
CHAMPS_EXEC = (
    "execidentifier,exectitle,execappno,execstate,exectype,execisclosed,execsupervision,execjudgmentdate,"
    "execfinaljudgmentdate,execviolationsfromechr,execpaymentstatus,execcmmeetingnumber,"
    "execfinalresolutiondate,execresolutionnumber,execgroup,execmastergroupid,execlanguage"
)
ITEMID = re.compile(r"\b001-\d+\b")
NUMERO_REQUETE = re.compile(r"\b\d{1,6}/\d{2}\b")


def adresse_flux(debut: dt.date, fin: dt.date) -> str:
    """Flux RSS des arrêts contre la France (français ou anglais) rendus entre deux dates comprises : la
    recherche construite sur HUDOC (État défendeur, jamais un mot-clé : étude, § 6 bis)."""
    requete = (
        "contentsitename:ECHR AND (NOT (doctype=PR OR doctype=HFCOMOLD OR doctype=HECOMOLD)) AND "
        '((languageisocode="FRE") OR (languageisocode="ENG")) AND ((respondent="FRA")) AND '
        '((documentcollectionid="JUDGMENTS")) AND '
        f'(kpdate>="{debut:%Y-%m-%d}T00:00:00.0Z" AND kpdate<="{fin:%Y-%m-%d}T23:59:59.0Z")'
    )
    return (
        f"{HUDOC}/app/transform/rss?library=echrfre&query={urllib.parse.quote(requete, safe='():=')}"
        "&sort=&start=0&rankingModelId=11111111-0000-0000-0000-000000000000"
    )


def adresse_fiche(itemid: str) -> str:
    return (
        f"{HUDOC}/app/query/results?query=(itemid:%22{itemid}%22)&select={CHAMPS_ARRET}"
        "&sort=&start=0&length=1"
    )


def adresse_exec(numero_requete: str) -> str:
    return (
        f"{HUDOC_EXEC}/app/query/results?"
        f"query=(execappno:%22{urllib.parse.quote(numero_requete, safe='')}%22)"
        f"&select={CHAMPS_EXEC}&sort=&start=0&length=20"
    )


def lien_public(itemid: str) -> str:
    """Lien direct exigé par la Cour à côté de toute reprise (identifiant stable)."""
    return f"{HUDOC}/fre?i={itemid}"


def lien_exec(identifiant: str) -> str:
    return f"{HUDOC_EXEC}/fre?i={identifiant}"


def lire_flux(xml: str) -> list[dict]:
    """Entrées d'un flux RSS : identifiant, titre, lien, description, date (AAAA-MM-JJ) et numéros de requête
    lus dans la description. Une entrée sans identifiant « 001-… » est ignorée ; un flux qui n'est pas du RSS
    lève une erreur (format modifié)."""
    racine = ET.fromstring(xml)
    canal = racine.find("channel")
    if racine.tag != "rss" or canal is None:
        raise ValueError(f"flux RSS attendu, reçu <{racine.tag}>")
    entrees = []
    for item in canal.iter("item"):
        texte = {
            c: (item.findtext(c) or "").strip() for c in ("title", "link", "description", "pubDate", "guid")
        }
        m = ITEMID.search(texte["link"]) or ITEMID.search(texte["guid"])
        if not m:
            continue
        date = ""
        if texte["pubDate"]:
            try:
                date = email.utils.parsedate_to_datetime(texte["pubDate"]).date().isoformat()
            except (TypeError, ValueError):
                date = ""
        entrees.append(
            {
                "itemid": m.group(0),
                "titre": texte["title"],
                "lien": texte["link"],
                "description": texte["description"],
                "date": date,
                "requetes": sorted(set(NUMERO_REQUETE.findall(texte["description"] + " " + texte["title"]))),
            }
        )
    return entrees


def est_francais(entree: dict) -> bool:
    return entree["titre"].upper().startswith("AFFAIRE")


def arrets_distincts(entrees: list[dict]) -> list[dict]:
    """Une entrée par arrêt (règle D1) : les versions française et anglaise ont les mêmes numéros de requête
    et la même date ; la française est gardée. Sans numéro de requête lisible, l'entrée reste seule (la
    transformation recoupe ensuite avec la fiche). Classées de la plus récente à la plus ancienne."""
    par_arret: dict[tuple, dict] = {}
    for e in entrees:
        cle = (tuple(e["requetes"]), e["date"]) if e["requetes"] else (e["itemid"],)
        garde = par_arret.get(cle)
        if garde is None or (est_francais(e) and not est_francais(garde)):
            par_arret[cle] = e
    return sorted(par_arret.values(), key=lambda e: (e["date"], e["itemid"]), reverse=True)


def lire_reponse(texte: str) -> list[dict]:
    """Colonnes des résultats d'une réponse de `/app/query/results`."""
    donnees = json.loads(texte)
    if not isinstance(donnees, dict) or "results" not in donnees:
        raise ValueError("réponse sans « results » (format modifié ?)")
    return [r.get("columns", {}) for r in donnees["results"]]


def fiches_affaire(lignes: list[dict]) -> list[dict]:
    """Fiches de l'affaire (`execgroup` « MS », en français et en anglais) parmi les résultats d'une recherche
    HUDOC-EXEC par numéro de requête, qui renvoie aussi les documents des réunions du Comité des Ministres
    (`execgroup` « NG » : plans d'action, communications ; constaté le 17/12/2026 sur J.M.B., 9671/15)."""
    return [ligne for ligne in lignes if ligne.get("execgroup") == "MS"]


def violations(colonnes: dict) -> list[str]:
    """Codes du champ `violation` d'une fiche (« 6;6-1 » → ["6", "6-1"])."""
    return [c.strip() for c in (colonnes.get("violation") or "").split(";") if c.strip()]
