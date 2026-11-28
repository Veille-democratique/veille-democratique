"""Fichiers sources du jalon 3 : archives de l'Assemblée nationale utilisées, avec leur empreinte.

Écrit `sources.json`, envoyé au serveur avec les autres fichiers et affiché sur la page « Comment ces chiffres
sont produits » des listes de mots, comme les fichiers sources des jalons 1 et 2 (demande du porteur du
20/11/2026). Pour chaque archive : adresse, date de publication (en-tête Last-Modified, gardé comme date du
fichier par `curl -R`), MD5 publié par l'Assemblée sur sa page de téléchargement et MD5 calculé sur la copie.

Pour chaque archive, une requête HEAD (date de la version en ligne) puis, si la copie est cette version,
la page qui publie son MD5 : huit requêtes au plus, une à la fois, à deux secondes d'intervalle. Si
l'Assemblée a publié une version plus récente depuis le téléchargement, le MD5 n'est pas comparé et la date
de cette version est notée. Un MD5 publié différent du MD5 calculé n'arrête pas l'envoi : les deux sont
publiés, comme aux jalons 1 et 2.

Usage : python3 -I cr_sources.py <data/raw/an> <sources.json>
"""

import datetime as dt
import email.utils
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

AN = "https://data.assemblee-nationale.fr"
CR = "/static/openData/repository/{leg}/vp/syceronbrut/syseron.xml.zip"
AMO = (
    "/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/"
    "AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip"
)
# (source, législature, adresse du fichier, page qui publie son MD5, copie locale relative à data/raw/an)
ARCHIVES = [
    (
        "Comptes rendus des débats",
        15,
        AN + CR.format(leg=15),
        AN + "/archives-anterieures/archives-15e/debats-en-seance-publique",
        "cr15/syceron15.zip",
    ),
    (
        "Comptes rendus des débats",
        16,
        AN + CR.format(leg=16),
        AN + "/archives-16e/debats",
        "cr16/syceron16.zip",
    ),
    (
        "Comptes rendus des débats",
        17,
        AN + CR.format(leg=17),
        AN + "/travaux-parlementaires/debats",
        "cr17/syceron17.zip",
    ),
    (
        "Députés, mandats et organes (AMO30)",
        None,
        AN + AMO,
        AN + "/acteurs/historique-des-deputes",
        "amo30.json.zip",
    ),
]
ENTETES = {"User-Agent": "veille-democratique (collecte des donnees ouvertes)"}


def md5_publie(html: str, url: str) -> str:
    """Premier hash de 32 caractères qui suit le lien vers le fichier (même règle qu'au jalon 1)."""
    chemin = url.removeprefix(AN)
    position = html.find(chemin)
    if position < 0:
        return ""
    trouve = re.search(r"\b[0-9a-f]{32}\b", html[position:])
    return trouve.group(0) if trouve else ""


def md5_fichier(chemin: Path) -> str:
    h = hashlib.md5()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def main(raw: Path, sortie: Path) -> None:
    res = []
    for i, (source, leg, url, page, local) in enumerate(ARCHIVES):
        chemin = raw / local
        if not chemin.is_file():
            sys.exit(f"Archive absente : {chemin}")
        if i:
            time.sleep(2)
        publie_le = dt.datetime.fromtimestamp(chemin.stat().st_mtime, dt.UTC)
        # Le MD5 de la page vaut pour la version en ligne : il ne se compare à la copie que si c'est la même.
        tete = urllib.request.Request(url, headers=ENTETES, method="HEAD")
        with urllib.request.urlopen(tete, timeout=60) as r:
            en_ligne = email.utils.parsedate_to_datetime(r.headers["Last-Modified"])
        time.sleep(2)
        publie = ""
        if en_ligne == publie_le:
            req = urllib.request.Request(page, headers=ENTETES)
            with urllib.request.urlopen(req, timeout=60) as r:
                publie = md5_publie(r.read().decode("utf-8", "replace"), url)
        calcule = md5_fichier(chemin)
        recente = en_ligne.isoformat(timespec="seconds") if en_ligne > publie_le else None
        res.append(
            {
                "source": source,
                "legislature": leg,
                "fichier": url.rsplit("/", 1)[-1],
                "url": url,
                "page_md5": page,
                "last_modified": publie_le.isoformat(timespec="seconds"),
                "md5_publie": publie,
                "md5_calcule": calcule,
                "version_plus_recente": recente,
                "verifie_le": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            }
        )
        if en_ligne > publie_le:
            etat = f"version plus récente en ligne ({en_ligne:%d/%m/%Y}), MD5 non comparé"
        else:
            etat = "conforme" if publie == calcule else ("MD5 non publié" if not publie else "MD5 DIFFÉRENT")
        print(f"   {local} : {etat}")
    sortie.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(res)} archives décrites dans {sortie.name}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
