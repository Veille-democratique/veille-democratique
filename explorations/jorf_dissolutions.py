"""Dissolutions administratives d'associations et de groupements de fait au Journal officiel (phase D du plan du
29/11/2026 ; fiche : docs/synthese/sources.md).

Lit en flux, sans tout décompresser, le fonds JORF de la DILA (stock `Freemium_jorf_global_*.tar.gz` et archives
quotidiennes `JORF_*.tar.gz`, https://echanges.dila.gouv.fr/OPENDATA/JORF/, Licence ouverte 2.0). Ne garde que les
versions de textes (`texte/version/…/JORFTEXT*.xml`).

Règle de repérage (écrite avant de lire les résultats) :
- texte de nature DECRET dont le titre contient « portant dissolution » ;
- « dissolution administrative » si les visas citent l'article L. 212-1 du code de la sécurité intérieure ou la loi du
  10 janvier 1936 (groupes de combat et milices privées, avant le code de 2012) ;
- « supporters » si les visas citent l'article L. 332-18 du code du sport (associations de supporters), compté à part ;
- tout autre décret « portant dissolution » (établissement public, syndicat, fondation…) : « autre », jamais compté.

    python3 -I explorations/jorf_dissolutions.py ARCHIVE.tar.gz [ARCHIVE…] > dissolutions.csv

Script d'exploration, pas du code de production.
"""

import csv
import html
import re
import sys
import tarfile

BALISE = re.compile(r"<[^>]+>")
VERSION = re.compile(r"texte/version/.*JORFTEXT\d+\.xml$")
CSI = re.compile(r"L\.?\s*212-1\b|10\s+janvier\s+1936", re.IGNORECASE)
SPORT = re.compile(r"L\.?\s*332-18\b", re.IGNORECASE)


def champ(t, nom):
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", t)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


def lire(archives):
    for chemin in archives:
        with tarfile.open(chemin, "r|gz") as tar:
            for membre in tar:
                if not membre.isfile() or not VERSION.search(membre.name):
                    continue
                t = tar.extractfile(membre).read().decode("utf-8", "replace")
                if "<NATURE>DECRET</NATURE>" not in t:
                    continue
                titre = champ(t, "TITREFULL")
                if not re.search(r"portant\s+dissolution", titre, re.IGNORECASE):
                    continue
                visas = champ(t, "VISAS")
                classe = (
                    "dissolution administrative"
                    if CSI.search(visas)
                    else "supporters"
                    if SPORT.search(visas)
                    else "autre"
                )
                yield {
                    "cid": champ(t, "CID") or champ(t, "ID"),
                    "date_publi": champ(t, "DATE_PUBLI"),
                    "date_texte": champ(t, "DATE_TEXTE"),
                    "nor": champ(t, "NOR"),
                    "classe": classe,
                    "titre": titre,
                    "visas": visas[:600],
                    "archive": chemin.rsplit("/", 1)[-1],
                }


def main():
    w = csv.DictWriter(
        sys.stdout,
        [
            "cid",
            "date_publi",
            "date_texte",
            "nor",
            "classe",
            "titre",
            "visas",
            "archive",
        ],
    )
    w.writeheader()
    vus = set()
    for x in lire(sys.argv[1:]):
        if x["cid"] in vus:  # même texte dans le stock et une archive quotidienne
            continue
        vus.add(x["cid"])
        w.writerow(x)


if __name__ == "__main__":
    main()
