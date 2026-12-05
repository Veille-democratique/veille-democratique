"""Nominations au Conseil constitutionnel depuis 1959, lues sur le site du Conseil (étude du 05/12/2026,
docs/synthese/etude-nominations-conseil.md ; réponses du porteur : depuis 1959, rubriques du Conseil telles
qu'il les écrit, nom de la personne qui exerçait l'autorité de nomination).

- page « Les membres depuis 1959 » : un bloc par membre (nom, « En fonction du … au … », « Nommé le … par … »,
  observation) ;
- fiche du membre : rubriques titrées (« Formation », « Carrière », et parfois des sous-rubriques
  « Mandats parlementaires », « Fonctions gouvernementales »…), chacune une liste de lignes, gardées telles
  quelles et dans l'ordre ; les fiches anciennes n'ont souvent qu'une rubrique « Carrière » ;
- personne qui exerçait l'autorité : fichier versionné `referentiels/autorites_nomination.csv`.
"""

import csv
import datetime as dt
import html as html_lib
import re
import unicodedata
from pathlib import Path

SITE = "https://www.conseil-constitutionnel.fr"
LISTE = f"{SITE}/les-membres-depuis-1959"
AUTORITES = Path(__file__).resolve().parent / "referentiels" / "autorites_nomination.csv"
VOTES = Path(__file__).resolve().parent / "referentiels" / "votes_nominations_conseil.csv"
ECART_VOTE_NOMINATION = 30  # jours au plus entre le vote d'une commission et la nomination, avant ou après
# date de lecture du fichier des autorités : au-delà, une personne « en fonction » n'est plus sûre (une
# nomination plus récente reste sans titulaire, signalée par la transformation, jusqu'à la mise à jour)
AUTORITES_LUES_LE = dt.date(2026, 12, 5)
MOIS = {
    m: i
    for i, m in enumerate(
        "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(), 1
    )
}
DATE = re.compile(r"(?:le\s+)?(1er|\d{1,2})?\s*(" + "|".join(MOIS) + r")\s+(\d{4})", re.I)
FICHE = re.compile(r"^/membres/[a-z0-9-]+$")
# rubriques de fin de fiche sans rapport avec le parcours (distinctions, ouvrages) : gardées aussi, le Conseil
# les écrit ; la page les montre repliées


def _texte(fragment: str) -> str:
    t = re.sub(r"<br\s*/?>", " ", fragment)
    t = html_lib.unescape(re.sub(r"<[^>]+>", "", t)).replace(" ", " ")
    return re.sub(r"\s+", " ", t).strip()


def lire_date(texte: str) -> dt.date | None:
    """Première date en toutes lettres du texte (« 5 mars 1959 », « 1er mars 1962 ») ; mois seul : le 1er."""
    m = DATE.search(texte or "")
    if not m:
        return None
    jour = 1 if not m.group(1) or m.group(1) == "1er" else int(m.group(1))
    return dt.date(int(m.group(3)), MOIS[m.group(2).lower()], jour)


def _champ(nom: str, bloc: str) -> str:
    m = re.search(r"field--name-field-" + nom + r"\b[^>]*>(.*?)</div>", bloc, re.S)
    return _texte(m.group(1)) if m else ""


def lire_liste(page: str) -> list[dict]:
    """Membres de la page « Les membres depuis 1959 », dans l'ordre de la page."""
    res = []
    for bloc in re.split(r"<article\b(?=[^>]*node--type-membre)", page)[1:]:
        lien = re.search(r'href="(/membres/[^"]+)"', bloc)
        titre = re.search(r'class="title"[^>]*>(.*?)</div>', bloc, re.S)
        if not lien or not titre:
            continue
        fonction, nomination = _champ("texte-fonction", bloc), _champ("texte-nomination", bloc)
        debut = re.search(r"\b(?:du|de|depuis)\s+(.*?)(?:\s+au\s+|$)", fonction)
        fin = re.search(r"\s+au\s+(.*)$", fonction)
        de_droit = "membre de droit" in nomination.lower()
        autorite = re.search(r"par l[ae] présidente? (de la République|du Sénat|de l['’]Assemblée nationale)",
                             nomination, re.I)  # fmt: skip
        res.append(
            {
                "chemin": lien.group(1),
                "nom": _texte(titre.group(1)),
                "qualite": "de_droit" if de_droit else "nomme",
                "autorite": "" if de_droit or not autorite else _autorite(autorite.group(1)),
                "date_nomination": None if de_droit else lire_date(nomination),
                "date_debut": lire_date(debut.group(1)) if debut else None,
                "date_fin": lire_date(fin.group(1)) if fin else None,
                "texte_fonction": fonction,
                "texte_nomination": nomination,
                "observation": _champ("observation", bloc),
            }
        )
    return res


