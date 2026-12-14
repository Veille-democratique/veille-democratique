"""C1 : lois dont au moins une disposition a été censurée au fond, par famille de normes (jalon 2).

Définitions : `docs/jalon2/jalon2-definitions.md` v0.6, § 2 (décisions du porteur des 08, 10, 11 et
12/11/2026). Unité : la **loi** qui a créé ou rédigé la disposition censurée ; période : celle de sa
promulgation (législature, année parlementaire), depuis le 1er janvier 2010.

- DC : la loi déférée ; une loi censurée en totalité n'est jamais promulguée : elle compte parmi les lois
  déférées (date de la décision), pas parmi les lois promulguées.
- QPC : les lois d'origine des dispositions au dispositif. Deux séries côte à côte (décision du 10/11/2026) :
  QPC dont la décision cite la loi, et la même avec les rattachements probables (historique Légifrance).
  Horizon de 5 ans après la promulgation (« _5ans ») et série complète, avec la mention « incomplet » quand
  des lois de la période n'ont pas encore 5 ans.
- Familles : celles où la censure compte (`donnees.correspondance.familles_comptees`) ; une loi compte dans
  chaque famille d'une de ses censures, les familles ne s'additionnent donc pas ; « toutes » = au moins une
  censure au fond.
- Parts rapportées aux lois promulguées (et aux lois déférées pour la partie DC), avec effectifs et marge à
  95 % de Wilson (décision du 10/11/2026).
"""

import datetime as dt
import math
from collections import defaultdict
from dataclasses import dataclass, field

DEBUT = dt.date(2010, 1, 1)
LEGISLATURES = (13, 14, 15, 16, 17)
HORIZON_QPC_ANS = 5
FAMILLES = ("toutes", "1", "2", "3", "4", "5", "6", "7")
# H : droits et libertés, familles 1, 2, 3 et 5 réunies (définitions § 1 et § 7, décision du 08/11/2026) ;
# une loi y compte dès qu'une de ses censures relève d'une de ces familles (décision du 11/11/2026)
FAMILLES_H = {1, 2, 3, 5}
H = "h"
SERIE_CITE, SERIE_PROBABLES = "decision_cite_loi", "avec_rattachements_probables"
MODES_CITE = {"decision_numero", "decision_date"}
PROBABLE = "historique_legifrance"
MODES_PROBABLES = MODES_CITE | {PROBABLE}


@dataclass(frozen=True)
class LoiC1:
    """Loi de la période ; loi déférée jamais promulguée : `promulguee` faux, date de la décision."""

    cle: str
    date: dt.date
    promulguee: bool = True


@dataclass
class CensureC1:
    nature: str  # « DC » ou « QPC »
    date_decision: dt.date
    familles: set[int]
    lois: list[tuple[str, str]] = field(default_factory=list)  # (clé de la loi, mode de rattachement)
    # détail de la liste des lois (décision, paragraphes, articles par loi) ; sans effet sur le calcul
    info: dict = field(default_factory=dict)


def plus_ans(jour: dt.date, n: int) -> dt.date:
    try:
        return jour.replace(year=jour.year + n)
    except ValueError:  # 29 février
        return jour.replace(year=jour.year + n, day=28)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalle de confiance de Wilson à 95 % d'une proportion k / n (n > 0)."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    demi = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - demi), min(1.0, centre + demi)


def lois_censurees(censures, lois: dict[str, LoiC1]) -> dict[tuple[str, str], dict[str, set[str]]]:
    """{(série, contrôle): {famille: clés des lois}}.

    Séries : « » pour la partie DC seule (unique), SERIE_CITE et SERIE_PROBABLES pour les contrôles qui
    comprennent des QPC. Contrôles : dc, qpc, qpc_5ans, ensemble, ensemble_5ans."""
    res: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for c in censures:
        fams = ["toutes", *(str(f) for f in sorted(c.familles))] + ([H] if c.familles & FAMILLES_H else [])
        for cle, mode in c.lois:
            loi = lois.get(cle)
            if loi is None or loi.date < DEBUT:
                continue
            if c.nature == "DC":
                cibles = [("", "dc")] + [(s, "ensemble") for s in (SERIE_CITE, SERIE_PROBABLES)]
                cibles += [(s, "ensemble_5ans") for s in (SERIE_CITE, SERIE_PROBABLES)]
            else:
                series = [
                    s
                    for s, modes in ((SERIE_CITE, MODES_CITE), (SERIE_PROBABLES, MODES_PROBABLES))
                    if mode in modes
                ]
                a_5_ans = c.date_decision <= plus_ans(loi.date, HORIZON_QPC_ANS)
                cibles = []
                for s in series:
                    cibles += [(s, "qpc"), (s, "ensemble")]
                    if a_5_ans:
                        cibles += [(s, "qpc_5ans"), (s, "ensemble_5ans")]
            for cible in cibles:
                for f in fams:
                    res[cible][f].add(cle)
    return res


