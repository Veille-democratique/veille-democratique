"""Profondeur du fonds JORF de la DILA (phase E, fiche 6 de docs/synthese/sources.md, revue de nuit n° 25) :
nombre de textes par année de publication et par nature (loi, ordonnance, décret, arrêté…), pour juger si les
séries du Journal officiel peuvent remonter à 1990. Lecture en flux du stock, sans écriture.

    python3 -I explorations/jorf_profondeur.py ARCHIVE.tar.gz > profondeur.csv
"""

import csv
import re
import sys
import tarfile
from collections import Counter

VERSION = re.compile(r"texte/version/.*JORFTEXT\d+\.xml$")
NATURE = re.compile(r"<NATURE>([^<]*)</NATURE>")
DATE = re.compile(r"<DATE_PUBLI>(\d{4})")


def main(chemin):
    comptes = Counter()
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []
            if not membre.isfile() or not VERSION.search(membre.name):
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            debut = fichier.read(6000).decode("utf-8", "replace")
            n, d = NATURE.search(debut), DATE.search(debut)
            comptes[(d.group(1) if d else "?", n.group(1).strip() if n else "?")] += 1
    w = csv.writer(sys.stdout)
    w.writerow(["annee", "nature", "textes"])
    for (a, n), c in sorted(comptes.items()):
        w.writerow([a, n, c])


if __name__ == "__main__":
    main(sys.argv[1])
