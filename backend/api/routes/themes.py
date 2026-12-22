"""Thèmes : lois classées par thème, avec les séries des indicateurs."""

import re
from collections import Counter

from django.http import Http404
from ninja import Router, Schema

from api.commun import (
    _charger_detail_c5,
    _detail_lois,
    _themes,
)
from donnees.models import (
    DecisionCC,
    Loi,
    LoiTheme,
    Theme,
)

router = Router()


class ThemeResume(Schema):
    slug: str
    libelle: str
    lois: int
    lois_49_3: int
    lois_deferees: int
    lois_cavaliers: int
    lois_qpc: int
    lois_qpc_probables: int


def complements_jalon2(detail_c5, detail_c3b) -> tuple[dict, dict]:
    """Ce que le jalon 2 sait d'une loi, pour les pages Thèmes (décision du porteur du 15/11/2026).

    - `cavaliers` {loi : articles distincts censurés comme cavaliers ou pour l'entonnoir}, d'après la liste
      de C5 (total de chaque décision, sommé si une loi en a plusieurs) ;
    - `qpc` {loi : [{decision, date, url, probable}]}, censures au fond en QPC d'après la liste de C3b, une
      ligne par décision ; `probable` : la décision ne désigne pas la loi, le rattachement vient seulement de
      l'historique des articles sur Légifrance (série « avec les rattachements probables »).
    """
    cavaliers: Counter = Counter()
    for x in detail_c5:
        if x.get("loi_id") is not None:
            cavaliers[x["loi_id"]] += x["total"]
    qpc = {}
    for x in detail_c3b:
        par_decision: dict = {}
        for c in x["censures"]:
            ligne = {"decision": c["decision"], "date": c["date"], "url": c["url"], "probable": True}
            d = par_decision.setdefault(c["decision"], ligne)
            d["probable"] &= c["mode"] == "historique_legifrance"
        qpc[x["cle"]] = sorted(par_decision.values(), key=lambda d: (d["date"], d["decision"]))
    return dict(cavaliers), qpc


def _complements_jalon2():
    """`complements_jalon2` sur les listes publiées de C5 et C3b."""
    from indicateurs.c3 import charger_detail_c3b

    c5 = _detail_lois("C5", _charger_detail_c5, avec_lois=False)
    c3b = _detail_lois("C3b", charger_detail_c3b)
    return complements_jalon2(c5, c3b)


@router.get("/themes", response=list[ThemeResume], tags=["thèmes"])
def themes(request):
    """Thèmes attribués par le Sénat, avec le nombre de lois promulguées de la période étudiée (15e-17e)."""
    from donnees.legislatures import Legislatures
    from indicateurs.calcul import LEGISLATURES_JALON

    legs = Legislatures()
    # Mêmes règles que la page d'un thème : au moins un 49.3 sur le texte de la loi ; décision DC hors annexes
    avec_493 = set(
        Loi.objects.filter(dossier__engagements_sur_texte__isnull=False).values_list("id", flat=True)
    )
    deferees = set(DecisionCC.objects.filter(annexe="", loi__isnull=False).values_list("loi_id", flat=True))
    cavaliers, qpc = _complements_jalon2()
    comptes, comptes_493, comptes_def = Counter(), Counter(), Counter()
    comptes_cav, comptes_qpc, comptes_qpc_prob = Counter(), Counter(), Counter()
    for slug, loi_id, jour in LoiTheme.objects.values_list("theme__slug", "loi_id", "loi__date_promulgation"):
        if legs.a_la_date(jour) in LEGISLATURES_JALON:
            comptes[slug] += 1
            comptes_493[slug] += loi_id in avec_493
            comptes_def[slug] += loi_id in deferees
            comptes_cav[slug] += loi_id in cavaliers
            # Deux séries, comme C3b : décision qui cite la loi ; avec les rattachements probables
            comptes_qpc[slug] += any(not c["probable"] for c in qpc.get(loi_id, ()))
            comptes_qpc_prob[slug] += loi_id in qpc
    return [
        {
            "slug": t.slug,
            "libelle": t.libelle,
            "lois": comptes[t.slug],
            "lois_49_3": comptes_493[t.slug],
            "lois_deferees": comptes_def[t.slug],
            "lois_cavaliers": comptes_cav[t.slug],
            "lois_qpc": comptes_qpc[t.slug],
            "lois_qpc_probables": comptes_qpc_prob[t.slug],
        }
        for t in Theme.objects.all()
    ]


@router.get("/themes/{slug}", tags=["thèmes"])
def theme(request, slug: str):
    """Lois d'un thème (période étudiée) et ce que l'observatoire en sait : 49.3, motions, décision DC,
    articles censurés comme cavaliers (C5), censures au fond en QPC (C3b)."""
    from donnees.legislatures import Legislatures
    from indicateurs.calcul import LEGISLATURES_JALON

    t = Theme.objects.filter(slug=slug).first() if re.fullmatch(r"[a-z0-9-]{1,100}", slug) else None
    if t is None:
        raise Http404("Thème inconnu")
    legs = Legislatures()
    cavaliers, qpc = _complements_jalon2()
    lois = (
        Loi.objects.filter(themes_senat__theme=t)
        .select_related("dossier")
        .prefetch_related("themes_senat__theme", "decisions", "dossier__engagements_sur_texte__motions")
        .order_by("-date_promulgation")
    )
    res = []
    for lo in lois:
        if legs.a_la_date(lo.date_promulgation) not in LEGISLATURES_JALON:
            continue
        engagements = list(lo.dossier.engagements_sur_texte.all()) if lo.dossier else []
        # Ordre explicite si une loi a plusieurs décisions (revue n° 5, M3) : la plus ancienne
        decision = min(
            (d for d in lo.decisions.all() if d.annexe == ""), key=lambda d: (d.date, d.numero), default=None
        )
        lien = next((x for x in lo.themes_senat.all() if x.theme_id == t.id), None)
        res.append(
            {
                "numero": lo.numero,
                "titre": lo.titre,
                "date_promulgation": lo.date_promulgation,
                "nature": lo.nature,
                "legislature": legs.a_la_date(lo.date_promulgation),
                "url_legifrance": lo.url_legifrance,
                "url_senat": lien.url_source if lien else "",
                "themes": _themes(lo),
                "engagements_49_3": len(engagements),
                "motions": sum(e.motions.count() for e in engagements),
                "decision": {
                    "numero": decision.numero,
                    "issue": decision.issue_principale,
                    "reserves": decision.reserves,
                    "url": decision.url_cc,
                }
                if decision
                else None,
                "cavaliers": cavaliers.get(lo.id, 0),
                "qpc": qpc.get(lo.id, []),
            }
        )
    return {"slug": t.slug, "libelle": t.libelle, "lois": res}
