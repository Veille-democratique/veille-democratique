"""C3a et C3b : lois jamais examinées par le Conseil ; lois censurées en QPC sans contrôle préalable.

Définitions : `docs/jalon2/jalon2-definitions.md` v0.6, § 3 (décisions du porteur des 09, 10 et 11/11/2026).
Lois déférées : `donnees.SaisineDC` (CONSTIT depuis 1959 et liste du Sénat, qui se complètent) ; lois
désignées par les QPC : `donnees.LoiCiteeQPC` (décision du porteur du 14/11/2026).

- C3a : lois ordinaires promulguées depuis 2010 (lois de finances et de financement de la sécurité sociale
  comprises ; lois organiques, traités et lois constitutionnelles exclus), par année de promulgation. Examinée
  en QPC : la décision cite la loi (borne haute) ; seconde série, toute loi seulement visée comptée aussi
  (écart publié). Horizon de 5 ans après la promulgation (« _5ans ») et série complète, marquées « incomplet »
  quand des lois de la période n'ont pas encore 5 ans.
- C3b : lois dont une disposition a été censurée au fond en QPC, par époque de la loi ; catégories : jamais
  déférée, déférée et disposition non examinée, déférée puis changement des circonstances. Ratio principal sur
  les QPC qui citent la loi ; second chiffre avec les rattachements probables (historique Légifrance).
  Ordonnances comptées à part, hors des séries par époque.
"""

from collections import defaultdict

from .c1 import (
    DEBUT,
    HORIZON_QPC_ANS,
    MODES_CITE,
    MODES_PROBABLES,
    SERIE_CITE,
    SERIE_PROBABLES,
    plus_ans,
    wilson,
)

SERIE_VISEES = "avec_lois_visees"
MODES_VISEES = MODES_CITE | {"visa"}
ENSEMBLE = "ensemble"
EPOQUES = ("avant_1959", "1959_1974", "1974_2009", "depuis_2010")


def _part(base, ventilation, k, n, **extra):
    return {
        **base,
        **extra,
        "ventilation": ventilation,
        "numerateur": k,
        "denominateur": n,
        "bornes": wilson(k, n),
    }


def examinee_en_qpc(date_loi, citations_loi, modes, a_5_ans) -> bool:
    """La loi est examinée en QPC : une décision la désigne (mode de la série), dans les 5 ans si demandé."""
    limite = plus_ans(date_loi, HORIZON_QPC_ANS)
    return any(m in modes and (not a_5_ans or j <= limite) for j, m in citations_loi)


SERIES_C3A = ((SERIE_CITE, MODES_CITE), (SERIE_VISEES, MODES_VISEES))


def statut_c3a(date_loi, deferee, citations_loi) -> dict[str, str]:
    """{« série|horizon »: « dc », « qpc » ou « jamais »} (horizon « 5ans » ou « » : à la date du calcul) ;
    mêmes règles que `resultats_c3a` (liste des lois, 14/11/2026)."""
    res = {}
    for serie, modes in SERIES_C3A:
        for suffixe, a_5_ans in (("", False), ("5ans", True)):
            qpc = examinee_en_qpc(date_loi, citations_loi, modes, a_5_ans)
            res[f"{serie}|{suffixe}"] = "dc" if deferee else "qpc" if qpc else "jamais"
    return res


def resultats_c3a(lois, deferees, citations, aujourdhui):
    """`lois` : {clé: date de promulgation} ; `deferees` : clés des lois déférées ; `citations` : {clé:
    [(date de la décision QPC, mode)]}. Lignes par année de promulgation et pour l'ensemble."""
    par_periode = defaultdict(set)
    for cle, jour in lois.items():
        if jour >= DEBUT:
            par_periode[("annee_promulgation", str(jour.year))].add(cle)
            par_periode[("annee_promulgation", ENSEMBLE)].add(cle)

    def examinee_qpc(cle, modes, a_5_ans):
        return examinee_en_qpc(lois[cle], citations.get(cle, ()), modes, a_5_ans)

    lignes = []
    for (ptype, periode), cles in sorted(par_periode.items()):
        base = {"periode_type": ptype, "periode": periode, "serie": ""}
        dc = cles & deferees
        incomplet = any(plus_ans(lois[c], HORIZON_QPC_ANS) > aujourdhui for c in cles)
        lignes.append({**base, "ventilation": "lois", "numerateur": len(cles)})
        lignes.append(_part(base, "examinees_dc", len(dc), len(cles)))
        for serie, modes in SERIES_C3A:
            for suffixe, a_5_ans in (("", False), ("_5ans", True)):
                qpc_seul = {c for c in cles - dc if examinee_qpc(c, modes, a_5_ans)}
                jamais = cles - dc - qpc_seul
                commun = {**base, "serie": serie, "incomplet": incomplet}
                lignes.append(
                    {
                        **commun,
                        "ventilation": f"examinees_qpc_seulement{suffixe}",
                        "numerateur": len(qpc_seul),
                    }
                )
                lignes.append(_part(commun, f"jamais{suffixe}", len(jamais), len(cles)))
    return lignes


