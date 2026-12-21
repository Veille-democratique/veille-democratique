"""Serveur MCP de Veille démocratique : six outils en lecture seule sur l'API publique du site.

Décision du porteur du 02/12/2026 (option A) : service Python séparé, qui lit l'API publique en local
(http://127.0.0.1:8000/api) et n'a aucun accès à la base ni aux secrets. Chaque réponse porte la source publique,
l'heure de lecture et les règles de citation du skill (`skill/veille-democratique/SKILL.md`, § 5).

Les adresses de l'API exposées sont fermées par une liste blanche (`JEUX`) : aucune adresse qui écrit (propositions
de mots) ni aucun export volumineux ; les filtres sont vérifiés avant l'appel.
"""
# ruff: noqa: E501 (textes destinés aux modèles : consignes de citation, descriptions des outils)

import datetime as dt
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import Field

API_LOCALE = os.environ.get("VEILLE_API_LOCALE", "http://127.0.0.1:8000/api")
API_PUBLIQUE = "https://veille-democratique.fr/api"
SITE = "https://veille-democratique.fr"
# Taille maximale d'une réponse, en caractères JSON (contexte du modèle ; au-delà, les plus longues listes sont
# raccourcies et la réponse le dit)
LIMITE_CARACTERES = 60_000
# Taille maximale lue depuis l'API locale (garde-fou mémoire, MemoryMax=150M de l'unité systemd) : une réponse
# décodée puis resérialisée par borner() pèse plusieurs fois sa taille en objets Python. La plus grosse réponse
# faisait 707 Ko le 21/12/2026 (/ordonnances) ; S3, audit du 14/12/2026.
LIMITE_OCTETS = 2_000_000
# Délai de l'API locale, qui répond en moins d'une seconde quand elle va bien. Chaque outil tourne dans un fil
# (le SDK confie les fonctions synchrones à anyio.to_thread) : un appel lent n'en bloque pas d'autres, mais
# occupe un fil ; 10 s laissent passer un premier calcul à froid après un import (S3).
DELAI_API = 10

AVERTISSEMENT = (
    "Source : Veille démocratique (veille-democratique.fr), site citoyen non officiel, sans lien avec l'Assemblée "
    "nationale, le Sénat ni le Conseil constitutionnel. Pour citer : nommer le site, donner l'adresse de la source "
    "et la date du calcul quand elle existe (date_calcul) ; reprendre les chiffres tels qu'ils sont publiés, avec "
    "leurs bornes et la mention « incomplet » ; ne jamais prêter au site une interprétation, une comparaison ou un "
    "jugement : le site publie des faits et sa méthode, pas de conclusion. Erreur constatée : "
    "contact@veille-democratique.fr."
)
AVERTISSEMENT_LISTES = (
    " Listes de mots : le classement de chaque occurrence est fait par un modèle de langue (interprétation "
    "automatisée, à présenter comme telle) ; ne compter que la classe « emploi » ; les comptes ne valent que pour "
    "l'hémicycle (un plancher, pas un reflet du débat public) ; ne jamais additionner l'Assemblée et le Sénat ; ce "
    "n'est ni un jugement sur les orateurs ni un verdict."
)

INSTRUCTIONS = (
    "Données de Veille démocratique, site citoyen non officiel d'indicateurs sourcés sur le Parlement français et "
    "le Conseil constitutionnel : engagements de responsabilité (49.3), motions de censure, décisions DC et QPC, "
    "lois censurées, cavaliers législatifs, ordonnances, dissolutions, expressions comptées dans les débats. "
    "Commencer par l'outil catalogue. Chaque réponse porte sa source et les règles de citation : les respecter. "
    + AVERTISSEMENT
)