def _autorite(texte: str) -> str:
    """« de l’Assemblée Nationale » → « Président de l'Assemblée nationale » (forme du référentiel)."""
    t = texte.replace("’", "'").lower()
    return {"de la république": "Président de la République", "du sénat": "Président du Sénat"}.get(
        t, "Président de l'Assemblée nationale"
    )


def lire_fiche(page: str) -> list[dict]:
    """Rubriques du parcours : [{rubrique, sous_rubrique, lignes}] dans l'ordre de la fiche."""
    m = re.search(r'field--name-field-texte(?=[\s"])[^>]*>(.*?)</div>', page, re.S)
    if not m:
        return []
    res, rubrique, sous = [], "", ""
    for balise, contenu in re.findall(r"<(h2|h3|li|p)\b[^>]*>(.*?)</\1>", m.group(1), re.S):
        t = _texte(contenu)
        if not t:
            continue
        if balise == "h2":
            rubrique, sous = t, ""
        elif balise == "h3":
            sous = t
        else:
            if not res or (res[-1]["rubrique"], res[-1]["sous_rubrique"]) != (rubrique, sous):
                res.append({"rubrique": rubrique, "sous_rubrique": sous, "lignes": []})
            res[-1]["lignes"].append(t)
    return res


def autorites(fichier: Path = AUTORITES) -> list[dict]:
    with open(fichier, encoding="utf-8") as f:
        lignes = [x for x in csv.DictReader(f, delimiter=";") if not x["autorite"].startswith("#")]
    for x in lignes:
        x["debut"] = dt.date.fromisoformat(x["debut"])
        x["fin"] = dt.date.fromisoformat(x["fin"]) if x["fin"] else None
    return lignes


def titulaire(autorite: str, jour: dt.date | None, liste: list[dict]) -> str:
    """Personne qui exerçait l'autorité ce jour-là (intérim compris) ; vide si inconnue."""
    if not autorite or jour is None:
        return ""
    for x in liste:
        fin = x["fin"] or AUTORITES_LUES_LE
        if x["autorite"] == autorite and x["debut"] <= jour <= fin:
            return x["nom"]
    return ""


def votes(fichier: Path = VOTES) -> list[dict]:
    """Votes des commissions des lois (référentiel versionné, relevé le 05/12/2026). Nombres vides : audition
    sans vote (février 2010)."""
    with open(fichier, encoding="utf-8") as f:
        lignes = [x for x in csv.DictReader(f, delimiter=";") if not x["nom"].startswith("#")]
    for x in lignes:
        x["date"] = dt.date.fromisoformat(x["date"])
        for k in ("votants", "blancs_nuls", "exprimes", "pour", "contre"):
            x[k] = int(x[k]) if x[k] else None
        if x["votants"] is not None and not (
            x["votants"] == x["blancs_nuls"] + x["exprimes"] and x["exprimes"] == x["pour"] + x["contre"]
        ):
            raise ValueError(f"Vote incohérent : {x['nom']} ({x['chambre']}, {x['date']})")
    return lignes


def cle_nom(nom: str) -> str:
    """« Jacques MÉZARD » et « Jacques Mézard » → même clé (sans accents, casse ni ponctuation)."""
    t = unicodedata.normalize("NFD", nom)
    return re.sub(r"[^a-z]", "", "".join(c for c in t if not unicodedata.combining(c)).lower())


def nomination_du_vote(vote: dict, nominations: list) -> object | None:
    """Nomination à laquelle le vote se rapporte : même personne, nommée à 30 jours au plus du vote, avant ou
    après. Avant : la page des membres du Conseil date du 12 février 2013 les nominations de Nicole Belloubet
    et de Nicole Maestracci, votées le 20 (décisions du Journal officiel des 20 au 22 février). Aucune pour le
    nouveau mandat de Claire Bazy Malaurie (2013), que la page des membres ne distingue pas."""
    proches = [
        n
        for n in nominations
        if cle_nom(n.nom) == cle_nom(vote["nom"])
        and n.date_nomination
        and abs((n.date_nomination - vote["date"]).days) <= ECART_VOTE_NOMINATION
    ]
    return min(proches, key=lambda n: abs((n.date_nomination - vote["date"]).days), default=None)
