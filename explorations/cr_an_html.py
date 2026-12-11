"""Débats depuis 2010 (docs/jalon5/etude-frise-et-2010.md, § 3.2) : comptes rendus intégraux de l'Assemblée
des 13e et 14e législatures, publiés en pages HTML seulement (pas de XML « syceron » avant la 15e).

Usage :
  python3 -I explorations/cr_an_html.py telecharger <dossier>
      Lit les index des 13e et 14e législatures puis télécharge les séances du 01/01/2010 au 20/06/2017,
      une page toutes les 3 secondes, une seule fois (une page déjà présente n'est pas redemandée). Écrit
      <dossier>/seances.json (législature, session, numéro, date lue dans l'index, adresse).
  python3 -I explorations/cr_an_html.py extraire <dossier> <dossier data/raw/an> <occurrences.jsonl>
      Même format que cr_listes.py (« url » en plus : page de la séance et ancre). Écrit aussi
      sources-html.json à côté (une entrée par législature, au format de sources.json : index des comptes
      rendus, date du dernier téléchargement, MD5 des pages lues), repris par cr_fusionner.py.
  python3 -I explorations/cr_an_html.py mots <dossier> <mots.json>
      Mots prononcés et mots témoins par mois, même format que cr_indicateurs.py mots.

Trois mises en page : iso-8859-1 avec une ancre « ANCR… » par paragraphe (début 2010), iso-8859-1 sans
ancre par paragraphe (2010 à 2013 environ), utf-8 avec des ancres « P123456 » (ensuite). Règles communes :
- zone lue : du premier titre de présidence (« Présidence de M. … », le sommaire est avant) au commentaire
  RSPEAK_STOP, sans les paragraphes avec une classe ou un alignement, ni la signature du service ;
- un paragraphe qui commence par un nom en gras ouvre une intervention ; le nom porte le lien vers la fiche
  du député (/tribun/fiches_id/NNN.asp, NNN = identifiant PANNN des données de l'Assemblée), la qualité suit
  en italique ou après une virgule ; les paragraphes suivants, sans nom, continuent l'intervention ;
- « M. le président » sans lien (mises en page anciennes) : député nommé dans le titre de présidence ;
- identifiant d'une occurrence : séance, rang du paragraphe dans la page, position ; le lien mène à la
  dernière ancre qui précède le paragraphe.
Limite connue : les pages ne marquent pas les interruptions (« interruption » vaut toujours faux, comme au
Sénat).
"""

import collections
import html
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cr_listes

SITE = "https://www.assemblee-nationale.fr"
AGENT = {"User-Agent": "veille-democratique (lecture des comptes rendus, une page toutes les 3 s)"}
DEBUT, FIN = "2010-01-01", "2017-06-20"
SESSIONS = {
    "13": ["2009-2010", "2009-2010-extra", "2009-2010-extra2", "2010-2011", "2010-2011-extra",
           "2010-2011-extra2", "2010-2011-extra3", "2011-2012"],
    "14": ["2011-2012-extra", "2011-2012-extra2", "2012-2013", "2012-2013-extra", "2012-2013-extra2",
           "2012-2013-extra3", "2013-2014", "2013-2014-extra", "2013-2014-extra2", "2013-2014-extra3", "2014-2015",
           "2014-2015-extra", "2014-2015-extra2", "2015-2016", "2015-2016-extra", "2015-2016-extra2", "2016-2017"],
}  # fmt: skip
MOIS = {
    m: i
    for i, m in enumerate(
        [
            "janvier", "février", "mars", "avril", "mai", "juin",
            "juillet", "août", "septembre", "octobre", "novembre", "décembre",
        ],
        1,
    )
}
DATE = re.compile(r"(\d{1,2})(?:er)?\s+(" + "|".join(MOIS) + r")\s+(\d{4})", re.IGNORECASE)
CONTEXTE = cr_listes.CONTEXTE
MOT = re.compile(r"\w+")
TEMOINS = {
    "amendement": re.compile(r"\bamendements?\b", re.IGNORECASE),
    "commission": re.compile(r"\bcommissions?\b", re.IGNORECASE),
    "article": re.compile(r"\barticles?\b", re.IGNORECASE),
}


def date_fr(texte):
    m = DATE.search(texte)
    return f"{m.group(3)}-{MOIS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}" if m else None


def decoder(octets):
    m = re.search(rb"charset=([\w-]+)", octets[:2000])
    return octets.decode(m.group(1).decode() if m else "utf-8", errors="replace")


