"""Régimes d'exception dans le fonds JORF de la DILA (phase D, fiche 3 de docs/synthese/sources.md) : textes dont
le titre déclare, proroge, applique ou fait cesser l'état d'urgence (loi n° 55-385 du 3 avril 1955), l'état
d'urgence sanitaire (articles L. 3131-12 et suivants du code de la santé publique), l'état de siège
(article 36 de la Constitution), ou qui relèvent de l'article 16. Lecture du titre seul : exploration de la
revue de nuit du 30/11/2026, pas une règle de production.

    python3 -I explorations/jorf_regimes_exception.py ARCHIVE.tar.gz [ARCHIVE…] > regimes.csv
"""

import csv
import html
import re
import sys
import tarfile

BALISE = re.compile(r"<[^>]+>")
VERSION = re.compile(r"texte/version/.*JORFTEXT\d+\.xml$")
REGIME = re.compile(
    r"état\s+d'urgence(?:\s+sanitaire)?|état\s+de\s+siège|article\s+16\s+de\s+la\s+Constitution|"
    r"loi\s+n°\s*55-385|L\.\s*3131-1[2-5]",
    re.IGNORECASE,
)
ACTE = re.compile(
    r"déclar|prorog|portant\s+application|relatif\s+à\s+l'application|relatif\s+à\s+l'état|mettant\s+fin|"
    r"sortie|cessation|instituant|pris\s+en\s+application|abrogation",
    re.IGNORECASE,
)


def champ(t, nom):
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", t)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def lire(archives):
    for chemin in archives:
        with tarfile.open(chemin, "r|gz") as tar:
            for membre in tar:
                tar.members = []
                if not membre.isfile() or not VERSION.search(membre.name):
                    continue
                t = tar.extractfile(membre).read().decode("utf-8", "replace")
                titre = champ(t, "TITREFULL")
                m = REGIME.search(titre)
                if not m:
                    continue
                yield {
                    "cid": champ(t, "CID") or champ(t, "ID"),
                    "nature": champ(t, "NATURE"),
                    "regime": m.group(0).lower(),
                    "acte": ",".join(sorted({a.lower()[:8] for a in ACTE.findall(titre)})),
                    "date_texte": champ(t, "DATE_TEXTE"),
                    "date_publi": champ(t, "DATE_PUBLI"),
                    "nor": champ(t, "NOR"),
                    "titre": titre,
                }


def main():
    w = csv.DictWriter(sys.stdout, ["cid", "nature", "regime", "acte", "date_texte", "date_publi", "nor", "titre"])
    w.writeheader()
    vus = set()
    for x in lire(sys.argv[1:]):
        if x["cid"] not in vus:
            vus.add(x["cid"])
            w.writerow(x)


if __name__ == "__main__":
    main()
