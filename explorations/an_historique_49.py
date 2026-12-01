"""Historique du 49.3 et des motions de censure depuis 1958 (phase E, fiche 5 de docs/synthese/sources.md) :
lecture des deux pages tenues par l'Assemblée nationale, « Engagements de responsabilité du Gouvernement et
motions de censure depuis 1958 » (article 49, alinéa 3) et « Motions de censure depuis 1958 » (alinéa 2).
Exploration du 30/11/2026, pas une règle de production.

    python3 -I explorations/an_historique_49.py PAGE_49_3.html PAGE_49_2.html > historique.csv

Sortie : une ligne par engagement (alinéa 3) ou par motion (alinéa 2), et un bilan par législature sur la
sortie d'erreur, à comparer aux récapitulatifs par Premier ministre des mêmes pages.
"""

import csv
import html
import re
import sys
from collections import Counter

ROMAIN = {"I": 1, "V": 5, "X": 10}
DATE = re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})")


def romain(s):
    n = 0
    for i, c in enumerate(s):
        v = ROMAIN[c]
        n += -v if i + 1 < len(s) and ROMAIN[s[i + 1]] > v else v
    return n


def cellules(tr):
    res = []
    for td in re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr):
        morceaux = re.split(r"<br\s*/?>|</p>\s*<p[^>]*>", td)
        res.append([" ".join(html.unescape(re.sub(r"<[^>]+>", " ", m)).split()) for m in morceaux])
        res[-1] = [m for m in res[-1] if m]
    return res


def dates(valeurs):
    res = []
    for v in valeurs:
        for j, m, a in DATE.findall(v):
            res.append(f"{a}-{int(m):02d}-{int(j):02d}")
    return res


def blocs(page):
    """(législature, table) dans l'ordre de la page : chaque table suit le titre « XVIIème législature »."""
    corps = page[page.find("richtext") :]
    titre = r"([XVI]+)\s*(?:è|&egrave;|é|&eacute;)(?:me|re)\s+l(?:é|&eacute;)gislature([\s\S]*?)</table>"
    for m in re.finditer(titre, corps):
        yield romain(m.group(1)), m.group(2)


def main(p3, p2):
    w = csv.writer(sys.stdout)
    w.writerow(["alinea", "legislature", "gouvernement_ou_auteurs", "objet", "date", "depots", "votes", "pour"])
    bilan = Counter()
    anomalies = []
    with open(p3, encoding="utf-8") as f:
        page3 = f.read()
    with open(p2, encoding="utf-8") as f:
        page2 = f.read()
    for leg, table in blocs(page3):
        for tr in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", table):
            c = cellules(tr)
            if len(c) < 5 or not dates(c[2]):
                continue
            eng = dates(c[2])[0]
            depots, votes = dates(c[3]), dates(c[4])
            pour = c[6] if len(c) > 6 else []
            w.writerow([3, leg, " ".join(c[0]), " ".join(c[1]), eng, ";".join(depots), ";".join(votes),
                        ";".join(pour)])  # fmt: skip
            bilan[(leg, "engagements")] += 1
            bilan[(leg, "motions_49_3")] += len(depots)
            for d in depots + votes:
                if d < eng or d > f"{int(eng[:4]) + 1}-12-31":
                    anomalies.append(f"49.3 {leg}e {eng} : date {d}")
    for leg, table in blocs(page2):
        for tr in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", table):
            c = cellules(tr)
            if len(c) < 6 or not dates(c[0]):
                continue
            depot, votes = dates(c[0])[0], dates(c[4])
            w.writerow([2, leg, " ".join(c[1]), " ".join(c[3]), depot, depot, ";".join(votes), " ".join(c[-1])])
            bilan[(leg, "motions_49_2")] += 1
            for d in votes:
                if d < depot:
                    anomalies.append(f"49.2 {leg}e dépôt {depot} : vote {d}")
    for leg in sorted({k[0] for k in bilan}):
        print(leg, {k[1]: n for k, n in bilan.items() if k[0] == leg}, file=sys.stderr)
    for k in ("engagements", "motions_49_3", "motions_49_2"):
        print(k, sum(n for (_, kk), n in bilan.items() if kk == k), file=sys.stderr)
    print("anomalies :", *anomalies, sep="\n  ", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
