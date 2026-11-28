"""Exploration jalon 2 (facteur confondant de H) : composition du Conseil constitutionnel, lue dans les décisions.

Usage : python3 -I explorations/conseil_composition.py data/raw/constit/merged [fichier.csv]

Chaque décision DC et QPC se termine par « Délibéré par le Conseil constitutionnel dans sa séance du …, où
siégeaient : … ». Ce passage, source primaire, donne pour chaque décision :
- le président de la séance (« M. X, Président ») ou, à défaut, le membre « exerçant les fonctions de Président » ;
- les membres qui ont siégé, nommés ou de droit (anciens présidents de la République).

Le script en tire, depuis le 01/01/2010 (période de H) :
- la première et la dernière décision où chaque membre a siégé ;
- les périodes de présidence ;
- les dates de changement de composition, une entrée ou une sortie de membre étant datée par la première ou la
  dernière décision où il siège. Ces dates encadrent les dates officielles de nomination et de fin de mandat, qui
  restent à contrôler sur la liste du Conseil (`docs/sources/conseil_composition.md`).

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A

DEBUT = "2010-01-01"
SIEGE = re.compile(
    r"où siégeaient\s*:?\s*(.{0,900}?)(?:\.\s*(?:Rendu|Publié|Jugé)|\.\s*$|$)",
    re.DOTALL,
)
FONCTIONS = re.compile(r",?\s*exerçant les fonctions de [Pp]résident(?: de séance)?")
PRESIDENT = re.compile(r"^\s*(?:MM?\.|Mmes?)\s+([^,]+),\s*Président\b")
FAISANT_FONCTION = re.compile(
    r"(?:MM?\.|Mmes?)\s+([^,]+?)\s*,?\s*exerçant les fonctions de [Pp]résident"
)
TITRE = re.compile(r"^(?:et\s+)?(?:MM?\.|Mmes?\.?)?\s*")


def cle(nom):
    """Forme canonique d'un nom : sans accents, tirets ni espaces superflus, en majuscules."""
    n = unicodedata.normalize("NFD", nom)
    n = "".join(c for c in n if unicodedata.category(c) != "Mn")
    return re.sub(r"[\s\-']+", " ", n).strip().upper()


def lire_seance(texte):
    """(président de séance, faisant fonction ou non, liste des membres) ou None si le passage manque."""
    m = SIEGE.search(texte)
    if not m:
        return None
    s = m.group(1)
    p = PRESIDENT.match(s)
    ff = FAISANT_FONCTION.search(s)
    president = p.group(1) if p else (TITRE.sub("", ff.group(1)) if ff else None)
    s = FONCTIONS.sub("", s)
    s = re.sub(r",\s*[Pp]résident\b", "", s)
    s = re.split(r"\s*Rendu public", s)[0]
    membres = []
    for part in re.split(r",\s*|\s+et\s+|\s+(?=(?:MM?\.|Mmes?)\s)", s):
        n = TITRE.sub("", part.strip()).strip(" .")
        if n and n != "et":
            membres.append(n)
    return president, bool(ff and not p), membres


def main(constit, sortie=None):
    noms, membres, presidences, manquants = {}, collections.defaultdict(list), [], []
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if not d or d["date"] < DEBUT:
            continue
        r = lire_seance(d["texte"].replace("&nbsp;", " "))
        if not r:
            manquants.append(d["numero"])
            continue
        president, ff, ms = r
        for n in ms:
            k = cle(n)
            noms.setdefault(k, collections.Counter())[n] += 1
            membres[k].append((d["date"], d["numero"]))
        if president and not ff:
            presidences.append((d["date"], cle(president)))
    nom = {k: c.most_common(1)[0][0] for k, c in noms.items()}

    print(
        f"Décisions DC et QPC depuis 2010 sans passage « où siégeaient » : {len(manquants)} {sorted(manquants)}"
    )
    print("\nPrésidences (président en titre, d'après les décisions qu'il préside) :")
    periodes = []
    for date, p in sorted(presidences):
        if not periodes or periodes[-1][0] != p:
            periodes.append([p, date, date])
        periodes[-1][2] = date
    for p, a, b in periodes:
        print(f"  {nom.get(p, p):30} {a} → {b}")

    print(
        "\nMembres : première et dernière décision où ils siègent (nombre de décisions) :"
    )
    lignes = []
    for k, v in membres.items():
        v.sort()
        lignes.append((v[0][0], v[-1][0], nom[k], v[0][1], v[-1][1], len(v)))
    for a, b, n, na, nb, c in sorted(lignes):
        print(f"  {n:32} {a} ({na:>14}) → {b} ({nb:>14})  {c:4}")

    print(
        "\nChangements de composition (entrée = première décision, sortie = dernière décision) :"
    )
    evts = collections.defaultdict(lambda: ([], []))
    premiere = min(a for a, *_ in lignes)
    derniere = max(b for _, b, *_ in lignes)
    for a, b, n, *_ in lignes:
        if a > premiere:
            evts[a][0].append(n)
        if b < derniere:
            evts[b][1].append(n)
    for date in sorted(evts):
        e, s = evts[date]
        print(
            f"  {date}  entrées : {', '.join(e) or '—'} ; sorties : {', '.join(s) or '—'}"
        )

    if sortie:
        with open(sortie, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(
                [
                    "membre",
                    "premiere_decision_date",
                    "premiere_decision",
                    "derniere_decision_date",
                    "derniere_decision",
                    "nb_decisions",
                ]
            )
            for a, b, n, na, nb, c in sorted(lignes):
                w.writerow([n, a, na, b, nb, c])


if __name__ == "__main__":
    main(*sys.argv[1:3])