CONTROLES = {"": ("dc",), SERIE_CITE: ("qpc", "qpc_5ans", "ensemble", "ensemble_5ans")}
CONTROLES[SERIE_PROBABLES] = CONTROLES[SERIE_CITE]


def resultats(
    censurees, lois: dict[str, LoiC1], deferees: set[str], periodes_de, aujourdhui: dt.date, familles=FAMILLES
):
    """Lignes de résultats (dictionnaires), zéros compris, pour chaque période où des lois existent.

    `periodes_de(loi)` : liste de (type de période, période) de la loi, vide hors du champ."""
    par_periode = defaultdict(set)
    for loi in lois.values():
        if loi.date >= DEBUT:
            for p in periodes_de(loi):
                par_periode[p].add(loi.cle)
    lignes = []
    for (ptype, periode), cles in sorted(par_periode.items()):
        promulguees = {c for c in cles if lois[c].promulguee}
        deferees_p = cles & deferees
        recentes = any(plus_ans(lois[c].date, HORIZON_QPC_ANS) > aujourdhui for c in promulguees)
        base = {"periode_type": ptype, "periode": periode}
        lignes.append(
            {**base, "ventilation": "lois_promulguees", "serie": "", "numerateur": len(promulguees)}
        )
        lignes.append({**base, "ventilation": "lois_deferees", "serie": "", "numerateur": len(deferees_p)})
        for serie, controles in CONTROLES.items():
            for controle in controles:
                incomplet = controle != "dc" and recentes
                for famille in familles:
                    touchees = censurees.get((serie, controle), {}).get(famille, set()) & cles
                    v = f"{controle}/{famille}"
                    commun = {**base, "serie": serie, "incomplet": incomplet}
                    lignes.append({**commun, "ventilation": v, "numerateur": len(touchees)})
                    ratios = [("part_promulguees", len(touchees & promulguees), len(promulguees))]
                    if controle == "dc":
                        ratios.append(("part_deferees", len(touchees), len(deferees_p)))
                    for nom, k, n in ratios:
                        if n:
                            lignes.append(
                                {
                                    **commun,
                                    "ventilation": f"{v}/{nom}",
                                    "numerateur": k,
                                    "denominateur": n,
                                    "bornes": wilson(k, n),
                                }
                            )
    return lignes


def charger():
    """Lois de la période, lois déférées et censures au fond, lues dans la base."""
    from donnees.correspondance import familles_comptees
    from donnees.legifrance import source_affichee
    from donnees.models import Censure, DecisionCC, Loi

    lois = {
        str(lo.pk): LoiC1(str(lo.pk), lo.date_promulgation)
        for lo in Loi.objects.filter(date_promulgation__gte=DEBUT).exclude(
            nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE]
        )
    }
    deferees = set()
    dc = DecisionCC.objects.filter(
        nature="DC", nature_qualifiee__in=["DC03", "DC04"], annexe="", date__gte=DEBUT
    )
    cle_dc = {}
    for d in dc:
        if d.loi_id:
            cle = str(d.loi_id)
        elif d.issue_principale == DecisionCC.Issue.NC_TOTALE:
            # loi censurée en totalité : jamais promulguée, rattachée à la date de la décision
            cle = f"dc:{d.numero}"
            lois[cle] = LoiC1(cle, d.date, promulguee=False)
        else:
            continue  # loi déférée introuvable : alerte de la transformation
        deferees.add(cle)
        cle_dc[d.pk] = cle
    censures = []
    qs = (
        Censure.objects.filter(motif=Censure.Motif.FOND)
        .select_related("decision", "classement__famille_principale")
        .prefetch_related("dispositions__brut_legifrance", "classement__familles_secondaires")
    )
    for c in qs:
        cl = c.classement
        familles = familles_comptees(
            cl.famille_principale.numero, [f.numero for f in cl.familles_secondaires.all()], cl.origine
        )
        if c.decision.nature == "DC":
            liens = [(cle_dc[c.decision_id], "deferee")] if c.decision_id in cle_dc else []
        else:
            liens = [
                (str(d.loi_origine_id), d.mode_rattachement)
                for d in c.dispositions.all()
                if d.au_dispositif and d.loi_origine_id
            ]
        articles, sources = defaultdict(list), defaultdict(list)
        for d in c.dispositions.all():
            if d.au_dispositif:
                cle = cle_dc.get(c.decision_id) if c.decision.nature == "DC" else str(d.loi_origine_id)
                if cle and d.article not in articles[cle]:
                    articles[cle].append(d.article)
                # rattachement probable : source Légifrance à citer (CGU de l'API, art. IX)
                if cle and d.mode_rattachement == PROBABLE:
                    src = source_affichee(d.brut_legifrance)
                    if src and src not in sources[cle]:
                        sources[cle].append(src)
        info = {
            "censure": c.pk,
            "decision": f"{c.decision.numero} {c.decision.nature}",
            "url": c.decision.url_cc,
            "paragraphes": c.paragraphes,
            "articles": dict(articles),
            "legifrance": dict(sources),
            "titre_decision": c.decision.titre,
        }
        censures.append(CensureC1(c.decision.nature, c.decision.date, familles, liens, info))
    return censures, lois, deferees