# Jeux de faits exposés : nom → (adresse de l'API, filtres admis, description)
JEUX: dict[str, tuple[str, frozenset[str], str]] = {
    "engagements": (
        "/engagements",
        frozenset({"legislature", "annee", "session"}),
        "engagements de responsabilité du Gouvernement (article 49, alinéa 3)",
    ),
    "motions": (
        "/motions",
        frozenset({"legislature", "alinea"}),
        "motions de censure (article 49, alinéas 2 et 3)",
    ),
    "historique-49": (
        "/historique-49",
        frozenset({"alinea", "legislature", "annee"}),
        "usages de l'article 49 depuis 1958",
    ),
    "decisions": (
        "/decisions",
        frozenset({"legislature", "nature", "issue"}),
        "décisions DC du Conseil constitutionnel (15e législature et suivantes)",
    ),
    "decisions-depuis-1959": (
        "/conseil-constitutionnel/depuis-1959",
        frozenset({"legislature", "annee", "censure", "nature"}),
        "décisions DC depuis 1959",
    ),
    "cavaliers": (
        "/conseil-constitutionnel/cavaliers",
        frozenset({"legislature", "annee"}),
        "articles censurés comme cavaliers législatifs (indicateur C5)",
    ),
    "reprises": (
        "/conseil-constitutionnel/reprises",
        frozenset({"statut"}),
        "dispositions censurées puis reprises dans une loi",
    ),
    "lois-droits-et-libertes": (
        "/droits-et-libertes/lois",
        frozenset({"legislature"}),
        "lois censurées pour atteinte aux droits et libertés (indicateur H)",
    ),
    "lois-jamais-examinees": (
        "/droits-et-libertes/lois-jamais-examinees",
        frozenset({"annee"}),
        "lois jamais examinées par le Conseil (indicateur C3a)",
    ),
    "lois-censurees-qpc": (
        "/droits-et-libertes/lois-censurees-qpc",
        frozenset({"epoque"}),
        "lois censurées en QPC sans contrôle préalable (indicateur C3b)",
    ),
    "membres-conseil": ("/conseil/membres", frozenset(), "membres du Conseil constitutionnel depuis 2010"),
    "nominations-conseil": (
        "/conseil/nominations",
        frozenset(),
        "membres du Conseil constitutionnel depuis 1959 : autorité de nomination, personne qui l'exerçait, votes des commissions",
    ),
    "votes-nominations-conseil": (
        "/conseil/nominations/votes",
        frozenset(),
        "votes des commissions des lois sur les nominations au Conseil constitutionnel depuis 2010, seuil des trois cinquièmes",
    ),
    "dissolutions": ("/dissolutions", frozenset({"annee", "fondement"}), "dissolutions par décret"),
    "ordonnances": ("/ordonnances", frozenset({"annee", "fondement"}), "ordonnances (article 38 et autres)"),
    "habilitations": (
        "/ordonnances/habilitations",
        frozenset({"annee"}),
        "lois d'habilitation à légiférer par ordonnance",
    ),
    "article-44": ("/article-44", frozenset(), "votes bloqués (article 44, alinéa 3)"),
    "articles-47": (
        "/articles-47",
        frozenset(),
        "budgets mis en vigueur par ordonnance (articles 47 et 47-1)",
    ),
    "procedure-acceleree": (
        "/procedure-acceleree",
        frozenset({"legislature", "annee"}),
        "procédure accélérée",
    ),
    "regimes-exception": (
        "/regimes-exception",
        frozenset({"regime"}),
        "régimes d'exception (état d'urgence…)",
    ),
    "gouvernements": ("/gouvernements", frozenset(), "gouvernements"),
    "traites": ("/traites", frozenset(), "traités"),
    "legislatures": ("/legislatures", frozenset(), "législatures et leurs dates"),
    "themes": ("/themes", frozenset(), "thèmes des lois"),
    "corrections": ("/corrections", frozenset(), "corrections publiées par le site"),
    "collectes": ("/collectes", frozenset(), "dates des dernières collectes des sources"),
}

