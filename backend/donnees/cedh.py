"""Lecture des fiches HUDOC (arrêts contre la France) et HUDOC-EXEC (exécution), collectées par
collecte/service.collecter_cedh : règles D1 à D10 de docs/synthese/cedh-definitions.md.

Fonctions pures, sans base : la transformation (donnees/transformation/cedh.py) crée les faits."""

import csv
import datetime as dt
import re
from pathlib import Path

from donnees.convention_edh import article

STATS = Path(__file__).resolve().parent / "referentiels" / "cedh_violations_france.csv"
RESUME = ("violation", "non_violation", "reglement_radiation", "autres_arrets")

# Formation, d'après le champ `documentcollectionid2` (« CASELAW;JUDGMENTS;CHAMBER;FRA;FRE »)
FORMATIONS = (("GRANDCHAMBER", "grande chambre"), ("COMMITTEE", "comité"), ("CHAMBER", "chambre"))

# Un arrêt de chambre devient définitif trois mois après son prononcé s'il n'est pas renvoyé devant la
# Grande Chambre (article 44 § 2 de la Convention) ; ceux de comité et de Grande Chambre le sont aussitôt.
DELAI_RENVOI = dt.timedelta(days=92)

# D5 : règlements amiables et radiations, repérés dans la conclusion (la fiche n'a pas de champ dédié)
REGLEMENT = re.compile(r"r[èe]glement amiable|radiation|friendly settlement|struck out", re.IGNORECASE)

# D8 : violation conditionnelle (« il y aurait violation […] en cas de renvoi »)
CONDITIONNELLE = re.compile(
    r"en cas d[e'’] ?(renvoi|expulsion|extradition|éloignement|mise à exécution)|il y aurait violation"
    r"|serait (une )?violation|would (be|constitute|give rise to) a violation|in the event of .{0,30}"
    r"(removal|expulsion|deportation|extradition)",
    re.IGNORECASE,
)


def _articles(champ: str) -> list[str]:
    """« 6;6-1;41 » → ["6", "41"] ramenés à l'article, sans doublon, dans l'ordre (D3)."""
    vus: list[str] = []
    for code in (champ or "").split(";"):
        if code.strip() and (a := article(code)) not in vus:
            vus.append(a)
    return vus


def _date_fr(texte: str) -> dt.date | None:
    """« 03/12/2026 00:00:00 » → date."""
    try:
        return dt.datetime.strptime((texte or "").split()[0], "%d/%m/%Y").date()
    except (ValueError, IndexError):
        return None


def _date_iso(texte: str | None) -> dt.date | None:
    """« 2020-05-30T00:00:00 » → date ; la date vide de HUDOC-EXEC (« 0001-01-01… ») → None."""
    if not texte or texte.startswith("0001-"):
        return None
    try:
        return dt.date.fromisoformat(texte[:10])
    except ValueError:
        return None


def lire_arret(colonnes: dict) -> dict:
    """Champs d'un ArretCedh tirés d'une fiche HUDOC (hors statut, calculé avec les autres arrêts)."""
    collections = (colonnes.get("documentcollectionid2") or "").upper().split(";")
    formation = next((f for code, f in FORMATIONS if code in collections), "chambre")
    violes = [a for a in _articles(colonnes.get("violation", "")) if a != "41"]
    non_violes = [a for a in _articles(colonnes.get("nonviolation", "")) if a not in violes and a != "41"]
    conclusion = colonnes.get("conclusion") or ""
    if violes:
        categorie = "violation"  # D2 : un arrêt mixte est un arrêt de violation
    elif non_violes:
        categorie = "non-violation"
    elif REGLEMENT.search(conclusion):
        categorie = "règlement ou radiation"
    else:
        categorie = "autre"  # D5 : satisfaction équitable seule, révision, interprétation…
    return {
        "numeros_requete": [n.strip() for n in (colonnes.get("appno") or "").split(";") if n.strip()],
        "titre": (colonnes.get("docname") or "").strip(),
        "date": _date_fr(colonnes.get("judgementdate", "")) or _date_iso(colonnes.get("kpdate")),
        "formation": formation,
        "categorie": categorie,
        "articles_violes": violes,
        "articles_non_violes": non_violes,
        "violation_conditionnelle": bool(violes) and bool(CONDITIONNELLE.search(conclusion)),
        "conclusion": conclusion,
        "ecli": (colonnes.get("ecli") or "")[:60],
        "langue": (colonnes.get("languageisocode") or "")[:3],
    }


