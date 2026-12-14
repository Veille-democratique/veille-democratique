"""PA (code public G7) : part des lois promulguées dont le Gouvernement a engagé la procédure accélérée
(article 45, alinéa 2, de la Constitution), par législature de promulgation (étude des autres procédures du
04/12/2026, docs/synthese/etude-autres-procedures.md ; réponses 1 et 2 du porteur).

Lois retenues : lois ordinaires et organiques promulguées ; les lois de ratification de traités, de finances,
de financement de la sécurité sociale et les lois constitutionnelles sont écartées et comptées à part. La
procédure se lit dans le dossier législatif de l'Assemblée (acte AN1-PROCACC ou SN1-PROCACC) ; une loi sans
dossier à l'Assemblée est comptée à part (« procédure inconnue ») et sort du dénominateur.

Ventilations par législature, et par année parlementaire de chaque législature (période
« legislature_annee », « 16/2022-2023 » ; drill-down demandé par le porteur le 04/12/2026) : `lois`
(retenues, avec dossier), `acceleree`, `part_acceleree` (marge de Wilson à 95 %), `sans_dossier`,
`ecartees_traites`, `ecartees_finances`, `ecartees_constitutionnelles`.
La législature en cours, et son année parlementaire en cours, sont marquées incomplètes.
"""

import datetime as dt
from collections import Counter

from donnees.models import Legislature, Loi
from donnees.sessions import annee_parlementaire
from indicateurs.c1 import wilson

PERIODE = "legislature"
PERIODE_ANNEE = "legislature_annee"
LEGISLATURES = (15, 16, 17)
RETENUES = (Loi.Nature.ORDINAIRE, Loi.Nature.ORGANIQUE)
ECARTEES: dict[str, str] = {
    Loi.Nature.TRAITE: "ecartees_traites",
    Loi.Nature.FINANCES: "ecartees_finances",
    Loi.Nature.FINANCEMENT_SS: "ecartees_finances",
    Loi.Nature.CONSTITUTIONNELLE: "ecartees_constitutionnelles",
}


def legislature_a_la_date(legislatures, jour):
    candidates = [lg for lg in legislatures if lg.date_debut <= jour]
    return candidates[-1].numero if candidates else None


def charger():
    legislatures = sorted(Legislature.objects.all(), key=lambda lg: lg.date_debut)
    debut = next((lg.date_debut for lg in legislatures if lg.numero == LEGISLATURES[0]), None)
    lois = list(Loi.objects.filter(date_promulgation__gte=debut).select_related("dossier")) if debut else []
    return lois, legislatures


def classer(loi: Loi) -> str:
    """Catégorie d'une loi : écartée (nature), sans dossier, accélérée ou non."""
    if loi.nature in ECARTEES:
        return ECARTEES[loi.nature]
    if loi.dossier is None:
        return "sans_dossier"
    return "acceleree" if loi.dossier.date_procedure_acceleree else "non_acceleree"


def resultats(lois, legislatures, aujourd_hui: dt.date | None = None):
    comptes: dict = {(PERIODE, str(leg)): Counter() for leg in LEGISLATURES}
    for loi in lois:
        leg = legislature_a_la_date(legislatures, loi.date_promulgation)
        if leg in LEGISLATURES:
            categorie = classer(loi)
            comptes[(PERIODE, str(leg))][categorie] += 1
            annee = f"{leg}/{annee_parlementaire(loi.date_promulgation)}"
            comptes.setdefault((PERIODE_ANNEE, annee), Counter())[categorie] += 1
    en_cours = max(lg.numero for lg in legislatures) if legislatures else None
    annee_en_cours = f"{en_cours}/{annee_parlementaire(aujourd_hui or dt.date.today())}"
    lignes = []

    def ligne(ptype, periode, ventilation, n, d=None, bornes=None):
        lignes.append(
            {
                "periode_type": ptype,
                "periode": periode,
                "ventilation": ventilation,
                "serie": "",
                "numerateur": n,
                "denominateur": d,
                "bornes": bornes,
                "incomplet": periode in (str(en_cours), annee_en_cours),
            }
        )

    for (ptype, periode), c in comptes.items():
        retenues = c["acceleree"] + c["non_acceleree"]
        ligne(ptype, periode, "lois", retenues)
        ligne(ptype, periode, "acceleree", c["acceleree"])
        if retenues:
            bornes = wilson(c["acceleree"], retenues)
            ligne(ptype, periode, "part_acceleree", c["acceleree"], retenues, bornes)
        for v in ("sans_dossier", "ecartees_traites", "ecartees_finances", "ecartees_constitutionnelles"):
            ligne(ptype, periode, v, c[v])
    return lignes
