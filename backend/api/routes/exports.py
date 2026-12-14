"""Exports CSV : faits, listes détaillées et résultats des indicateurs."""

import csv

from django.http import Http404, HttpResponse
from ninja import Router

from api.commun import (
    PUBLIES,
    _code,
    _decision,
    _decisions,
    _detail_lois,
    _engagement,
    _engagements,
    _motion,
    _motions,
)
from api.routes.conseil import (
    _detail_depuis_1959,
)
from api.routes.faits import (
    _detail_historique,
)
from api.routes.procedures import (
    _actes,
    _detail_dissolutions,
    _detail_ordonnances,
    _detail_regimes,
)
from donnees.contexte import Contexte
from indicateurs.models import ResultatIndicateur

router = Router()


# ---------- exports CSV ----------

EXPORTS = {
    # une ligne par groupement dissous (unité de DS), recours résumés
    "dissolutions": (
        lambda: (
            {
                "date": d["date"],
                "date_publication": d["date_publication"],
                "nor": d["nor"],
                "fondement": d["fondement"],
                "groupement": g["nom"],
                "nature": g["nature"],
                "titre": d["titre"],
                "url": d["url"],
                "recours": " ; ".join(
                    f"CE n° {r['numero']} du {r['date']:%d/%m/%Y} ({'référé' if r['refere'] else 'fond'}) : "
                    f"{r['solution'] or 'solution non renseignée'}"
                    for r in d["recours"]
                ),
            }
            for d in _detail_lois("DS", _detail_dissolutions, avec_lois=False)
            for g in d["groupements"]
        ),
        ["date", "date_publication", "nor", "fondement", "groupement", "nature", "titre", "url", "recours"],
    ),  # fmt: skip
    # une ligne par décision DC sur une loi, de la 1re à la 14e législature (HC)
    "censures-depuis-1959": (
        _detail_depuis_1959,
        [
            "numero",
            "date",
            "legislature",
            "annee_parlementaire",
            "nature",
            "titre",
            "solution",
            "censure",
            "loi_numero",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par engagement ou motion spontanée de la 1re à la 14e législature (HI)
    "historique-49": (
        lambda: (
            {
                "alinea": x["alinea"],
                "legislature": x["legislature"],
                "annee_parlementaire": x["annee_parlementaire"],
                "date": x["date"],
                "gouvernement": x["gouvernement"],
                "texte": x["texte"],
                "auteurs": x["auteurs"],
                "budgetaire": x["budgetaire"],
                "motions_deposees": len(x["motions"]),
                "motions_adoptees": sum(m["adoptee"] for m in x["motions"]),
                "corrige": x["corrige"],
                "url": x["url"],
            }
            for x in _detail_historique()
        ),
        [
            "alinea",
            "legislature",
            "annee_parlementaire",
            "date",
            "gouvernement",
            "texte",
            "auteurs",
            "budgetaire",
            "motions_deposees",
            "motions_adoptees",
            "corrige",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par texte d'un épisode de régime d'exception (RE)
    "regimes-exception": (
        lambda: (
            {
                "regime": e["regime"],
                "episode_debut": e["debut"],
                "episode_fin": e["fin"],
                "acte": t["acte"],
                "nature": t["nature"],
                "numero": t["numero"],
                "date": t["date"],
                "debut": t["debut"],
                "fin": t["fin"],
                "territoire": t["territoire"],
                "url": t["url"],
            }
            for e in _detail_lois("RE", _detail_regimes, avec_lois=False)
            for t in e["textes"]
        ),
        [
            "regime",
            "episode_debut",
            "episode_fin",
            "acte",
            "nature",
            "numero",
            "date",
            "debut",
            "fin",
            "territoire",
            "url",
        ],
    ),  # fmt: skip
    # une ligne par ordonnance (unité de OR), avec sa loi de ratification
    "ordonnances": (
        lambda: (
            {
                "numero": o["numero"],
                "date": o["date"],
                "fondement": o["fondement"],
                "titre": o["titre"],
                "url": o["url"],
                "ratifiee_dans_le_delai": o["ratifiee_dans_le_delai"],
                "loi_ratification": (o["ratification"] or {}).get("loi_numero", ""),
                "date_ratification": (o["ratification"] or {}).get("loi_date"),
                "url_ratification": (o["ratification"] or {}).get("url", ""),
            }
            for o in _detail_lois("OR", _detail_ordonnances, avec_lois=False)
        ),
        [
            "numero",
            "date",
            "fondement",
            "titre",
            "url",
            "ratifiee_dans_le_delai",
            "loi_ratification",
            "date_ratification",
            "url_ratification",
        ],
    ),  # fmt: skip
    # une ligne par texte modifié (acte inscrit par nature sans modification : une ligne, texte vide)
    "registre-actes": (
        lambda: (
            {
                "nature": a.nature,
                "numero": a.numero,
                "date": a.date,
                "date_publication": a.date_publication,
                "titre": a.titre,
                "url": a.url_source,
                "texte_modifie": m.texte_modifie if m else "",
                "article": m.article if m else "",
                "phrase": m.phrase if m else "",
                "url_article": m.url_source if m else "",
            }
            for a in _actes()
            for m in (list(a.modifications.all()) or [None])
        ),
        [
            "nature",
            "numero",
            "date",
            "date_publication",
            "titre",
            "url",
            "texte_modifie",
            "article",
            "phrase",
            "url_article",
        ],
    ),  # fmt: skip
    "engagements": (
        lambda: (_engagement(e, ctx) for ctx in [Contexte()] for e in _engagements(None, None, None)),
        [
            "uid",
            "date",
            "legislature",
            "annee_parlementaire",
            "session",
            "budgetaire",
            "lecture",
            "texte",
            "nombre_motions",
            "gouvernement",
            "sieges_hors_opposition",
        ],
    ),
    "motions": (
        lambda: (_motion(m, ctx) for ctx in [Contexte()] for m in _motions(None, None)),
        [
            "identifiant",
            "date_depot",
            "legislature",
            "alinea",
            "statut",
            "engagement",
            "rattachement_engagement",
            "rattachement_scrutin",
            "gouvernement",
            "sieges_hors_opposition",
        ],
    ),
    "decisions": (
        lambda: (_decision(d) for d in _decisions(None, None, None, True)),
        [
            "numero",
            "ecli",
            "date",
            "legislature",
            "annee_parlementaire",
            "nature",
            "issue",
            "reserves",
            "solution_source",
            "annexe",
            "loi",
            "url",
        ],
    ),
}


def _cellule_csv(valeur):
    """Neutralise les formules de tableur (injection CSV) : préfixe « ' » devant = + - @ tabulation."""
    if isinstance(valeur, str) and valeur[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + valeur
    return valeur


COLONNES_RESULTATS = [
    "code", "version", "lot", "date_calcul", "periode_type", "periode", "serie", "ventilation", "valeur",
    "numerateur", "denominateur", "borne_basse", "borne_haute", "incomplet",
]  # fmt: skip


@router.get("/export/indicateurs/{code}.csv", tags=["exports"])
def export_resultats(request, code: str):
    """Résultats du dernier calcul d'un indicateur publié (CSV, UTF-8, séparateur « ; »), marges comprises."""
    code = _code(code)
    dernier = ResultatIndicateur.dernier(code) if code in PUBLIES else None
    if dernier is None:
        raise Http404("Indicateur inconnu ou non publié")
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="observatoire-{code}.csv"'
    reponse.write("\ufeff")
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(COLONNES_RESULTATS)
    d = dernier.definition
    for r in ResultatIndicateur.objects.filter(lot_id=dernier.lot_id, definition=d).order_by(
        "periode_type", "periode", "serie", "ventilation"
    ):
        ecrivain.writerow([
            d.code, d.version, r.lot_id, r.date_calcul.isoformat(), r.periode_type, r.periode, r.serie,
            r.ventilation, r.valeur, r.numerateur, r.denominateur, r.borne_basse, r.borne_haute, r.incomplet,
        ])  # fmt: skip
    return reponse


@router.get("/export/{jeu}.csv", tags=["exports"])
def export_csv(request, jeu: str):
    """Export CSV (UTF-8, séparateur « ; ») : engagements, motions, decisions."""
    if jeu not in EXPORTS:
        raise Http404("Jeu de données inconnu")
    lignes, colonnes = EXPORTS[jeu]
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="observatoire-{jeu}.csv"'
    reponse.write("﻿")  # BOM : ouverture correcte dans les tableurs
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(colonnes)
    for ligne in lignes():
        ecrivain.writerow([_cellule_csv(ligne.get(c)) for c in colonnes])
    return reponse
