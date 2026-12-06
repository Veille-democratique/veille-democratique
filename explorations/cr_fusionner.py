"""Jalon 5 : réunit les fichiers de l'Assemblée (data/jalon3) et du Sénat (data/jalon5) dans un dossier d'envoi.

Usage :
  python3 -I explorations/cr_fusionner.py <data/jalon3> <data/jalon5> <dossier d'envoi> <cri.zip>
      <ODSEN_HISTOGROUPES.csv> <export_sens.zip>

Le dossier d'envoi reçoit les quatre fichiers attendus par l'import et par deploiement/envoyer_listes.sh :
occurrences.jsonl, classement-v7.jsonl, mots.json et sources.json. Les lignes du Sénat portent « chambre » =
« senat ». L'import refuse une occurrence sans classement : la fusion le vérifie aussi, avant l'envoi.
Assemblée de 2010 à juin 2017 (13e et 14e législatures, pages HTML lues par cr_an_html.py, décision du 06/12/2026) :
occurrences-html.jsonl et mots-html.json de data/jalon3, ajoutés s'ils existent ; leur classement est dans
classement-v7.jsonl, avec celui des autres législatures.
Les entrées du Sénat dans sources.json donnent l'archive cri.zip et les deux fichiers des groupes des sénateurs
(adresse, date du fichier, MD5 calculé ; aucun MD5 publié par le Sénat).
"""

import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

URL_CRI = "https://data.senat.fr/data/debats/cri.zip"
URL_SENATEURS = "https://data.senat.fr/data/senateurs/"


def lignes(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [x if x.endswith("\n") else x + "\n" for x in f if x.strip()]


def md5(chemin):
    h = hashlib.md5()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _source(nom, chemin, url):
    modif = dt.datetime.fromtimestamp(os.path.getmtime(chemin), dt.UTC).isoformat(
        timespec="seconds"
    )
    return {
        "source": nom,
        "legislature": None,
        "fichier": Path(chemin).name,
        "url": url,
        "last_modified": modif,
        "md5_publie": None,
        "md5_calcule": md5(chemin),
    }


def fusionner(j3, j5, sortie, cri, histogroupes, export_sens):
    j3, j5, sortie = Path(j3), Path(j5), Path(sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    html = j3 / "occurrences-html.jsonl"
    occ_an = lignes(j3 / "occurrences.jsonl") + (lignes(html) if html.exists() else [])
    occ = occ_an + lignes(j5 / "occurrences-senat.jsonl")
    cl = lignes(j3 / "classement-v7.jsonl") + lignes(j5 / "classement-senat-v7.jsonl")
    ids = {json.loads(x)["id"] for x in occ}
    classes = {json.loads(x)["id"] for x in cl}
    if len(ids) != len(occ):
        sys.exit("Identifiants en double entre les deux chambres.")
    manque = ids - classes
    if manque:
        sys.exit(
            f"{len(manque)} occurrences sans classement, dont {sorted(manque)[:3]}"
        )
    mots_html = j3 / "mots-html.json"
    mots = (
        (json.loads(mots_html.read_text(encoding="utf-8")) if mots_html.exists() else [])
        + json.loads((j3 / "mots.json").read_text(encoding="utf-8"))
        + json.loads((j5 / "mots-senat.json").read_text(encoding="utf-8"))
    )
    sources = json.loads((j3 / "sources.json").read_text(encoding="utf-8"))
    sources = [s for s in sources if not s.get("source", "").startswith("SENAT_")]
    if (j3 / "sources-html.json").exists():
        sources = json.loads((j3 / "sources-html.json").read_text(encoding="utf-8")) + sources
    sources += [
        _source("SENAT_CRI", cri, URL_CRI),
        _source("SENAT_GROUPES", histogroupes, URL_SENATEURS + Path(histogroupes).name),
        _source("SENAT_SENATEURS", export_sens, URL_SENATEURS + Path(export_sens).name),
    ]
    (sortie / "occurrences.jsonl").write_text("".join(occ), encoding="utf-8")
    (sortie / "classement-v7.jsonl").write_text("".join(cl), encoding="utf-8")
    (sortie / "mots.json").write_text(
        json.dumps(mots, ensure_ascii=False, indent=0), encoding="utf-8"
    )
    (sortie / "sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(
        f"{len(occ)} occurrences ({len(occ) - len(occ_an)} du Sénat) dans {sortie}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    fusionner(*sys.argv[1:])
