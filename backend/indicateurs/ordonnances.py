"""OR (code public G5) : ordonnances de l'article 38 de la Constitution, leur ratification et les
habilitations, par année civile, depuis 2000 (réponses du porteur du 29/11/2026 ; docs/synthese/sources.md,
fiche 2 ; faits : donnees/ordonnances.py).

Ventilations par année :
- `ordonnances` : ordonnances prises sur l'article 38, par année de l'ordonnance ;
- `ratifiees_3_ans` : part de ces ordonnances ratifiées expressément par une loi signée dans les 3 ans
  (année incomplète tant que le délai de 3 ans n'est pas écoulé pour toutes) ;
- `ratifiees` : part ratifiée à la date du calcul, quel que soit le délai ;
- `habilitations` : articles de loi qui autorisent le Gouvernement à prendre des ordonnances, par année de la
  loi ; `lois_habilitation` : lois qui en contiennent au moins un ;
- `ordonnances_74_1`, `ratifiees_3_ans_74_1` : ordonnances de l'article 74-1 (outre-mer), série à part,
  jamais additionnée.
L'année en cours est toujours marquée incomplète.
"""

import datetime as dt
from collections import Counter, defaultdict

from donnees.models import ArticleLoiOrdonnances, Ordonnance

DEBUT = 2000  # réponse 1 du porteur du 29/11/2026
DELAI_ANS = 3  # réponse 2 du porteur du 29/11/2026
PERIODE = "annee"


def charger() -> tuple[list, list]:
    ordonnances = list(
        Ordonnance.objects.filter(date__year__gte=DEBUT, fondement__in=["38", "74-1"]).select_related(
            "ratification"
        )
    )
    habilitations = list(ArticleLoiOrdonnances.objects.filter(habilite=True, loi_date__year__gte=DEBUT))
    return ordonnances, habilitations


def echeance(jour: dt.date) -> dt.date:
    """Fin du délai de ratification retenu : même jour, 3 ans plus tard (29 février → 28 février)."""
    try:
        return jour.replace(year=jour.year + DELAI_ANS)
    except ValueError:
        return jour.replace(year=jour.year + DELAI_ANS, day=28)


def ratifiee_dans_le_delai(o) -> bool:
    loi = o.ratification.loi_date if o.ratification else None
    return loi is not None and loi <= echeance(o.date)


def resultats(ordonnances, habilitations, aujourdhui: dt.date) -> list[dict]:
    annees = range(DEBUT, aujourdhui.year + 1)
    comptes: dict = {a: Counter() for a in annees}
    for o in ordonnances:
        c = comptes.get(o.date.year)
        if c is None:
            continue
        suffixe = "_74_1" if o.fondement == "74-1" else ""
        c[f"ordonnances{suffixe}"] += 1
        c[f"ratifiees_3_ans{suffixe}"] += ratifiee_dans_le_delai(o)
        if not suffixe:
            c["ratifiees"] += o.ratification_id is not None
    lois = defaultdict(set)
    for a in habilitations:
        if (c := comptes.get(a.loi_date.year)) is not None:
            c["habilitations"] += 1
            lois[a.loi_date.year].add(a.loi_cid)
    lignes = []
    for annee, c in comptes.items():
        en_cours = annee == aujourdhui.year
        delai_ouvert = aujourdhui <= echeance(dt.date(annee, 12, 31))
        lignes += [
            _ligne(annee, "ordonnances", c["ordonnances"], None, en_cours),
            _ligne(annee, "ratifiees_3_ans", c["ratifiees_3_ans"], c["ordonnances"], delai_ouvert),
            _ligne(annee, "ratifiees", c["ratifiees"], c["ordonnances"], en_cours),
            _ligne(annee, "habilitations", c["habilitations"], None, en_cours),
            _ligne(annee, "lois_habilitation", len(lois[annee]), None, en_cours),
            _ligne(annee, "ordonnances_74_1", c["ordonnances_74_1"], None, en_cours),
            _ligne(
                annee, "ratifiees_3_ans_74_1", c["ratifiees_3_ans_74_1"], c["ordonnances_74_1"], delai_ouvert
            ),
        ]
    return lignes


def _ligne(annee, ventilation, n, d, incomplet):
    return {
        "periode_type": PERIODE,
        "periode": str(annee),
        "ventilation": ventilation,
        "serie": "",
        "numerateur": n,
        "denominateur": d if d else None,
        "incomplet": incomplet,
    }


def detail(ordonnances) -> list[dict]:
    """Ordonnances de la série (depuis 2000), de la plus récente à la plus ancienne, avec la loi qui les
    ratifie, pour la page et l'export."""
    res = []
    for o in sorted(ordonnances, key=lambda o: (o.date, o.numero), reverse=True):
        r = o.ratification
        res.append(
            {
                "numero": o.numero,
                "date": o.date,
                "date_publication": o.date_publication,
                "nor": o.nor,
                "titre": o.titre,
                "url": o.url_source,
                "fondement": o.fondement,
                "ratifiee_dans_le_delai": ratifiee_dans_le_delai(o),
                "ratification": None
                if r is None
                else {
                    "loi_numero": r.loi_numero,
                    "loi_date": r.loi_date,
                    "loi_titre": r.loi_titre,
                    "article": r.article,
                    "url": r.url_source,
                },
            }
        )
    return res


def detail_habilitations(habilitations) -> list[dict]:
    """Articles de loi qui habilitent le Gouvernement à prendre des ordonnances, du plus récent au plus
    ancien."""
    return [
        {
            "loi_numero": a.loi_numero,
            "loi_date": a.loi_date,
            "loi_titre": a.loi_titre,
            "article": a.article,
            "url": a.url_source,
        }
        for a in sorted(habilitations, key=lambda a: (a.loi_date, a.identifiant_source), reverse=True)
    ]
