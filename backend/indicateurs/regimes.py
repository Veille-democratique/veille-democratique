"""RE (code public G6) : régimes d'exception, état d'urgence (loi n° 55-385 du 3 avril 1955) et état d'urgence
sanitaire (code de la santé publique), en deux séries jamais additionnées, depuis 1990 (réponses du porteur du
30/11/2026 ; docs/synthese/sources.md, fiche 3 ; faits : donnees/regimes.py).

Règle des épisodes, écrite le 30/11/2026 avant le premier calcul :
- chaque **déclaration** ouvre une période, de son début (« à compter du … », sinon la publication) à sa
  fin écrite (« jusqu'au … », durée), sinon à la durée légale : 12 jours pour l'état d'urgence (article 2
  de la loi de 1955), un mois pour l'état d'urgence sanitaire (article L. 3131-13 du code de la santé
  publique) ;
- une **prorogation** repousse la fin des déclarations qu'elle cite, directement ou par une prorogation
  antérieure qu'elle cite ; si elle n'en cite aucune, celles du même régime en cours à la date du texte.
  La fin retenue est la plus tardive ; le territoire de la période devient celui de la prorogation, s'il
  est écrit ;
- une **fin** (« il est mis fin ») arrête, la veille de sa date d'effet, les déclarations qu'elle cite ;
  si elle n'en cite aucune, celles du même régime en cours dont **tous** les lieux du territoire sont
  nommés dans la phrase (une fin pour une partie du territoire n'arrête pas la période) ;
- les périodes d'un même régime qui se chevauchent ou se suivent forment un **épisode** ;
- **jours par an** : jours de l'année couverts par au moins une période du régime, sur tout ou partie du
  territoire (le territoire est écrit à chaque épisode, jamais additionné en « jours-territoires ») ;
- année en cours, ou année d'un épisode encore ouvert, marquée incomplète.
"""

import datetime as dt
import re
from collections import Counter

from donnees.models import ActeRegimeException
from donnees.regimes import ajouter

DEBUT = 1990  # réponse 3 du porteur du 30/11/2026
PERIODE = "annee"
REGIMES = ("urgence", "sanitaire")
DUREE_LEGALE = {"urgence": (12, "jours"), "sanitaire": (1, "mois")}
# lieux nommés dans un territoire : « La Réunion », « Saint-Martin », « Nouvelle-Calédonie », « Guyane »…
_LIEU = re.compile(r"\b(?:La\s+|Saint-|Nouvelle-|Polynésie\s+)?[A-ZÉ][\wéèàô-]+")
_PAS_LIEU = {"Corse", "République", "État", "Etat", "Il", "La", "Le", "Les"}


def lieux(territoire: str) -> set[str]:
    trouves = {m.group(0) for m in _LIEU.finditer(territoire)}
    return {x for x in trouves if x not in _PAS_LIEU}


def charger():
    return list(
        ActeRegimeException.objects.filter(date__year__gte=DEBUT).order_by("date", "identifiant_source")
    )


def _jour(a):
    return a.debut or a.date_publication or a.date


def periodes(actes) -> list[dict]:
    """Périodes ouvertes par les déclarations, prorogées et arrêtées selon la règle du module."""
    res = []
    par_numero: dict = {}
    for a in sorted(actes, key=lambda a: (a.date or dt.date.min, a.identifiant_source)):
        if a.acte == "declaration":
            debut = _jour(a)
            if debut is None:
                continue
            fin = a.fin or ajouter(debut, *DUREE_LEGALE[a.regime])
            p = {
                "regime": a.regime, "debut": debut, "fin": fin, "territoire": a.territoire,
                "textes": [a], "numeros": {a.numero},
            }  # fmt: skip
            res.append(p)
            par_numero.setdefault(a.numero, []).append(p)
            continue
        cites = [p for n in a.cites for p in par_numero.get(n, []) if p["regime"] == a.regime]
        cites = list({id(p): p for p in cites}.values())
        if a.acte == "prorogation":
            if not cites:
                cites = [p for p in res if p["regime"] == a.regime and p["debut"] <= a.date <= p["fin"]]
            for p in cites:
                if a.fin and a.fin > p["fin"]:
                    p["fin"] = a.fin
                    p["territoire"] = a.territoire or p["territoire"]
                p["textes"].append(a)
                p["numeros"].add(a.numero)
                par_numero.setdefault(a.numero, []).append(p)
        elif a.acte == "fin":
            effet = _jour(a)
            if effet is None:
                continue
            if not cites:
                cites = [
                    p
                    for p in res
                    if p["regime"] == a.regime
                    and p["debut"] <= effet <= p["fin"]
                    and lieux(p["territoire"])
                    and lieux(p["territoire"]) <= {x for x in lieux(a.phrase)}
                ]
            for p in cites:
                p["fin"] = min(p["fin"], effet - dt.timedelta(days=1))
                p["textes"].append(a)
    return res


