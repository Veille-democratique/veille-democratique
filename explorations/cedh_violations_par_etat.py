"""Ligne d'un État dans les tableaux annuels « Violations by Article and by State » de la Cour européenne
des droits de l'homme (étape b du jalon CEDH, 16/12/2026 ; docs/synthese/etude-sources-europeennes.md, § 6 ter).

Un PDF par année, publié par la Cour (https://www.echr.coe.int/documents/d/echr/stats-violation-2025-eng ;
noms des années antérieures : stats_violation_AAAA_eng). Le tableau est « généré automatiquement à partir des
conclusions enregistrées dans les métadonnées de chaque arrêt de HUDOC ».

Lecture : `pdftotext -bbox` (poppler), puis chaque nombre est rattaché à la colonne dont l'étiquette
(« Total », « 2 », « 3 », « 2/3 », … « P1-4 ») est la plus proche horizontalement ; la colonne « Other Articles »
n'a pas d'étiquette et se place un pas après la dernière. PyMuPDF (`find_tables`) fusionne les colonnes vides
et décale les suivantes (essai du 16/12 sur 2025 : article 14 lu comme article 13) : ne pas l'utiliser.
Contrôle : total = arrêts de violation + de non-violation + règlements amiables et radiations + autres arrêts.

    python3 -I explorations/cedh_violations_par_etat.py data/raw/cedh/violations-par-etat [France]
"""

import json
import re
import subprocess
import sys
from pathlib import Path

COLONNES = [
    "total", "violation", "non_violation", "reglement_radiation", "autres_arrets",
    "2_vie", "2_enquete", "3_torture", "3_traitement", "3_enquete", "2_3_conditionnelle", "4", "5",
    "6_equitable", "6_duree", "6_inexecution", "7", "8", "9", "10", "11", "12", "13", "14",
    "P1-1", "P1-2", "P1-3", "P7-4", "autres_articles",
]  # fmt: skip
ANCIENNES = [c for c in COLONNES if c != "2_3_conditionnelle"]
MOT = re.compile(
    r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<'
)


def mots(page):
    return [
        (float(a), float(b), float(c), float(d), t)
        for a, b, c, d, t in MOT.findall(page)
    ]


def colonnes(w_page):
    """(centres, étiquettes) des 29 colonnes de nombres, de gauche à droite."""
    premier = min((w for w in w_page if w[4] in ("Albania", "Albanie")), key=lambda w: w[1])
    ps = [
        w for w in w_page if w[4] in ("P", "P1-1", "P1-4", "P7-4") and w[1] < premier[1]
    ]
    yl = max(
        w[1] for w in ps
    )  # ligne des étiquettes : la plus proche au-dessus des données
    lab = sorted(
        (w for w in w_page if abs(w[1] - yl) < 1.5 and w[0] > 60), key=lambda w: w[0]
    )
    groupes = []
    for w in lab:  # lettres d'une même étiquette : moins de 6 points d'écart
        c = (w[0] + w[2]) / 2
        if groupes and c - groupes[-1][0][-1] < 6:
            groupes[-1][0].append(c)
            groupes[-1][1].append(w[4])
        else:
            groupes.append([[c], [w[4]]])
    centres = [sum(g[0]) / len(g[0]) for g in groupes]
    etiquettes = ["".join(g[1]) for g in groupes]
    centres.append(2 * centres[-1] - centres[-2])  # « Other Articles », sans étiquette
    etiquettes.append("autres")
    return centres, etiquettes


def ligne(fichier_pdf: Path, etat: str):
    bbox = subprocess.run(
        ["pdftotext", "-bbox", str(fichier_pdf), "-"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    for page in bbox.split("<page")[1:]:
        w_page = mots(page)
        e = [w for w in w_page if w[4] == etat.split()[0]]
        if not e or not any(w[4] in ("Albania", "Albanie") for w in w_page):
            continue
        centres, etiquettes = colonnes(w_page)
        # avant 2013 (tableaux de 2010 à 2012) : pas encore de colonne des violations conditionnelles
        noms = COLONNES if len(etiquettes) == len(COLONNES) else ANCIENNES
        assert len(etiquettes) == len(noms), (fichier_pdf, etiquettes)
        nombres = sorted(
            w
            for w in w_page
            if abs(w[1] - e[0][1]) < 2 and w[0] > e[0][2] and w[4].isdigit()
        )
        fus = []
        for w in nombres:  # chiffres d'un même nombre parfois écrits en mots séparés (2020 : « 1 » « 6 »)
            if fus and w[0] - fus[-1][2] < 1.5:
                fus[-1] = (fus[-1][0], fus[-1][1], w[2], w[3], fus[-1][4] + w[4])
            else:
                fus.append(w)
        valeurs = {}
        for w in fus:
            c = (w[0] + w[2]) / 2
            i = min(range(len(centres)), key=lambda i: abs(centres[i] - c))
            assert abs(centres[i] - c) < 9 and i not in valeurs, (fichier_pdf, w)
            valeurs[noms[i]] = int(w[4])
        somme = sum(valeurs.get(k, 0) for k in COLONNES[1:5])
        assert valeurs["total"] == somme, (fichier_pdf, valeurs)
        return valeurs
    return None


if __name__ == "__main__":
    dossier, etat = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "France")
    res = {f.stem: ligne(f, etat) for f in sorted(dossier.glob("*.pdf"))}
    print(json.dumps(res, ensure_ascii=False, indent=1))