def appartenances(censurees) -> dict[str, set[str]]:
    """{clé de la loi: {« série|contrôle|famille »}} : cases des résultats où la loi est comptée, lues dans
    les ensembles mêmes du calcul (`lois_censurees`), pour que la liste affichée corresponde aux chiffres."""
    res = defaultdict(set)
    for (serie, controle), par_famille in censurees.items():
        for famille, cles in par_famille.items():
            for cle in cles:
                res[cle].add(f"{serie}|{controle}|{famille}")
    return res


def detail_lois(censures, lois: dict[str, LoiC1], periode_de) -> list[dict]:
    """Lois comptées par C1 et H (au moins une censure au fond depuis 2010), avec leurs censures.

    `periode_de(loi)` : législature de la loi (None hors du champ). Chaque censure donne sa décision, ses
    familles, le mode de rattachement de la loi et, en QPC, si elle tombe dans les 5 ans."""
    comptees = appartenances(lois_censurees(censures, lois))
    par_loi = defaultdict(list)
    for c in censures:
        for cle, mode in c.lois:
            loi = lois.get(cle)
            if loi is None or cle not in comptees:
                continue
            a_5_ans = c.nature == "DC" or c.date_decision <= plus_ans(loi.date, HORIZON_QPC_ANS)
            par_loi[cle].append(
                {
                    "censure": c.info.get("censure", id(c)),
                    "decision": c.info.get("decision", ""),
                    "nature": c.nature,
                    "date": c.date_decision,
                    "url": c.info.get("url", ""),
                    "paragraphes": c.info.get("paragraphes", ""),
                    "articles": c.info.get("articles", {}).get(cle, []),
                    "legifrance": c.info.get("legifrance", {}).get(cle, [])
                    if mode == "historique_legifrance"
                    else [],
                    "familles": sorted(c.familles),
                    "rattachement": mode,
                    "a_5_ans": a_5_ans,
                    "titre_decision": c.info.get("titre_decision", ""),
                }
            )
    res = []
    for cle, cs in par_loi.items():
        loi = lois[cle]
        leg = periode_de(loi)
        if leg is None:
            continue
        # une censure de plusieurs dispositions de la même loi : une ligne par censure et mode de rattachement
        vues, uniques = set(), []
        for x in sorted(cs, key=lambda x: (x["date"], x["decision"], x["paragraphes"])):
            k = (x["censure"], x["rattachement"])
            if k not in vues:
                vues.add(k)
                uniques.append(x)
        res.append(
            {"cle": cle, "legislature": leg, "date": loi.date, "promulguee": loi.promulguee,
             "comptes": sorted(comptees[cle]), "censures": uniques}
        )  # fmt: skip
    return sorted(res, key=lambda x: (x["date"], x["cle"]))


def resultats_h(censurees, lois, deferees, periodes_de, aujourdhui):
    """H : les lignes de C1 pour les familles 1, 2, 3 et 5 réunies, sans le segment de famille
    (« ensemble_5ans/part_promulguees »). Le site publie les séries, sans verdict (décision du 08/11/2026)."""
    lignes = resultats(censurees, lois, deferees, periodes_de, aujourdhui, familles=(H,))
    for ligne in lignes:
        ligne["ventilation"] = ligne["ventilation"].replace(f"/{H}", "")
    return lignes