SERIES_C3B = ((SERIE_CITE, MODES_CITE), (SERIE_PROBABLES, MODES_PROBABLES))


def lois_c3b(dispositions, modes) -> tuple[set, set]:
    """(lois censurées en QPC dans la série, lois dont une censure suit un changement des circonstances)."""
    lois, changement = set(), set()
    for _dec, loi, mode, _ordo, chgt in dispositions:
        if loi is not None and mode in modes:
            lois.add(loi)
            if chgt:
                changement.add(loi)
    return lois, changement


def categorie_c3b(loi, deferees, changement) -> str:
    """« jamais_deferees », « deferees_changement_circonstances » ou « deferees_non_examinee »."""
    if loi not in deferees:
        return "jamais_deferees"
    return "deferees_changement_circonstances" if loi in changement else "deferees_non_examinee"


def resultats_c3b(dispositions, epoque_de, deferees):
    """`dispositions` : (clé de la décision, clé de la loi ou None, mode, ordonnance, changement des
    circonstances) des censures au fond en QPC ; `epoque_de` : {clé de la loi: époque}."""
    lignes = []
    for serie, modes in SERIES_C3B:
        lois, changement = lois_c3b(dispositions, modes)
        par_periode = defaultdict(set)
        for loi in lois:
            par_periode[("epoque_loi", epoque_de[loi])].add(loi)
            par_periode[("epoque_loi", ENSEMBLE)].add(loi)
        for (ptype, periode), cles in sorted(par_periode.items()):
            base = {"periode_type": ptype, "periode": periode, "serie": serie}
            jamais = cles - deferees
            chgt = (cles & deferees) & changement
            lignes.append({**base, "ventilation": "lois_censurees", "numerateur": len(cles)})
            lignes.append(_part(base, "jamais_deferees", len(jamais), len(cles)))
            lignes.append(
                {
                    **base,
                    "ventilation": "deferees_non_examinee",
                    "numerateur": len(cles & deferees) - len(chgt),
                }
            )
            lignes.append(
                {**base, "ventilation": "deferees_changement_circonstances", "numerateur": len(chgt)}
            )
        # hors des séries par époque : QPC dont aucune disposition n'est rattachée à une loi de la série
        avec_loi = {dec for dec, loi, mode, _o, _c in dispositions if loi is not None and mode in modes}
        ordonnance = {dec for dec, _l, _m, ordo, _c in dispositions if ordo} - avec_loi
        toutes = {dec for dec, *_ in dispositions}
        base = {"periode_type": "epoque_loi", "periode": ENSEMBLE, "serie": serie}
        lignes.append({**base, "ventilation": "qpc_ordonnance", "numerateur": len(ordonnance)})
        lignes.append(
            {**base, "ventilation": "qpc_sans_loi", "numerateur": len(toutes - avec_loi - ordonnance)}
        )
    return lignes


# Saisine sans examen de la loi : irrecevable (2024-870 et 2024-871 DC, loi 2024-850) ou Conseil incompétent
# (lois constitutionnelles) ; la loi ne compte ni comme déférée ni comme examinée (14/11/2026)
SANS_EXAMEN = r"irrecevab|incomp[ée]ten"


def lois_deferees():
    """Clés des lois déférées au Conseil et examinées par lui (`SaisineDC`, CONSTIT et Sénat)."""
    from donnees.models import SaisineDC

    return set(SaisineDC.objects.exclude(solution__iregex=SANS_EXAMEN).values_list("loi_id", flat=True))


def charger_c3a() -> tuple[dict, set, dict]:
    from donnees.models import Loi, LoiCiteeQPC

    lois = {
        lo.pk: lo.date_promulgation
        for lo in Loi.objects.filter(date_promulgation__gte=DEBUT, hors_periode=False).exclude(
            nature__in=[Loi.Nature.ORGANIQUE, Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE]
        )
    }
    deferees = lois_deferees()
    citations = defaultdict(list)
    for loi, jour, mode in LoiCiteeQPC.objects.values_list("loi_id", "decision__date", "mode"):
        citations[loi].append((jour, mode))
    return lois, deferees, citations


