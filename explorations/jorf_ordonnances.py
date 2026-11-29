"""Ordonnances de l'article 38 de la Constitution au Journal officiel (phase D du plan du 29/11/2026 ; fiche :
docs/synthese/sources.md).

Lit en flux le fonds JORF de la DILA (comme `jorf_dissolutions.py`) et garde trois familles de textes :
- « ordonnance » : texte de nature ORDONNANCE, avec son numéro (titre) et les articles de la Constitution cités
  dans le visa « Vu la Constitution, notamment son article 38 » (colonne `constitution`) ;
- « habilitation » : loi dont le titre ou un article autorise le Gouvernement à « prendre par ordonnance(s) » ;
  repérage par le titre seulement ici (une partie des habilitations est noyée dans une loi au titre général :
  limite écrite dans la fiche) ;
- « ratification » : loi dont le titre contient « ratifiant » ou « ratification » et « ordonnance ».

Écrit aussi `ratifications.csv` à côté de la première archive : chaque numéro d'ordonnance cité par un article de
loi qui dit « est ratifiée » ou « sont ratifiées » ; `phrase` = cité dans la phrase même (borne basse), sinon
ailleurs dans l'article (borne haute, utile pour les listes « Sont ratifiées : 1° … »).

    python3 -I explorations/jorf_ordonnances.py ARCHIVE.tar.gz [ARCHIVE…] > ordonnances.csv

Script d'exploration, pas du code de production.
"""

import csv
import html
import re
import sys
import tarfile

BALISE = re.compile(r"<[^>]+>")
VERSION = re.compile(r"texte/version/.*JORFTEXT\d+\.xml$")
ARTICLE = re.compile(r"article/.*JORFARTI\d+\.xml$")
# fondement lu dans les visas : « Vu la Constitution, notamment son article 38 » (ou « ses articles 38 et 74-1 »)
CONSTITUTION = re.compile(r"Vu la Constitution[^;]*", re.IGNORECASE)
NUM_ORDO = re.compile(r"ordonnance\s+n[°o]\s*(\d{2,4}-\d+)", re.IGNORECASE)
RATIFIEE = re.compile(r"(?:est|sont)\s+ratifiée?s?", re.IGNORECASE)
HABILITE = re.compile(r"(?:prendre|légiférer)\s+par\s+(?:voie\s+d')?ordonnances?", re.IGNORECASE)
RATIFIE = re.compile(r"ratifi(?:ant|cation)[^.]{0,200}ordonnances?", re.IGNORECASE)


def champ(t, nom):
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", t)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


ratifs: list[dict] = []


def lire(archives):
    for chemin in archives:
        with tarfile.open(chemin, "r|gz") as tar:
            for membre in tar:
                tar.members = []  # sans quoi la liste des membres garde tout le stock en mémoire
                if not membre.isfile():
                    continue
                if ARTICLE.search(membre.name):
                    t = tar.extractfile(membre).read().decode("utf-8", "replace")
                    if 'nature="LOI"' in t and "ratifi" in t:
                        texte = champ(t, "BLOC_TEXTUEL")
                        cid = re.search(r'<TEXTE cid="([^"]+)"', t)
                        if RATIFIEE.search(texte):
                            # borne basse : numéros dans la phrase même qui ratifie ; borne haute : tous les numéros de
                            # l'article (listes « Sont ratifiées : 1° l'ordonnance … ; 2° … »)
                            phrases = [p for p in re.split(r"(?<=[.;])\s+", texte) if RATIFIEE.search(p)]
                            dans_phrase = {n for p in phrases for n in NUM_ORDO.findall(p)}
                            for num in dict.fromkeys(NUM_ORDO.findall(texte)):
                                ratifs.append({"ordonnance": num, "loi": cid.group(1) if cid else "",
                                               "titre_loi": champ(t, "TITRE_TXT"), "phrase": num in dans_phrase,
                                               "texte": texte[:300]})
                    continue
                if not VERSION.search(membre.name):
                    continue
                t = tar.extractfile(membre).read().decode("utf-8", "replace")
                nature = champ(t, "NATURE")
                if nature not in ("ORDONNANCE", "LOI"):
                    continue
                titre = champ(t, "TITREFULL")
                visas = champ(t, "VISAS")
                if nature == "ORDONNANCE":
                    vc = CONSTITUTION.search(visas)
                    articles = re.findall(r"\b(\d{2}(?:-\d)?)\b", vc.group(0)) if vc else []
                    famille = "ordonnance"
                    art38 = ",".join(articles)
                elif RATIFIE.search(titre):
                    famille, art38 = "ratification", ""
                elif HABILITE.search(titre):
                    famille, art38 = "habilitation", ""
                else:
                    continue
                yield {
                    "cid": champ(t, "CID") or champ(t, "ID"),
                    "nature": nature,
                    "famille": famille,
                    "num": (NUM_ORDO.search(titre) or [None, ""])[1],
                    "constitution": art38,
                    "date_texte": champ(t, "DATE_TEXTE"),
                    "date_publi": champ(t, "DATE_PUBLI"),
                    "nor": champ(t, "NOR"),
                    "titre": titre,
                    "visas": visas[:400],
                }


def main():
    cles = ["cid", "nature", "famille", "num", "constitution", "date_texte", "date_publi", "nor", "titre", "visas"]
    w = csv.DictWriter(sys.stdout, cles)
    w.writeheader()
    vus = set()
    for x in lire(sys.argv[1:]):
        if x["cid"] in vus:
            continue
        vus.add(x["cid"])
        w.writerow(x)
    with open(sys.argv[1].rsplit("/", 1)[0] + "/ratifications.csv", "w", newline="") as f:
        r = csv.DictWriter(f, ["ordonnance", "loi", "titre_loi", "phrase", "texte"])
        r.writeheader()
        r.writerows(ratifs)


if __name__ == "__main__":
    main()
