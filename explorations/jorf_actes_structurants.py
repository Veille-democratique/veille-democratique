"""Registre des actes structurants (étude 3 de la refonte de l'analyse, docs/synthese/refonte-analyse.md § 8) :
volume des textes candidats au Journal officiel. Lit en flux le stock JORF de la DILA et écrit une ligne par
texte (première version lue) de nature loi, ordonnance ou décret publié depuis 1990 : identifiant, nature,
numéro, dates, titre. Le classement selon les critères se fait ensuite hors ligne, sur ce fichier.

    systemd-run --user --scope -p MemoryMax=2G -p MemorySwapMax=0 nice -n 19 \
        python3 -I explorations/jorf_actes_structurants.py ARCHIVE.tar.gz > actes.csv
    … python3 -I explorations/jorf_actes_structurants.py --cibles ARCHIVE.tar.gz > cibles.csv

Avec `--strict` : même chose, le texte de la liste devant figurer dans la proposition qui le modifie.

Avec `--cibles` : une ligne par loi ou ordonnance (depuis 1990) dont un article modifie l'un des textes de la
liste CIBLES, fixée le 05/12/2026 avant le compte (critère « texte modifié », plus sûr que le titre : les lois
« portant diverses dispositions » cachent des articles sur ces matières).

Script d'exploration, pas du code de production.
"""

import csv
import html
import re
import sys
import tarfile

BALISE = re.compile(r"<[^>]+>")
VERSION = re.compile(r"texte/version/.*(JORFTEXT\d+)\.xml$")
NATURES = {"LOI", "LOI_CONSTIT", "LOI_ORGANIQUE", "ORDONNANCE", "DECRET"}


def champ(t, nom):
    m = re.search(rf"<{nom}>([\s\S]*?)</{nom}>", t)
    return " ".join(html.unescape(BALISE.sub(" ", m.group(1))).split()) if m else ""


ARTICLE = re.compile(r"article/.*JORFARTI\d+\.xml$")
CIBLES = {
    "Constitution (ordonnance n° 58-1067, Conseil constitutionnel)": r"58-1067",
    "code électoral": r"code électoral",
    "code de la sécurité intérieure": r"code de la sécurité intérieure",
    "état d'urgence (loi n° 55-385)": r"55-385",
    "associations (loi du 1er juillet 1901)": r"1er juillet 1901",
    "réunions publiques (loi du 30 juin 1881)": r"30 juin 1881",
    "presse (loi du 29 juillet 1881)": r"29 juillet 1881",
    "communication audiovisuelle (loi n° 86-1067)": r"86-1067",
    "informatique et libertés (loi n° 78-17)": r"78-17",
    "Défenseur des droits (loi organique n° 2011-333)": r"2011-333",
    "autorités indépendantes (loi n° 2017-55)": r"2017-55",
    "financement de la vie politique (loi n° 88-227)": r"88-227",
}
CIBLES = {k: re.compile(v) for k, v in CIBLES.items()}
MODIFIE = re.compile(
    r"(?:est|sont) (?:ainsi )?(?:modifiée?s?|complétée?s?|abrogée?s?|insérée?s?|remplacée?s?|"
    r"rédigée?s?|rétablie?s?)",
    re.IGNORECASE,
)


def touche(texte, rx, strict):
    """Large : le texte cité et un verbe de modification dans l'article. Strict : le texte cité figure dans la
    proposition qui précède le verbe (jusqu'au « : », au « ; » ou à la fin de phrase précédents, 300 caractères au plus), comme dans
    « Le code électoral est ainsi modifié » ou « L'article 3 de la loi n° 55-385 … est complété »."""
    if not strict:
        return bool(rx.search(texte))
    for m in MODIFIE.finditer(texte):
        avant = re.split(
            r"[:;]|(?<![A-Z])\.\s+(?=[A-ZÉÈÀÂ«])",
            texte[max(0, m.start() - 300) : m.start()],
        )[-1]
        if rx.search(avant):
            return True
    return False


def cibles(chemins, strict=False):
    vus = {}
    for chemin in chemins:
        with tarfile.open(chemin, "r|gz") as tar:
            for membre in tar:
                tar.members = []
                if not membre.isfile() or not ARTICLE.search(membre.name):
                    continue
                t = tar.extractfile(membre).read().decode("utf-8", "replace")
                n = re.search(r'<TEXTE[^>]*nature="([A-Z_]+)"', t)
                if not n or n.group(1) not in NATURES - {"DECRET"}:
                    continue
                cid = re.search(r'<TEXTE[^>]*cid="([^"]+)"', t)
                date = re.search(r'date_publi="(\d{4}-\d\d-\d\d)"', t)
                if not cid or (date and date.group(1) < "1990"):
                    continue
                texte = champ(t, "BLOC_TEXTUEL")
                if not MODIFIE.search(texte):
                    continue
                for nom, rx in CIBLES.items():
                    if touche(texte, rx, strict):
                        vus.setdefault(cid.group(1), set()).add(nom)
    w = csv.writer(sys.stdout)
    w.writerow(["id", "cibles"])
    for i, c in sorted(vus.items()):
        w.writerow([i, " ; ".join(sorted(c))])


def main(chemins):
    vus = set()
    w = csv.writer(sys.stdout)
    w.writerow(["id", "nature", "numero", "date_texte", "date_publi", "titre"])
    for chemin in chemins:
        with tarfile.open(chemin, "r|gz") as tar:
            for membre in tar:
                tar.members = []  # sans quoi la liste des membres garde tout le stock en mémoire
                m = VERSION.search(membre.name) if membre.isfile() else None
                if not m or m.group(1) in vus:
                    continue
                t = tar.extractfile(membre).read(20000).decode("utf-8", "replace")
                nature = champ(t, "NATURE")
                publi = champ(t, "DATE_PUBLI")
                if nature not in NATURES or publi[:4] < "1990":
                    continue
                vus.add(m.group(1))
                w.writerow(
                    [
                        m.group(1),
                        nature,
                        champ(t, "NUM"),
                        champ(t, "DATE_TEXTE"),
                        publi,
                        champ(t, "TITREFULL"),
                    ]
                )


if __name__ == "__main__":
    if sys.argv[1] == "--cibles":
        cibles(sys.argv[2:])
    elif sys.argv[1] == "--strict":
        cibles(sys.argv[2:], strict=True)
    else:
        main(sys.argv[1:])
