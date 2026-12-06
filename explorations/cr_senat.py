"""Jalon 5, lot 4 : occurrences des listes dans les comptes rendus intégraux du Sénat (docs/sources/senat_comptes_rendus.md).

Usage :
  python3 -I explorations/cr_senat.py extraire <cri.zip> <ODSEN_HISTOGROUPES.csv> <export_sens.zip> <occurrences-senat.jsonl>
      Lit les jours de séance depuis le 01/01/2010 (jusqu'au 06/12/2026 : depuis le 21/06/2017) et écrit une ligne JSON par
      occurrence, au même format que cr_listes.py (champ « chambre » en plus, « legislature » vide : le Sénat ne
      suit pas les législatures). Mêmes motifs (registre public), même règle pour deux expressions qui commencent
      au même endroit.
  python3 -I explorations/cr_senat.py mots <cri.zip> <mots-senat.json>
      Mots prononcés et mots témoins par mois (dénominateur des taux pour un million de mots).

Orateurs : membre du Gouvernement si la qualité (attribut « qua » ou texte « cri:orateurqualite ») le dit ;
sénateur si l'intervenant est de type 1 avec un matricule ; autre orateur sinon. Groupe : code du groupe à la date
de la séance, lu par le matricule dans ODSEN_HISTOGROUPES, puis son **libellé à cette date** (table `libgrppol` de
la base des sénateurs, export_sens.zip : « Les Républicains » pour le code UMP depuis le 02/06/2015, « SER » pour
SOC depuis le 05/10/2020). Le code ne suit pas les changements de nom, et le « nom court » d'ODSEN_HISTOGROUPES est
le nom actuel (revue de nuit n° 19, S1) : ni l'un ni l'autre n'est affiché.
Limite connue : le Sénat ne marque pas les interruptions (« interruption » vaut toujours faux).
Les fichiers ne sont pas du XML bien formé : lecture par html.parser, sans dépendance.
"""

import csv
import io
import json
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path

DEBUT = "2010-01-01"  # débats depuis 2010, décision du porteur du 06/12/2026 (docs/jalon5/etude-frise-et-2010.md)
CONTEXTE = 400  # comme cr_listes.py
MOT = re.compile(r"\w+")
TEMOINS = {
    "amendement": re.compile(r"\bamendements?\b", re.IGNORECASE),
    "commission": re.compile(r"\bcommissions?\b", re.IGNORECASE),
    "article": re.compile(r"\barticles?\b", re.IGNORECASE),
}
FICHIER = re.compile(r"cri/d(\d{4})(\d{2})(\d{2})\.xml$")

# Mêmes listes que cr_listes.py (copie : script lancé avec -I).
REGISTRE = Path(__file__).resolve().parent.parent / "docs/jalon3/registre.json"
LISTES = {}
for _f in json.loads(REGISTRE.read_text(encoding="utf-8"))["fiches"]:
    # une expression retirée avant tout classement (« extraction » : false dans son retrait, liste I9, 26/11/2026)
    # n'a rien à conserver : elle n'est plus extraite, comme le hors liste
    if not _f["liste"].startswith("hors liste") and _f.get("retrait", {}).get("extraction", True):
        LISTES.setdefault(_f["liste"], {})[_f["expression"]] = _f["motif"]
MOTIFS = [
    (liste, expr, re.compile(r"\b" + m, re.IGNORECASE))
    for liste, exprs in LISTES.items()
    for expr, m in exprs.items()
]
FILTRE = re.compile(
    "|".join(r"\b(?:" + m + ")" for exprs in LISTES.values() for m in exprs.values()),
    re.IGNORECASE,
)


def nom_usuel(nom):
    """« Éric BOCQUET » -> « Éric Bocquet » ; particules en minuscules (« DE », « DU », « DES »)."""
    mots = []
    for m in nom.split():
        if m.isupper():
            m = m.lower() if m in ("DE", "DU", "DES", "D'") else m.title()
        mots.append(m)
    return " ".join(mots)


def membre_gouvernement(qualite):
    q = qualite.lower().replace("’", "'")
    return "ministre" in q or "secrétaire d'état" in q or "garde des sceaux" in q


