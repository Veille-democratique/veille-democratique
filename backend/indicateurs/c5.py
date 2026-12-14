"""C5 : articles censurés parce qu'ils n'avaient pas leur place dans la loi (jalon 2).

Définitions : `docs/jalon2/jalon2-definitions.md` v0.6, § 4 (décisions du porteur des 08 et 11/11/2026).
Unité : l'article de la loi déférée visé au dispositif (décision, article) ; décisions DC sur les lois
ordinaires et organiques depuis le 1er janvier 2010, rattachées à la période de la
décision comme l'indicateur 3.
Le total réunit les trois catégories (cavalier législatif, cavalier financier ou social, entonnoir) ;
un article relevé dans deux catégories compte une fois dans le total et dans chacune de ses catégories.
"""

from collections import defaultdict

from .c1 import DEBUT, wilson

CATEGORIES = ("cavalier", "cavalier_financier", "entonnoir")


def resultats(articles, deferees, periodes_de):
    """`articles` : (clé de la décision, date, catégorie, article) ; `deferees` : {clé: date} des décisions
    sur les lois déférées ; `periodes_de(date)` : liste de (type de période, période), vide hors du champ."""
    arts = defaultdict(lambda: defaultdict(set))  # période → catégorie → {(décision, article)}
    lois = defaultdict(lambda: defaultdict(set))  # période → catégorie → {décision}
    for cle, jour, categorie, article in articles:
        if cle not in deferees or jour < DEBUT:
            continue
        for p in periodes_de(jour):
            for cat in ("total", categorie):
                arts[p][cat].add((cle, article))
                lois[p][cat].add(cle)
    par_periode = defaultdict(set)
    for cle, jour in deferees.items():
        if jour >= DEBUT:
            for p in periodes_de(jour):
                par_periode[p].add(cle)
    lignes = []
    for (ptype, periode), decisions in sorted(par_periode.items()):
        base = {"periode_type": ptype, "periode": periode, "serie": ""}
        lignes.append({**base, "ventilation": "lois_deferees", "numerateur": len(decisions)})
        for cat in ("total", *CATEGORIES):
            lignes.append(
                {**base, "ventilation": f"articles/{cat}", "numerateur": len(arts[(ptype, periode)][cat])}
            )
            k, n = len(lois[(ptype, periode)][cat]), len(decisions)
            lignes.append({**base, "ventilation": f"lois_avec/{cat}", "numerateur": k})
            lignes.append(
                {
                    **base,
                    "ventilation": f"lois_avec/{cat}/part_deferees",
                    "numerateur": k,
                    "denominateur": n,
                    "bornes": wilson(k, n),
                }
            )
    return lignes


def charger() -> tuple[list[tuple], dict]:
    from donnees.models import Censure, DecisionCC, DispositionCensuree

    deferees = {
        d.pk: d.date
        for d in DecisionCC.objects.filter(
            nature="DC", nature_qualifiee__in=["DC03", "DC04"], annexe="", date__gte=DEBUT
        )
    }
    articles = [
        (d.censure.decision_id, d.censure.decision.date, d.censure.motif, d.article)
        for d in DispositionCensuree.objects.filter(
            au_dispositif=True,
            censure__motif__in=[
                Censure.Motif.CAVALIER,
                Censure.Motif.CAVALIER_FINANCIER,
                Censure.Motif.ENTONNOIR,
            ],
        ).select_related("censure__decision")
    ]
    return articles, deferees


def detail(articles, deferees, legislature_de) -> list[dict]:
    """Décisions avec au moins un article censuré (mêmes filtres que `resultats`) : articles par catégorie.

    `legislature_de(date)` : législature de la décision (None hors du champ)."""
    par_decision: defaultdict = defaultdict(lambda: defaultdict(list))
    dates = {}
    for cle, jour, categorie, article in articles:
        if cle not in deferees or jour < DEBUT or legislature_de(jour) is None:
            continue
        dates[cle] = jour
        if article not in par_decision[cle][categorie]:
            par_decision[cle][categorie].append(article)
    return sorted(
        (
            {
                "cle": cle,
                "date": dates[cle],
                "legislature": legislature_de(dates[cle]),
                "articles": {c: cats[c] for c in CATEGORIES if cats.get(c)},
                "total": len({a for c in cats.values() for a in c}),
            }
            for cle, cats in par_decision.items()
        ),
        key=lambda x: (x["date"], x["cle"]),
    )
