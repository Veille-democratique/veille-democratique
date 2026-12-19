# ruff: noqa: E501
"""R1 : arrêts de la Cour européenne des droits de l'homme contre la France (jalon CEDH, étape g ; règles D1 à
D11 de docs/synthese/cedh-definitions.md).

Pas de série enregistrée : la page lit directement deux sources.
- **Tableaux annuels de la Cour** (`StatCedhAnnuelle`, 2010-2025) : la série par année et par article, tant que
  le tableau existe. Il fait foi pour une année close (définitions, § 2).
- **Nos fiches HUDOC** (`ArretCedh`) : chaque arrêt, avec son lien HUDOC (exigé par la Cour), ses articles, son
  statut et son exécution ; et la série de l'année que le tableau de la Cour ne couvre pas encore.

Un arrêt renvoyé en Grande Chambre reste dans la liste, mais sort des comptes (D7). L'historique des fiches se
remplit vers 2010 au rythme de la collecte (50 requêtes par nuit) : pour chaque année, la page dit combien d'arrêts
HUDOC a listés et combien de fiches sont lues.
"""

import datetime as dt
from collections import Counter

from collecte import hudoc
from collecte.models import EnregistrementBrut, Source
from donnees import convention_edh
from donnees.cedh import RESUME
from donnees.models import ArretCedh, StatCedhAnnuelle

DEBUT = hudoc.DEBUT

# Classe de l'arrêt (modèle) → colonne du tableau de la Cour (RESUME)
CLASSES: dict[str, str] = {
    ArretCedh.Categorie.VIOLATION: "violation",
    ArretCedh.Categorie.NON_VIOLATION: "non_violation",
    ArretCedh.Categorie.REGLEMENT: "reglement_radiation",
    ArretCedh.Categorie.AUTRE: "autres_arrets",
}

# Sous-colonnes du tableau de la Cour (intitulés anglais du tableau, traduits) ; les autres colonnes sont des
# articles, nommés par la table unique des libellés (D11)
SOUS_COLONNES = {
    "2_vie": ("2", "privation de la vie"),
    "2_enquete": ("2", "absence d'enquête effective"),
    "3_torture": ("3", "torture"),
    "3_traitement": ("3", "traitements inhumains ou dégradants"),
    "3_enquete": ("3", "absence d'enquête effective"),
    "6_equitable": ("6", "équité de la procédure"),
    "6_duree": ("6", "durée de la procédure"),
    "6_inexecution": ("6", "non-exécution d'une décision de justice"),
}
ORDRE_ARTICLES = [
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "10",
    "11",
    "12",
    "13",
    "14",
    "P1-1",
    "P1-2",
    "P1-3",
    "P7-4",
]


def libelle_colonne(colonne: str) -> str:
    if colonne in SOUS_COLONNES:
        article, precision = SOUS_COLONNES[colonne]
        return f"{convention_edh.libelle(article)} : {precision}"
    if colonne == "2_3_conditionnelle":
        return "articles 2 ou 3 : violation en cas de renvoi du requérant (conditionnelle)"
    if colonne == "autres_articles":
        return "autres articles de la Convention"
    return convention_edh.libelle(colonne)


def _rang(colonne: str) -> tuple:
    article = SOUS_COLONNES.get(colonne, (colonne,))[0]
    if colonne == "2_3_conditionnelle":
        article = "3"
    sous = list(SOUS_COLONNES).index(colonne) if colonne in SOUS_COLONNES else len(SOUS_COLONNES)
    if article in ORDRE_ARTICLES:
        return (ORDRE_ARTICLES.index(article), sous, colonne)
    return (len(ORDRE_ARTICLES), sous, colonne)


def _listes() -> dict[int, int]:
    """Nombre d'arrêts que HUDOC a listés pour chaque année déjà parcourue par la collecte (dernière lecture)."""
    res = {}
    for brut in EnregistrementBrut.objects.filter(
        source=Source.CEDH_ARRETS, est_courant=True, identifiant_source__startswith="liste-"
    ):
        res[int(brut.contenu["annee"])] = len(hudoc.arrets_distincts(brut.contenu["entrees"]))
    return res


def donnees(aujourdhui: dt.date | None = None) -> dict:
    aujourdhui = aujourdhui or dt.date.today()
    tableaux: dict[int, dict] = {}
    sources: dict[int, str] = {}
    for s in StatCedhAnnuelle.objects.all():
        tableaux.setdefault(s.annee, {})[s.colonne] = s.nombre
        sources[s.annee] = s.url_source
    arrets = list(ArretCedh.objects.select_related("execution", "arret_grande_chambre"))
    fiches: dict[int, Counter] = {}
    for a in arrets:
        c = fiches.setdefault(a.date.year, Counter())
        if a.statut == ArretCedh.Statut.RENVOYE:
            c["renvoyes"] += 1
            continue
        c["total"] += 1
        c[CLASSES[a.categorie]] += 1
        if a.statut == ArretCedh.Statut.NON_DEFINITIF:
            c["non_definitifs"] += 1
    listes = _listes()

    annees = []
    for annee in range(DEBUT, aujourdhui.year + 1):
        t = tableaux.get(annee)
        f = fiches.get(annee, Counter())
        base = t if t else f
        annees.append(
            {
                "annee": annee,
                "source": "cour" if t else "fiches",
                "url_tableau": sources.get(annee, ""),
                "en_cours": annee == aujourdhui.year,
                **{k: base.get(k, 0) for k in ("total", *RESUME)},
                "fiches": f["total"],
                "fiches_violation": f["violation"],
                "non_definitifs": f["non_definitifs"],
                "renvoyes": f["renvoyes"],
                "listes": listes.get(annee),
            }
        )

    colonnes = sorted(
        {c for t in tableaux.values() for c in t if c not in RESUME and c != "total"}, key=_rang
    )
    articles = [
        {
            "colonne": c,
            "libelle": libelle_colonne(c),
            "par_annee": {str(a): t[c] for a, t in sorted(tableaux.items()) if c in t},
        }
        for c in colonnes
    ]

    liste = []
    for a in sorted(arrets, key=lambda a: (a.date, a.identifiant_source), reverse=True):
        e = getattr(a, "execution", None)
        liste.append(
            {
                "itemid": a.identifiant_source,
                "url": a.url_source,
                "titre": a.titre,
                "date": a.date,
                "date_introduction": a.date_introduction,
                "numeros_requete": a.numeros_requete,
                "formation": a.formation,
                "categorie": CLASSES[a.categorie],
                "statut": a.statut,
                "grande_chambre": a.arret_grande_chambre.url_source if a.arret_grande_chambre else "",
                "violation_conditionnelle": a.violation_conditionnelle,
                "articles_violes": [
                    {"code": x, "libelle": convention_edh.libelle(x)} for x in a.articles_violes
                ],
                "articles_non_violes": [
                    {"code": x, "libelle": convention_edh.libelle(x)} for x in a.articles_non_violes
                ],
                "execution": None
                if e is None
                else {
                    "url": e.url_source,
                    "close": e.close,
                    "surveillance": e.surveillance,
                    "type_affaire": e.type_affaire,
                    "groupe": e.groupe,
                    "date_definitive": e.date_definitive,
                    "date_resolution_finale": e.date_resolution_finale,
                },
            }
        )
    return {"annees": annees, "articles": articles, "arrets": liste}