class Lecteur(HTMLParser):
    """Paragraphes du corps du compte rendu : (id, intervenant, qualité lue dans le texte, texte)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.corps = False
        self.intervenant = None
        self.par = None
        self.nom = 0  # dans cri:orateurnom
        self.qualite = 0  # dans cri:orateurqualite
        self.paragraphes = []

    def handle_starttag(self, tag, attrs):
        if tag == "cri:corps":
            self.corps = True
        if not self.corps:
            return
        if tag == "cri:intervenant":
            self.intervenant = dict(attrs)
        elif tag == "p":
            self.par = {"id": dict(attrs).get("id", ""), "texte": [], "qualite": [], "intervenant": self.intervenant}
        elif tag == "cri:orateurnom":
            self.nom += 1
        elif tag == "cri:orateurqualite":
            self.qualite += 1

    def handle_endtag(self, tag):
        if tag == "cri:intervenant":
            self.intervenant = None
        elif tag == "p" and self.par is not None:
            self.paragraphes.append(self.par)
            self.par = None
        elif tag == "cri:orateurnom":
            self.nom -= 1
        elif tag == "cri:orateurqualite":
            self.qualite -= 1

    def handle_data(self, data):
        if self.par is None or self.nom:
            return
        if self.qualite:
            # la qualité n'est écrite qu'au premier paragraphe de l'intervention : gardée pour les suivants
            self.par["qualite"].append(data)
            if self.intervenant is not None:
                self.intervenant.setdefault("_qualite", []).append(data)
        else:
            self.par["texte"].append(data)


def jours(archive):
    z = zipfile.ZipFile(archive)
    for nom in sorted(z.namelist()):
        m = FICHIER.match(nom)
        if not m:
            continue
        jour = "-".join(m.groups())
        if jour < DEBUT:
            continue
        # Une séance ne peut pas être publiée avant d'avoir eu lieu : un fichier daté après sa date dans l'archive
        # est mal nommé (d20261204.xml, daté du 06/01/2026 dans l'archive, est une autre version de la séance du
        # 04/12/2025 : revue de nuit n° 20, M1) ; il est écarté et signalé
        a, mo, j = z.getinfo(nom).date_time[:3]
        publie = f"{a:04d}-{mo:02d}-{j:02d}"
        if jour > publie:
            print(f"écarté : {nom}, séance du {jour} publiée le {publie}", file=sys.stderr)
            continue
        lecteur = Lecteur()
        lecteur.feed(z.read(nom).decode("latin-1"))
        lecteur.close()
        yield jour, lecteur.paragraphes


def propre(morceaux):
    return " ".join("".join(morceaux).split())


def lire_groupes(chemin):
    """{matricule : [(debut, fin, code)]} ; les lignes « % » de tête sont des commentaires."""
    lignes = [x for x in Path(chemin).read_text(encoding="latin-1").splitlines() if not x.startswith("%")]
    groupes = {}
    for r in csv.DictReader(io.StringIO("\n".join(lignes))):
        debut = (r["Date de début d'appartenance"] or "0000")[:10]
        fin = (r["Date de fin d'appartenance"] or "9999")[:10]
        groupes.setdefault(r["Matricule"], []).append((debut, fin, r["Code du groupe politique"]))
    return groupes


# Libellés courts manifestement réécrits dans libgrppol (lue le 06/12/2026, débats depuis 2010) : le groupe
# communiste du 01/10/2011 au 08/07/2015 s'appelle « Communiste républicain et citoyen » (CRC ; CRCE n'existe
# que du 03/10/2017 au 02/10/2023), et le groupe socialiste du 11/01/2012 au 10/06/2015 « Groupe socialiste et
# apparentés » (libellé long de la même ligne ; SOCR ne vient qu'en juillet 2015). Clé : (code, début de la ligne).
CORRECTIONS_LIBELLES = {("CRC", "2011-10-01"): "CRC", ("SOC", "2012-01-11"): "SOC"}


def lire_libelles(export):
    """{code : [(debut, fin, libellé court)]} depuis la table libgrppol du dump PostgreSQL (export_sens.zip)."""
    res = {}
    with zipfile.ZipFile(export) as z, z.open(z.namelist()[0]) as f:
        dans = False
        for ligne in io.TextIOWrapper(f, encoding="utf-8"):
            if ligne.startswith("COPY libgrppol "):
                dans = True
                continue
            if dans:
                if ligne.startswith("\\."):
                    break
                c = ligne.rstrip("\n").split("\t")
                fin = "9999" if c[2] == "\\N" else c[2][:10]
                # libellé court ; s'il est long (« Communiste républicain et citoyen »), le libellé
                # « Groupe CRC » sans « Groupe » (20 caractères au plus en base)
                nom = c[4] if len(c[4]) <= 20 else c[5].removeprefix("Groupe ").removeprefix("du ")
                nom = CORRECTIONS_LIBELLES.get((c[0], c[1][:10]), nom)
                res.setdefault(c[0], []).append((c[1][:10], fin, nom[:20]))
    return res


def libelle_a(libelles, code, jour):
    for debut, fin, nom in libelles.get(code, ()):
        if debut <= jour <= fin:
            return nom
    return None


def groupe_a(groupes, matricule, jour):
    for debut, fin, code in groupes.get(matricule, ()):
        if debut <= jour <= fin:
            return code
    return None


def url_seance(jour):
    a, m, j = jour.split("-")
    return f"https://www.senat.fr/seances/s{a}{m}/s{a}{m}{j}/s{a}{m}{j}_mono.html"


def extraire(archive, histogroupes, export, sortie):
    groupes = lire_groupes(histogroupes)
    libelles = lire_libelles(export)
    sans_libelle = {}
    n = 0
    with open(sortie, "w", encoding="utf-8") as out:
        for jour, paragraphes in jours(archive):
            seance = "SEN" + jour.replace("-", "")
            for p in paragraphes:
                s = propre(p["texte"])
                if not s or not FILTRE.search(s):
                    continue
                iv = p["intervenant"] or {}
                nom = " ".join(f"{iv.get('civ', '')} {nom_usuel(iv.get('nom', ''))}".split())
                qualite = propre(iv.get("_qualite", p["qualite"])).rstrip(" .,") or iv.get("qua", "").rstrip(" .")
                if membre_gouvernement(qualite) or membre_gouvernement(iv.get("qua", "")):
                    categorie, groupe, acteur = "Gouvernement", None, ""
                elif iv.get("type") == "1" and iv.get("mat"):
                    code = groupe_a(groupes, iv["mat"], jour)
                    groupe = libelle_a(libelles, code, jour) if code else None
                    if code and groupe is None:
                        sans_libelle[code] = sans_libelle.get(code, 0) + 1
                        groupe = code  # signalé à la fin : libellé absent à cette date
                    categorie = "sénateur"
                    acteur = iv["mat"]  # matricule (lien vers la fiche du sénateur, 27/11/2026)
                else:
                    categorie, groupe, acteur = "autre orateur", None, ""
                    nom = ""  # autres orateurs : qualité seulement (comme à l'Assemblée)
                trouvees = {}
                for liste, expr, rx in MOTIFS:
                    for x in rx.finditer(s):
                        occ = trouvees.setdefault(
                            x.start(), {"fin": x.end(), "listes": [], "expressions": [], "par_liste": {}}
                        )
                        if x.end() > occ["par_liste"].get(liste, (0, ""))[0]:
                            occ["par_liste"][liste] = (x.end(), expr)
                        if x.end() > occ["fin"]:
                            occ["fin"] = x.end()
                            # une liste ne figure qu'une fois, même si sa plus longue expression commence au même endroit
                            # qu'une autre de la même liste (« vidéoprotection » et « vidéoprotection algorithmique », 26/11/2026)
                            if liste in occ["listes"]:
                                occ["listes"].remove(liste)
                            occ["listes"].insert(0, liste)
                            occ["expressions"].insert(0, expr)
                            continue
                        if liste not in occ["listes"]:
                            occ["listes"].append(liste)
                        if expr not in occ["expressions"]:
                            occ["expressions"].append(expr)
                for a, occ in sorted(trouvees.items()):
                    b = occ["fin"]
                    debut = max(0, a - CONTEXTE)
                    out.write(json.dumps({
                        "id": f"{seance}-{p['id']}-{a}", "chambre": "senat", "legislature": None, "jour": jour,
                        "seance": seance, "url": url_seance(jour) + "#" + p["id"],
                        "listes": occ["listes"], "expressions": occ["expressions"],
                        "expression_par_liste": {k: e for k, (_, e) in occ["par_liste"].items()}, "forme": s[a:b],
                        "orateur": nom, "qualite": qualite, "categorie": categorie, "groupe": groupe,
                        "acteur": acteur, "interruption": False, "extrait": s[debut : b + CONTEXTE], "position": [a - debut, b - debut],
                    }, ensure_ascii=False) + "\n")  # fmt: skip
                    n += 1
    print(f"{n} occurrences écrites dans {sortie}")
    if sans_libelle:
        print(f"Attention, codes de groupe sans libellé à la date (code gardé) : {sans_libelle}")


def mots(archive, sortie):
    par_mois = {}
    for jour, paragraphes in jours(archive):
        c = par_mois.setdefault(jour[:7], {"mots": 0, **{t: 0 for t in TEMOINS}})
        for p in paragraphes:
            s = propre(p["texte"])
            c["mots"] += len(MOT.findall(s))
            for t, rx in TEMOINS.items():
                c[t] += len(rx.findall(s))
    res = [{"chambre": "senat", "mois": m, **c} for m, c in sorted(par_mois.items())]
    Path(sortie).write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(res)} mois ; {sum(x['mots'] for x in res):,} mots".replace(",", " "))


if __name__ == "__main__":
    commande, *args = sys.argv[1:] or ["?"]
    if commande == "extraire" and len(args) == 4:
        extraire(*args)
    elif commande == "mots" and len(args) == 2:
        mots(*args)
    else:
        sys.exit(__doc__)
