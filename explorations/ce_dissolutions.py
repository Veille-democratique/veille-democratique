"""Recours devant le Conseil d'État contre les décrets de dissolution (phase D, fiche 1 de docs/synthese/sources.md,
réponse 3 du porteur du 29/11/2026 : recours dès la première version).

Lit les archives mensuelles des décisions du Conseil d'État (https://opendata.justice-administrative.fr/DCE/,
XML, Licence ouverte 2.0, depuis le 30/09/2021) et rattache chaque décision au décret de dissolution qu'elle juge,
repéré par `jorf_dissolutions.py`.

Règle (écrite avant de lire les résultats) :
- la décision demande d'annuler ou de suspendre (ou « l'annulation », « la suspension ») un « décret du <date>
  portant (ou prononçant) dissolution » (conclusions des requérants, dans le texte intégral ; tournure élargie après
  les échecs sur les décisions n° 460457, 462736, 462982, 489498, 492071 et 496928, cas de la référence : la
  règle a donc été ajustée sur l'échantillon, voir la fiche) et cite l'article L. 212-1 du code de la sécurité intérieure ;
- rattachement au décret par sa date (date du texte au Journal officiel) ; plusieurs décrets le même jour :
  rattachement ambigu, signalé ;
- la solution et la nature du recours sont lues dans les métadonnées (`Solution`, `Type_Recours`, `Type_Decision`),
  jamais déduites du texte.

    python3 -I explorations/ce_dissolutions.py DOSSIER_DES_ZIP DISSOLUTIONS_JORF.csv > recours.csv

Script d'exploration, pas du code de production.
"""

import csv
import glob
import html
import re
import sys
import zipfile

MOIS = {
    m: i + 1
    for i, m in enumerate(
        [
            "janvier",
            "février",
            "mars",
            "avril",
            "mai",
            "juin",
            "juillet",
            "août",
            "septembre",
            "octobre",
            "novembre",
            "décembre",
        ]
    )
}
BALISE = re.compile(r"<[^>]+>")
DECRET = re.compile(
    r"(?:annuler|annulation|suspendre|suspension)[^.;]{0,300}?décret(?: n° [\d-]+)? du (\d{1,2})(?:er)? (\w+) (\d{4})"
    r" (?:portant|prononçant|ayant prononcé) (?:la |sa |leur )?dissolution",
    re.IGNORECASE,
)


def champ(t, nom):
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", t)
    return " ".join(m.group(1).split()) if m else ""


def decisions(dossier):
    for chemin in sorted(glob.glob(f"{dossier}/CE_*.zip")):
        with zipfile.ZipFile(chemin) as z:
            for nom in z.namelist():
                t = z.read(nom).decode("utf-8", "replace")
                if "dissolution" not in t or not re.search(r"L\.?\s*212-1\b", t):
                    continue
                texte = " ".join(
                    html.unescape(BALISE.sub(" ", champ(t, "Texte_Integral"))).split()
                )
                dates = sorted(
                    {
                        f"{a}-{MOIS[m.lower()]:02d}-{int(j):02d}"
                        for j, m, a in DECRET.findall(texte)
                        if m.lower() in MOIS
                    }
                )
                if not dates:
                    continue
                yield {
                    "numero": champ(t, "Numero_Dossier"),
                    "date_lecture": champ(t, "Date_Lecture"),
                    "type_decision": champ(t, "Type_Decision"),
                    "type_recours": champ(t, "Type_Recours"),
                    "formation": champ(t, "Formation_Jugement"),
                    "solution": champ(t, "Solution"),
                    "publication": champ(t, "Code_Publication"),
                    "decrets": " ".join(dates),
                    "fichier": nom,
                }


def main():
    dossier, jorf = sys.argv[1], sys.argv[2]
    with open(jorf, encoding="utf-8") as f:
        adm = [
            x for x in csv.DictReader(f) if x["classe"] == "dissolution administrative"
        ]
    par_date = {}
    for x in adm:
        par_date.setdefault(x["date_texte"], []).append(x["cid"])
    cols = [
        "numero",
        "date_lecture",
        "type_decision",
        "type_recours",
        "formation",
        "solution",
        "publication",
    ]
    w = csv.DictWriter(sys.stdout, [*cols, "decrets", "rattachement", "cid", "fichier"])
    w.writeheader()
    for d in decisions(dossier):
        cids = [c for date in d["decrets"].split() for c in par_date.get(date, [])]
        d["rattachement"] = (
            "aucun" if not cids else "unique" if len(cids) == 1 else "ambigu"
        )
        d["cid"] = " ".join(cids)
        w.writerow(d)


if __name__ == "__main__":
    main()