def statuts(arrets: list[dict], aujourdhui: dt.date, definitifs: set[str] = frozenset()) -> dict[str, tuple]:
    """D7 : statut de chaque arrêt (clé `itemid`) et, pour un arrêt renvoyé, l'itemid de l'arrêt de Grande
    Chambre qui le remplace. Un arrêt de chambre suivi d'un arrêt de Grande Chambre sur une même requête est
    renvoyé ; sinon il est définitif trois mois après son prononcé, ou plus tôt si HUDOC-EXEC donne sa date
    définitive (`definitifs`). Limite : un renvoi accepté dont l'arrêt de Grande Chambre n'est pas encore
    rendu n'est pas visible dans les fiches ; l'arrêt passe « définitif » au bout de trois mois."""
    grandes = [a for a in arrets if a["formation"] == "grande chambre"]
    resultat = {}
    for a in arrets:
        if a["formation"] != "chambre":
            resultat[a["itemid"]] = ("définitif", None)
            continue
        gc = next(
            (
                g
                for g in sorted(grandes, key=lambda g: g["date"])
                if g["date"] > a["date"] and set(g["numeros_requete"]) & set(a["numeros_requete"])
            ),
            None,
        )
        if gc:
            resultat[a["itemid"]] = ("renvoyé", gc["itemid"])
        elif a["itemid"] in definitifs or a["date"] + DELAI_RENVOI <= aujourdhui:
            resultat[a["itemid"]] = ("définitif", None)
        else:
            resultat[a["itemid"]] = ("non définitif", None)
    return resultat


def lire_execution(resultats: list[dict]) -> dict | None:
    """Champs d'une ExecutionCedh tirés des fiches de l'affaire (version française de préférence)."""
    if not resultats:
        return None
    fiche = next((r for r in resultats if r.get("execlanguage") == "FRE"), resultats[0])
    reunions = {r.strip() for r in (fiche.get("execcmmeetingnumber") or "").split(";") if r.strip()}
    code = (fiche.get("execsupervision") or "").upper()
    # codes HUDOC-EXEC : « ENHA » = soutenue ; l'autre code, en « ST… », = standard (le code complet n'est
    # pas écrit ici : il figure dans la liste des termes interdits du dépôt public)
    surveillance = "soutenue" if code == "ENHA" else "standard" if code.startswith("ST") else ""
    return {
        "identifiant_source": fiche.get("execidentifier") or "",
        "close": str(fiche.get("execisclosed")).lower() == "true",
        "surveillance": surveillance,
        "type_affaire": (fiche.get("exectype") or "")[:2],
        "date_definitive": _date_iso(fiche.get("execfinaljudgmentdate")),
        "resolution_finale": (fiche.get("execresolutionnumber") or "")[:40],
        "date_resolution_finale": _date_iso(fiche.get("execfinalresolutiondate")),
        "examens_comite": len(reunions) or None,
    }


def stats(fichier: Path = STATS) -> list[dict]:
    """Cases des tableaux annuels de la Cour (référentiel versionné), contrôlées : pour chaque année, le
    total est la somme des quatre classes d'arrêts."""
    with open(fichier, encoding="utf-8") as f:
        lignes = list(csv.DictReader((ligne for ligne in f if not ligne.startswith("#")), delimiter=";"))
    par_annee: dict[int, dict[str, int]] = {}
    for x in lignes:
        x["annee"], x["nombre"] = int(x["annee"]), int(x["nombre"])
        par_annee.setdefault(x["annee"], {})[x["colonne"]] = x["nombre"]
    for annee, c in par_annee.items():
        if c.get("total") != sum(c.get(k, 0) for k in RESUME):
            raise ValueError(f"Tableau de la Cour {annee} : total différent de la somme des classes")
    return lignes