def episodes(periodes_) -> list[dict]:
    """Périodes d'un même régime qui se chevauchent ou se suivent, réunies."""
    res: list = []
    for p in sorted(periodes_, key=lambda p: (p["regime"], p["debut"])):
        e = res[-1] if res else None
        if e and e["regime"] == p["regime"] and p["debut"] <= e["fin"] + dt.timedelta(days=1):
            e["fin"] = max(e["fin"], p["fin"])
            e["periodes"].append(p)
        else:
            res.append({"regime": p["regime"], "debut": p["debut"], "fin": p["fin"], "periodes": [p]})
    return res


def jours_par_an(episodes_, regime: str, annee: int, aujourdhui: dt.date) -> int:
    debut_an, fin_an = dt.date(annee, 1, 1), min(dt.date(annee, 12, 31), aujourdhui)
    n = 0
    for e in episodes_:
        if e["regime"] != regime:
            continue
        d, f = max(e["debut"], debut_an), min(e["fin"], fin_an)
        if d <= f:
            n += (f - d).days + 1
    return n


def resultats(actes, aujourdhui: dt.date) -> list[dict]:
    eps = episodes(periodes(actes))
    lignes = []
    for annee in range(DEBUT, aujourdhui.year + 1):
        for regime in REGIMES:
            ouvert = any(
                e["regime"] == regime and e["fin"] >= aujourdhui and e["debut"].year <= annee for e in eps
            )
            incomplet = annee == aujourdhui.year or ouvert
            textes = Counter(a.acte for a in actes if a.regime == regime and a.date and a.date.year == annee)
            lignes += [
                _ligne(annee, f"jours_{regime}", jours_par_an(eps, regime, annee, aujourdhui), incomplet),
                _ligne(annee, f"declarations_{regime}", textes["declaration"], incomplet),
                _ligne(
                    annee,
                    f"prorogations_{regime}",
                    len(
                        {
                            a.texte_cid
                            for a in actes
                            if a.regime == regime
                            and a.acte == "prorogation"
                            and a.date
                            and a.date.year == annee
                        }
                    ),
                    incomplet,
                ),  # fmt: skip
            ]
    return lignes


def _ligne(annee, ventilation, n, incomplet):
    return {
        "periode_type": PERIODE,
        "periode": str(annee),
        "ventilation": ventilation,
        "serie": "",
        "numerateur": n,
        "denominateur": None,
        "incomplet": incomplet,
    }


SANS_TERRITOIRE = "ensemble du territoire (aucune restriction écrite dans la déclaration)"


def territoires(textes) -> list[str]:
    """Territoires écrits dans les textes d'un épisode, déclarations d'abord ; une déclaration qui n'en écrit
    aucun vaut pour l'ensemble du territoire."""
    ordre = {"declaration": 0, "prorogation": 1, "fin": 2}
    res = []
    for a in sorted(textes, key=lambda a: (ordre[a.acte], a.date or dt.date.min)):
        if a.acte == "fin":
            continue
        t = a.territoire or (SANS_TERRITOIRE if a.acte == "declaration" else "")
        if t and t not in res:
            res.append(t)
    return res


def detail(actes, aujourdhui: dt.date) -> list[dict]:
    """Épisodes depuis 1990, du plus récent au plus ancien, avec leurs périodes et leurs textes, pour la page
    et l'export."""
    res = []
    for e in sorted(episodes(periodes(actes)), key=lambda e: e["debut"], reverse=True):
        textes = {a.identifiant_source: a for p in e["periodes"] for a in p["textes"]}
        res.append(
            {
                "regime": e["regime"],
                "debut": e["debut"],
                "fin": e["fin"],
                "en_cours": e["fin"] >= aujourdhui,
                "jours": (min(e["fin"], aujourdhui) - e["debut"]).days + 1,
                "territoires": territoires(textes.values()),
                "textes": [
                    {
                        "acte": a.acte,
                        "nature": a.nature,
                        "numero": a.numero,
                        "date": a.date,
                        "titre": a.titre,
                        "article": a.article,
                        "debut": a.debut,
                        "fin": a.fin,
                        "territoire": a.territoire,
                        "url": a.url_source,
                    }
                    for a in sorted(
                        textes.values(), key=lambda a: (a.date or dt.date.min, a.identifiant_source)
                    )
                ],
            }
        )
    return res
