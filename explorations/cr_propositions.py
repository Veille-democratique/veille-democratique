"""Propositions du formulaire « Proposer un mot » (28/11/2026), pour la revue de nuit et le porteur.

Lit la table `listes_propositionmot` dans la dernière sauvegarde quotidienne copiée sur le poste
(~/Sauvegardes/observatoire/quotidiennes, par observatoire-recuperer) : aucun accès nouveau au VPS. Pour chaque
proposition reçue depuis la date donnée, compte les passages des comptes rendus du poste (Assemblée,
15e à 17e législature ; Sénat depuis 2017) où le mot paraît, toutes classes confondues : à zéro, il peut aller
en liste d'attente ; sinon dans une liste ordinaire (règle du 22/11, définitions § 8). Le compte est indicatif :
le motif exact (variantes, pluriels) est fixé par le porteur à l'inscription.

    python3 explorations/cr_propositions.py [--depuis AAAA-MM-JJ] [--toutes] [--marquees-depuis AAAA-MM-JJ]
        [--sauvegarde FICHIER]

`--marquees-depuis` ajoute les propositions reçues depuis cette date et marquées « déjà au registre » à
l'import (mot déjà inscrit) : la revue de nuit les montre une fois au porteur (revue n° 23, F2).
"""

import argparse
import datetime as dt
import glob
import html
import re
import subprocess
import sys
import zipfile
from pathlib import Path

DEPOT = Path(__file__).resolve().parent.parent
SAUVEGARDES = Path.home() / "Sauvegardes/observatoire/quotidiennes"
CONTENEUR = "observatoire-postgres-1"
BALISE = re.compile(r"<[^>]+>")


def derniere_sauvegarde():
    dumps = sorted(SAUVEGARDES.glob("observatoire-*.dump"))
    if not dumps:
        sys.exit(f"Aucune sauvegarde dans {SAUVEGARDES}")
    return dumps[-1]


def _valeur(v):
    if v == r"\N":
        return ""
    return v.replace(r"\t", "\t").replace(r"\n", "\n").replace("\\\\", "\\")


def propositions(dump):
    """Lignes de `listes_propositionmot` (format COPY de pg_restore), lues par le PostgreSQL du poste."""
    with open(dump, "rb") as f:
        sortie = subprocess.run(
            ["docker", "exec", "-i", CONTENEUR, "pg_restore", "--data-only", "-t", "listes_propositionmot", "-f", "-"],
            stdin=f, capture_output=True, check=True,
        ).stdout.decode()  # fmt: skip
    lignes, dans = [], None
    for ligne in sortie.splitlines():
        if ligne.startswith("COPY public.listes_propositionmot"):
            dans = ligne[ligne.index("(") + 1 : ligne.index(")")].split(", ")
            continue
        if dans is not None:
            if ligne == r"\.":
                break
            lignes.append(dict(zip(dans, map(_valeur, ligne.split("\t")), strict=True)))
    return lignes


def textes():
    """Textes des comptes rendus du poste (balises retirées) : Assemblée puis Sénat."""
    for f in sorted(glob.glob(str(DEPOT / "data/raw/an/cr1[5-7]/x/xml/compteRendu/*.xml"))):
        yield "an", html.unescape(BALISE.sub(" ", Path(f).read_text(encoding="utf-8", errors="replace")))
    archive = DEPOT / "data/raw/senat/cri/cri.zip"
    if archive.exists():
        with zipfile.ZipFile(archive) as z:
            for nom in z.namelist():
                m = re.fullmatch(r"cri/d(\d{8})\.xml", nom)
                if m and m.group(1) >= "20170621":  # début du corpus du Sénat (cr_senat.py)
                    t = z.read(nom).decode("latin-1")
                    yield "senat", html.unescape(BALISE.sub(" ", t))


def compter(expressions):
    motifs = {e: re.compile(r"\b" + re.escape(e).replace(r"\ ", r"\s+"), re.IGNORECASE) for e in expressions}
    n = {e: {"an": 0, "senat": 0} for e in expressions}
    for chambre, t in textes():
        for e, m in motifs.items():
            n[e][chambre] += len(m.findall(t))
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--depuis", type=dt.date.fromisoformat, help="propositions reçues ce jour ou après")
    p.add_argument("--toutes", action="store_true", help="aussi les propositions déjà traitées")
    p.add_argument("--marquees-depuis", type=dt.date.fromisoformat, help="aussi les « déjà au registre » reçues depuis")
    p.add_argument("--sauvegarde", type=Path, help="fichier .dump (par défaut : la dernière quotidienne)")
    a = p.parse_args()
    dump = a.sauvegarde or derniere_sauvegarde()
    toutes = propositions(dump)
    # non traitées seulement (ni inscrites ni écartées), sauf --toutes ; plafond de 100 (formulaire fermé)
    lignes = [
        x for x in toutes
        if (a.toutes or x.get("traitee", "f") == "f") and (not a.depuis or x["recue"][:10] >= a.depuis.isoformat())
    ]  # fmt: skip
    if a.marquees_depuis:
        lignes += [
            x for x in toutes
            if x.get("decision") == "déjà au registre" and x["recue"][:10] >= a.marquees_depuis.isoformat()
            and x not in lignes
        ]  # fmt: skip
    attente = sum(x.get("traitee", "f") == "f" for x in toutes)
    print(f"Sauvegarde : {dump.name} ; non traitées : {attente} sur 100 (formulaire fermé à 100) ; listées : {len(lignes)}")
    if not lignes:
        return
    n = compter({x["expression"] for x in lignes})
    for x in sorted(lignes, key=lambda x: x["recue"]):
        c = n[x["expression"]]
        voie = "liste d'attente possible" if c["an"] + c["senat"] == 0 else "déjà employé : liste ordinaire"
        motif = f" ; motif : {x['motif']}" if x["motif"] else ""
        if x.get("traitee") == "t":
            motif += f" ; déjà traitée : {x['decision']}"
        print(
            f"- n° {x['id']}, {x['recue'][:16]} « {x['expression']} » → {x['liste']} ; passages : Assemblée {c['an']}, "
            f"Sénat {c['senat']} ({voie}){motif}"
        )


if __name__ == "__main__":
    main()