def lire(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
        return r.read()


def telecharger(dossier):
    dossier = Path(dossier)
    liste = dossier / "seances.json"
    seances = json.loads(liste.read_text(encoding="utf-8")) if liste.exists() else []
    vues = {(s["legislature"], s["session"]) for s in seances}
    for leg, sessions in SESSIONS.items():
        for session in sessions:
            if (leg, session) in vues:
                continue
            index = decoder(lire(f"{SITE}/{leg}/cri/{session}/"))
            time.sleep(3)
            # chaque lien de séance prend la dernière date écrite avant lui dans l'index
            jour, trouvees = None, {}
            for m in re.finditer(r'href="(\d{8})\.asp|' + DATE.pattern, index, re.IGNORECASE):
                if m.group(1):
                    trouvees.setdefault(m.group(1), jour)
                else:
                    jour = date_fr(m.group(0))
            for num, jour in sorted(trouvees.items()):
                seances.append({"legislature": leg, "session": session, "numero": num, "jour_index": jour,
                                "url": f"{SITE}/{leg}/cri/{session}/{num}.asp"})  # fmt: skip
            liste.write_text(json.dumps(seances, ensure_ascii=False, indent=0), encoding="utf-8")
            print(f"{leg}e législature, {session} : {len(trouvees)} séances", flush=True)
    a_lire = [s for s in seances if s["jour_index"] and DEBUT <= s["jour_index"] <= FIN]
    print(f"{len(a_lire)} séances du {DEBUT} au {FIN}", flush=True)
    for i, s in enumerate(a_lire, 1):
        f = dossier / s["legislature"] / s["session"] / f"{s['numero']}.html"
        if f.exists():
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            octets = lire(s["url"])
        except Exception as e:  # noqa: BLE001  (page absente : signalée, les autres continuent)
            print(f"ÉCHEC {s['url']} : {e}", flush=True)
        else:
            f.with_suffix(".tmp").write_bytes(octets)
            f.with_suffix(".tmp").rename(f)
        if i % 100 == 0:
            print(f"{i}/{len(a_lire)}", flush=True)
        time.sleep(3)
    print("téléchargement terminé", flush=True)


FICHE = re.compile(r"/tribun/fiches_id/(\d+)\.asp")


PRESIDENCE = re.compile(r"^(?:M\.?|Mme\.?)\s*(?:le président|la présidente)$", re.IGNORECASE)
SIGNATURE = re.compile(
    r"(?:Le Directeur|La Directrice|Le directeur|La directrice) du service du compte rendu"
)


class Lecteur(HTMLParser):
    """Paragraphes du compte rendu : {ancre, gras, fiche, qualite, texte}. « gras » : texte du nom en gras qui ouvre
    le paragraphe (vide sinon) ; « qualite » : italique qui suit immédiatement le nom."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pars, self.p, self.etat = [], None, None
        # zone lue ; compte rendu commencé ; dernière ancre
        self.zone, self.actif, self.derniere = False, False, ""
        self.titre, self.president = None, ""  # titre de présidence en cours de lecture ; nom de qui préside

    def handle_comment(self, data):
        # zone lue, commune aux trois mises en page : entre RSPEAK_START et RSPEAK_STOP
        if "RSPEAK_START" in data:
            self.zone = True
        elif "RSPEAK_STOP" in data:
            self._fermer()
            self.actif = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        # le compte rendu commence au premier titre de présidence (« Présidence de M. … ») : le sommaire est avant
        if tag == "h5" and "presidence" in (a.get("class") or "") and self.zone:
            self.actif, self.titre = True, []
        if tag == "a" and a.get("name"):
            if self.p is None:
                self.derniere = a["name"]
            elif not self.p["ancre_propre"]:
                self.p["ancre_propre"] = a["name"]  # la première ancre du paragraphe (puis « INTER »…)
        if tag == "p":
            self._fermer()
            # paragraphes du sommaire, de la navigation et de la signature : avec une classe ou un alignement
            vide = {
                "ancre_propre": "",
                "gras": "",
                "fiche": "",
                "qualite": "",
                "texte": [],
                "president": self.president,
            }
            self.p = vide if self.actif and not a.get("class") and not a.get("align") else None
            self.etat = "debut"
        elif self.p is None or tag == "a" and a.get("name"):
            return
        elif tag == "b" and self.etat == "debut":
            self.etat = "gras"
        elif tag == "a" and self.etat == "gras" and (m := FICHE.search(a.get("href") or "")):
            self.p["fiche"] = m.group(1)
        elif tag == "i" and self.etat == "apres_gras":
            self.etat = "qualite"
        elif tag == "br":
            self.p["texte"].append(" ")

    def handle_endtag(self, tag):
        if tag == "h5" and self.titre is not None:
            # « Présidence de M. Marc Laffineur, » (la ligne « vice-président » qui suit ne change rien)
            m = re.match(r"Présidence de (?:M\.|Mme)\s*(.+?)[,.]?$", " ".join("".join(self.titre).split()))
            if m:
                nom = re.sub(r",?\s*vice-présidente?$", "", m.group(1).lstrip(". "))
                self.president = re.sub(r"-\s+", "-", nom)
            self.titre = None
        if self.p is None:
            return
        if tag == "b" and self.etat == "gras":
            self.etat = "apres_gras"
        elif tag == "i" and self.etat == "qualite":
            self.etat = "corps"
        elif tag == "p":
            self._fermer()

    def handle_data(self, data):
        if self.titre is not None:
            self.titre.append(data)
        if self.p is None:
            return
        if self.etat == "gras":
            self.p["gras"] += data
        elif self.etat == "qualite":
            self.p["qualite"] += data
        else:
            if data.strip():
                if self.etat == "debut":  # noqa: SIM114 (deux cas distincts, plus lisibles séparés)
                    self.etat = "corps"
                elif self.etat == "apres_gras" and data.strip(" ,.\n\t\xa0"):
                    self.etat = "corps"
            if self.etat == "apres_gras":
                return  # virgule ou point entre le nom et la qualité
            self.p["texte"].append(data)

    def _fermer(self):
        if self.p is not None:
            p = self.p
            p["ancre"] = p.pop("ancre_propre") or self.derniere
            self.derniere = p["ancre"]
            virgule = p["gras"].strip().endswith(",")
            p["gras"] = " ".join(p["gras"].split()).strip(" ,.:")
            p["qualite"] = " ".join(p["qualite"].split()).strip(" ,.…")
            p["texte"] = " ".join("".join(p["texte"]).split()).lstrip(" .,")
            # « Mme Christine Lagarde, ministre de l'économie. Il aurait… » : qualité sans italique, après la virgule
            if virgule and not p["qualite"] and (m := re.match(r"([^.!?]{3,200}?)\.\s+", p["texte"])):
                p["qualite"], p["texte"] = m.group(1), p["texte"][m.end() :]
            if SIGNATURE.match(p["texte"]):
                self.actif = False  # signature du service du compte rendu : fin du compte rendu
            else:
                self.pars.append(p)
        self.p = None


def seance(f):
    """(jour, paragraphes avec l'orateur en cours) d'une page de séance."""
    s = decoder(f.read_bytes())
    titre = re.search(r"<title>(.*?)</title>", s, re.DOTALL | re.IGNORECASE)
    jour = date_fr(html.unescape(titre.group(1))) if titre else None
    lecteur = Lecteur()
    lecteur.feed(s)
    lecteur._fermer()
    orateur = {"gras": "", "fiche": "", "qualite": "", "president": ""}
    res = []
    for i, p in enumerate(lecteur.pars):
        p["num"] = i  # rang du paragraphe dans la page (identifiant : les pages ne changent plus)
        if p["gras"]:
            orateur = {k: p[k] for k in orateur}
            # présidence sans lien vers la fiche (mises en page anciennes) : nom lu dans le titre de présidence
            if orateur["fiche"] or not PRESIDENCE.match(orateur["gras"]):
                orateur["president"] = ""
        if p["texte"]:
            res.append({**p, **orateur})
    return jour, res


def nom_cle(nom):
    return " ".join(nom.replace("\xa0", " ").replace("’", "'").lower().split())


def noms_deputes(base):
    """{« prénom nom » : uid} des acteurs d'AMO30, pour la présidence des mises en page anciennes (titre
    « Présidence de M. … », sans lien vers la fiche). Un nom porté par deux acteurs n'est pas rattaché."""
    import glob

    res = {}
    for f in glob.glob(f"{base}/amo30/json/acteur/*.json"):
        a = cr_listes.lire_json(f)["acteur"]
        uid = a["uid"]["#text"] if isinstance(a["uid"], dict) else a["uid"]
        i = a["etatCivil"]["ident"]
        cle = nom_cle(f"{i['prenom']} {i['nom']}")
        res[cle] = None if cle in res else uid
    return {k: v for k, v in res.items() if v}


def membre_gouvernement(qualite):
    """Comme cr_listes.py, plus deux qualités écrites seules dans ces pages (« garde des sceaux » pour la ministre
    de la justice, « haut-commissaire ») ; le XML de la 15e législature écrit « garde des sceaux, ministre de la
    justice »."""
    q = qualite.lower().replace("’", "'").replace("-", " ")
    return cr_listes.membre_gouvernement(qualite) or "garde des sceaux" in q or "haut commissaire" in q


def fichiers(dossier):
    dossier = Path(dossier)
    for s in json.loads((dossier / "seances.json").read_text(encoding="utf-8")):
        f = dossier / s["legislature"] / s["session"] / f"{s['numero']}.html"
        if s["jour_index"] and DEBUT <= s["jour_index"] <= FIN and f.exists():
            yield s, f


def extraire(dossier, base, sortie):
    mandats = cr_listes.groupes(base)
    noms = noms_deputes(base)
    n, sans_date = 0, []
    with open(sortie, "w", encoding="utf-8") as out:
        for s, f in fichiers(dossier):
            jour, pars = seance(f)
            if jour is None:
                sans_date.append(s["url"])
                continue
            leg = s["legislature"]
            uid = f"CRI{leg}-{s['session']}-{s['numero']}"
            for p in pars:
                t = p["texte"]
                if not cr_listes.FILTRE.search(t):
                    continue
                qualite, acteur = p["qualite"], f"PA{p['fiche']}" if p["fiche"] else ""
                if not acteur and p["president"]:
                    acteur = noms.get(nom_cle(p["president"]), "")
                if membre_gouvernement(qualite):
                    categorie, groupe = "Gouvernement", None
                else:
                    groupe = cr_listes.groupe_a(mandats, acteur, jour)
                    categorie = "député" if groupe else "autre orateur"
                for a, occ in sorted(occurrences(t).items()):
                    b = occ["fin"]
                    debut = max(0, a - CONTEXTE)
                    out.write(json.dumps({
                        "id": f"{uid}-{p['num']}-{a}", "legislature": leg, "jour": jour, "seance": uid,
                        "url": f"{s['url']}#{p['ancre']}" if p["ancre"] else s["url"],
                        "listes": occ["listes"], "expressions": occ["expressions"],
                        "expression_par_liste": {k: e for k, (_, e) in occ["par_liste"].items()}, "forme": t[a:b],
                        "orateur": p["gras"], "qualite": qualite, "categorie": categorie, "groupe": groupe,
                        "acteur": acteur if categorie == "député" else "", "interruption": False,
                        "extrait": t[debut : b + CONTEXTE], "position": [a - debut, b - debut],
                    }, ensure_ascii=False) + "\n")  # fmt: skip
                    n += 1
    print(f"{n} occurrences écrites dans {sortie}")
    sources(dossier, Path(sortie).parent / "sources-html.json")
    if sans_date:
        print(f"Attention, {len(sans_date)} pages sans date lisible : {sans_date[:3]}")


def sources(dossier, sortie):
    import datetime as dt
    import hashlib

    res = []
    for leg in SESSIONS:
        lues = sorted((s["url"], f) for s, f in fichiers(dossier) if s["legislature"] == leg)
        h = hashlib.md5()
        for url, f in lues:
            h.update(url.encode() + hashlib.md5(f.read_bytes()).digest())
        modif = max(f.stat().st_mtime for _, f in lues)
        res.append({
            "source": "Comptes rendus des débats (pages HTML)", "legislature": int(leg),
            "fichier": f"{len(lues)} pages de séance", "url": f"{SITE}/{leg}/debats/index.asp",
            "last_modified": dt.datetime.fromtimestamp(modif, dt.UTC).isoformat(timespec="seconds"),
            "md5_publie": None, "md5_calcule": h.hexdigest(),
        })  # fmt: skip
    Path(sortie).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


def occurrences(s):
    """Même règle que cr_listes.py : une occurrence par début, la plus longue expression en tête."""
    trouvees = {}
    for liste, expr, rx in cr_listes.MOTIFS:
        for x in rx.finditer(s):
            occ = trouvees.setdefault(
                x.start(), {"fin": x.end(), "listes": [], "expressions": [], "par_liste": {}}
            )
            if x.end() > occ["par_liste"].get(liste, (0, ""))[0]:
                occ["par_liste"][liste] = (x.end(), expr)
            if x.end() > occ["fin"]:
                occ["fin"] = x.end()
                if liste in occ["listes"]:
                    occ["listes"].remove(liste)
                occ["listes"].insert(0, liste)
                occ["expressions"].insert(0, expr)
                continue
            if liste not in occ["listes"]:
                occ["listes"].append(liste)
            if expr not in occ["expressions"]:
                occ["expressions"].append(expr)
    return trouvees


def mots(dossier, sortie):
    par_mois = collections.defaultdict(collections.Counter)
    for s, f in fichiers(dossier):
        jour, pars = seance(f)
        if jour is None:
            continue
        c = par_mois[(s["legislature"], jour[:7])]
        for p in pars:
            c["mots"] += len(MOT.findall(p["texte"]))
            for nom, rx in TEMOINS.items():
                c[nom] += len(rx.findall(p["texte"]))
    res = [{"legislature": leg, "mois": m, **c} for (leg, m), c in sorted(par_mois.items())]
    Path(sortie).write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(res)} mois ; {sum(x['mots'] for x in res):,} mots".replace(",", " "))


if __name__ == "__main__":
    commande, *args = sys.argv[1:] or ["?"]
    if commande == "telecharger" and len(args) == 1:
        telecharger(*args)
    elif commande == "extraire" and len(args) == 3:
        extraire(*args)
    elif commande == "mots" and len(args) == 2:
        mots(*args)
    else:
        sys.exit(__doc__)