def charger_c3b(detail=False):
    """`detail` : renvoie aussi, pour chaque disposition et dans le même ordre, (numéro, date, adresse,
    article) de sa décision, pour la liste des lois (14/11/2026)."""
    from donnees.legifrance import source_affichee
    from donnees.models import Censure, DispositionCensuree

    qs = DispositionCensuree.objects.filter(
        censure__motif=Censure.Motif.FOND, censure__decision__nature="QPC"
    ).select_related("censure__decision", "loi_origine")
    if detail:
        qs = qs.select_related("brut_legifrance")
    dispositions, epoque_de, infos = [], {}, []
    for d in qs:
        dec = d.censure.decision
        if d.loi_origine_id:
            epoque_de[d.loi_origine_id] = d.loi_origine.epoque
        dispositions.append(
            (dec.pk, d.loi_origine_id, d.mode_rattachement, d.ordonnance, dec.changement_circonstances)
        )
        source = (
            source_affichee(d.brut_legifrance) if d.mode_rattachement == "historique_legifrance" else None
        )
        infos.append((f"{dec.numero} QPC", dec.date, dec.url_cc, d.article, source))
    deferees = lois_deferees()
    if detail:
        return dispositions, epoque_de, deferees, infos
    return dispositions, epoque_de, deferees


def detail_c3a(lois, deferees, citations, decisions_de) -> list[dict]:
    """Lois de C3a avec leur statut dans chaque série (`statut_c3a`) et les QPC qui les désignent.

    `decisions_de` : {clé de la loi: [(date, mode, numéro, adresse)]} (affichage seulement)."""
    res = []
    for cle, jour in lois.items():
        if jour < DEBUT:
            continue
        res.append(
            {
                "cle": cle,
                "date": jour,
                "statut": statut_c3a(jour, cle in deferees, citations.get(cle, ())),
                "qpc": [
                    {"date": j, "mode": m, "decision": n, "url": u}
                    for j, m, n, u in sorted(decisions_de.get(cle, ()))
                ],
            }
        )
    return sorted(res, key=lambda x: (x["date"], x["cle"]))


def detail_c3b(dispositions, epoque_de, deferees, infos) -> list[dict]:
    """Lois de C3b : époque, catégorie dans chaque série (`categorie_c3b`) et censures QPC.

    `infos` : une entrée par disposition, dans l'ordre de `dispositions` : (numéro, date, adresse,
    article[, source Légifrance d'un rattachement probable])."""
    categories: dict = {}
    for serie, modes in SERIES_C3B:
        lois, changement = lois_c3b(dispositions, modes)
        for loi in lois:
            categories.setdefault(loi, {})[serie] = categorie_c3b(loi, deferees, changement)
    censures: defaultdict = defaultdict(dict)
    for (_dec, loi, mode, _ordo, chgt), (numero, jour, url, article, *src) in zip(
        dispositions, infos, strict=True
    ):
        if loi in categories:
            nouvelle = {"decision": numero, "date": jour, "url": url, "mode": mode, "changement": chgt}
            c = censures[loi].setdefault((numero, mode), {**nouvelle, "articles": [], "legifrance": []})
            if article and article not in c["articles"]:
                c["articles"].append(article)
            if src and src[0] and src[0] not in c["legifrance"]:
                c["legifrance"].append(src[0])
    return [
        {
            "cle": loi,
            "epoque": epoque_de[loi],
            "categories": cats,
            "censures": sorted(censures[loi].values(), key=lambda c: (c["date"], c["decision"])),
        }
        for loi, cats in categories.items()
    ]


def charger_detail_c3a():
    from donnees.models import LoiCiteeQPC

    lois, deferees, citations = charger_c3a()
    decisions_de = defaultdict(list)
    for loi, jour, mode, numero, url in LoiCiteeQPC.objects.values_list(
        "loi_id", "decision__date", "mode", "decision__numero", "decision__url_cc"
    ):
        if loi in lois:
            decisions_de[loi].append((jour, mode, f"{numero} QPC", url))
    return detail_c3a(lois, deferees, citations, decisions_de)


def charger_detail_c3b():
    return detail_c3b(*charger_c3b(detail=True))