PERIODES = ("legislature", "annee_parlementaire", "session", "legislature_annee", "legislature_session")
CODE = re.compile(r"^[A-Za-z0-9]{1,8}$")
ADRESSE = re.compile(r"^[a-z0-9-]{1,80}$")
VALEUR = re.compile(r"^[\w ./'’-]{1,60}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

Lire = Callable[[str, dict[str, str]], Any]


def lire_api(chemin: str, params: dict[str, str]) -> Any:
    """GET sur l'API locale ; erreurs de l'API rendues lisibles pour le modèle (ToolError)."""
    adresse = API_LOCALE + chemin + ("?" + urllib.parse.urlencode(params) if params else "")
    requete = urllib.request.Request(
        adresse, headers={"Accept": "application/json", "User-Agent": "veille-mcp"}
    )
    try:
        with urllib.request.urlopen(requete, timeout=DELAI_API) as r:
            corps = r.read(LIMITE_OCTETS + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ToolError(
                f"Rien à cette adresse ({chemin}) : vérifier le code ou l'adresse demandés."
            ) from None
        if e.code in (400, 422):
            raise ToolError(f"Filtre refusé par l'API ({chemin}) : vérifier les valeurs demandées.") from None
        raise ToolError(f"L'API du site a répondu {e.code} : réessayer plus tard.") from None
    except urllib.error.URLError, TimeoutError:
        raise ToolError("L'API du site ne répond pas : réessayer plus tard.") from None
    if len(corps) > LIMITE_OCTETS:
        raise ToolError("Réponse trop volumineuse : préciser les filtres.")
    return json.loads(corps)


def _plus_longue_liste(x: Any, chemin: tuple = ()) -> tuple[tuple, int]:
    meilleur: tuple[tuple, int] = ((), 0)
    if isinstance(x, list):
        meilleur = (chemin, len(x))
        enfants = enumerate(x)
    elif isinstance(x, dict):
        enfants = x.items()
    else:
        return meilleur
    for k, v in enfants:
        c, n = _plus_longue_liste(v, (*chemin, k))
        if n > meilleur[1]:
            meilleur = (c, n)
    return meilleur


def borner(donnees: Any, limite: int = LIMITE_CARACTERES) -> tuple[Any, dict[str, int]]:
    """Raccourcit les plus longues listes jusqu'à tenir dans la limite ; rend les comptes d'origine raccourcis."""
    raccourcis: dict[str, int] = {}
    while len(json.dumps(donnees, ensure_ascii=False, default=str)) > limite:
        chemin, n = _plus_longue_liste(donnees)
        if n <= 1:
            break
        parent = donnees
        for k in chemin[:-1]:
            parent = parent[k]
        cle = "/".join(map(str, chemin)) or "(racine)"
        raccourcis.setdefault(cle, n)
        if chemin:
            parent[chemin[-1]] = parent[chemin[-1]][: n // 2]
        else:
            donnees = donnees[: n // 2]
    return donnees, raccourcis


def reponse(lire: Lire, chemin: str, params: dict[str, str], listes: bool = False) -> dict[str, Any]:
    donnees, raccourcis = borner(lire(chemin, params))
    source = API_PUBLIQUE + chemin + ("?" + urllib.parse.urlencode(params) if params else "")
    r: dict[str, Any] = {
        "source": source,
        "lu_le": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "avertissement": AVERTISSEMENT + (AVERTISSEMENT_LISTES if listes else ""),
        "donnees": donnees,
    }
    if raccourcis:
        r["reponse_raccourcie"] = {
            "listes": {k: f"{n} éléments à l'origine" for k, n in raccourcis.items()},
            "conseil": "Préciser les filtres, ou télécharger l'export CSV complet (adresses /api/export/… du site).",
        }
    return r


def _verifier(valeur: str | None, motif: re.Pattern, nom: str) -> str | None:
    if valeur is None or valeur == "":
        return None
    valeur = str(valeur).strip()
    if not motif.match(valeur):
        raise ToolError(f"Valeur refusée pour « {nom} » : {valeur[:40]!r}.")
    return valeur


def creer_serveur(lire: Lire = lire_api) -> MCPServer:
    serveur = MCPServer(
        name="veille-democratique",
        title="Veille démocratique",
        instructions=INSTRUCTIONS,
        website_url=SITE,
        version="1",
    )
    lecture = ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
    )

    @serveur.tool(annotations=lecture)
    def catalogue() -> dict[str, Any]:
        """Catalogue des indicateurs publiés (code, titre, méthode, version) et des jeux de faits que l'outil
        chercher_faits peut lire. À appeler en premier."""
        r = reponse(lire, "/indicateurs", {})
        r["jeux_de_faits"] = {
            nom: {"description": d, "filtres": sorted(f)} for nom, (_, f, d) in JEUX.items()
        }
        r["pages_de_methode"] = SITE + "/methode/{code en minuscules}"
        return r

    @serveur.tool(annotations=lecture)
    def resultats_indicateur(
        code: Annotated[str, Field(description="Code de l'indicateur, par exemple I1, I2, I3, H, C1, C5")],
        periode_type: Annotated[Literal[PERIODES] | None, Field(description="Type de période")] = None,  # type: ignore[valid-type]
        periode: Annotated[str | None, Field(description="Période : 17, 2024-2025, 17/2024-2025…")] = None,
    ) -> dict[str, Any]:
        """Dernier calcul d'un indicateur : définition, date du calcul, fichiers sources, et valeurs par période et
        par ventilation (valeur, numérateur, dénominateur, bornes, mention « incomplet »)."""
        code = _verifier(code, CODE, "code")
        if not code:
            raise ToolError("Donner le code de l'indicateur (outil catalogue).")
        params = {}
        if periode_type:
            params["periode_type"] = periode_type
        if p := _verifier(periode, VALEUR, "periode"):
            params["periode"] = p
        return reponse(lire, f"/indicateurs/{code.upper()}", params)

    @serveur.tool(annotations=lecture)
    def chercher_faits(
        jeu: Annotated[
            Literal[tuple(JEUX)], Field(description="Jeu de faits (liste dans l'outil catalogue)")
        ],  # type: ignore[valid-type]
        filtres: Annotated[
            dict[str, str] | None,
            Field(description='Filtres admis pour ce jeu, par exemple {"legislature": "17"}'),
        ] = None,
    ) -> dict[str, Any]:
        """Faits sourcés d'un jeu (engagements 49.3, motions, décisions, cavaliers, ordonnances…), chacun avec le
        lien vers sa source primaire. Les filtres admis sont donnés par l'outil catalogue."""
        chemin, admis, _ = JEUX[jeu]
        params = {}
        for cle, valeur in (filtres or {}).items():
            if cle not in admis:
                raise ToolError(
                    f"Filtre « {cle} » non admis pour {jeu} : {', '.join(sorted(admis)) or 'aucun'}."
                )
            if v := _verifier(valeur, VALEUR, cle):
                params[cle] = v
        return reponse(lire, chemin, params)

    @serveur.tool(annotations=lecture)
    def composition(
        chambre: Literal["assemblee", "senat"] = "assemblee",
        date: Annotated[str | None, Field(description="Date AAAA-MM-JJ ; par défaut, aujourd'hui")] = None,
    ) -> dict[str, Any]:
        """Composition de l'Assemblée nationale ou du Sénat par groupe politique, à une date."""
        # l'API demande une date : par défaut, le jour à Paris
        jour = _verifier(date, DATE, "date") or dt.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
        params = {"date": jour}
        return reponse(lire, "/senat/composition" if chambre == "senat" else "/composition", params)

    @serveur.tool(annotations=lecture)
    def listes_de_mots(
        chambre: Literal["assemblee", "senat"] = "assemblee",
        expression: Annotated[
            str | None,
            Field(
                description="Adresse d'une expression (minuscules et tirets, ex. gouvernement-des-juges) ; "
                "sans elle, le résumé de toutes les listes"
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Expressions comptées dans les comptes rendus de la séance publique depuis juin 2017, avec leurs comptes
        par classe (emploi, mise à distance, hors sujet, indécis). Partie moins factuelle : classement automatisé."""
        params = {"chambre": "senat"} if chambre == "senat" else {}
        if e := _verifier(expression, ADRESSE, "expression"):
            return reponse(lire, f"/listes/expressions/{e}", params, listes=True)
        return reponse(lire, "/listes/resume", params, listes=True)

    @serveur.tool(annotations=lecture)
    def extraits(
        liste: Annotated[str, Field(description="Adresse de la liste (outil listes_de_mots)")],
        chambre: Literal["assemblee", "senat"] = "assemblee",
        expression: Annotated[
            str | None,
            Field(
                description="Expression de la liste, en toutes lettres (gouvernement des juges) "
                "ou par son adresse (gouvernement-des-juges)"
            ),
        ] = None,
        classe: Annotated[
            str | None, Field(description="Classe : emploi, mise_a_distance, hors_sujet, indecis")
        ] = None,
        legislature: Annotated[str | None, Field(description="Législature, par exemple 17")] = None,
        annee: Annotated[str | None, Field(description="Année, par exemple 2025")] = None,
        page: Annotated[int, Field(ge=1, le=10_000, description="Page de 50 extraits")] = 1,
    ) -> dict[str, Any]:
        """Extraits classés des débats pour une liste de mots, avec la justification du classement et le lien vers le
        compte rendu. Par pages de 50."""
        params = {"liste": _verifier(liste, ADRESSE, "liste") or "", "page": str(page)}
        for nom, cle, valeur in (
            ("expression", "expr", expression),
            ("classe", "classe", classe),
            ("legislature", "leg", legislature),
            ("annee", "annee", annee),
        ):
            if v := _verifier(valeur, VALEUR, nom):
                params[cle] = v
        if chambre == "senat":
            params["chambre"] = "senat"
        return reponse(lire, "/listes/extraits", params, listes=True)

    return serveur
