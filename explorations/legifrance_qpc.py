"""Exploration jalon 2 (C3b) : loi d'origine des dispositions censurées en QPC qui ne citent qu'un article de code.

Usage : python3 -I explorations/legifrance_qpc.py data/raw/constit/merged [--max-decisions N] [--hors-ligne] [--temoins]

Règles d'usage de l'API : `docs/sources/legifrance_api.md` (à relire avant toute modification).
- une requête à la fois, au moins 1,1 s entre deux requêtes, 500 requêtes au plus par exécution ;
- chaque réponse est gardée dans `data/raw/legifrance/` et n'est jamais redemandée ;
- 429 ou erreur serveur : un seul nouvel essai après 60 s, puis arrêt ;
- jeton OAuth réutilisé ; identifiants lus dans `.env` (PISTE_CLIENT_ID, PISTE_CLIENT_SECRET), jamais affichés.

Méthode (règle du 09/11/2026, `docs/jalon2/jalon2-definitions.md`, C3b) : pour chaque article censuré, version en vigueur
à la date de la décision ; si le dispositif cite les mots censurés, on remonte les versions tant que les mots y
figurent ; le texte retenu est celui qui a créé la plus ancienne version qui les contient. Sans mots cités (article
ou alinéa entier), on retient le texte de la version en vigueur (dernière modification de l'article, limite notée).

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(RACINE, "data/raw/legifrance")
BASE = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app"
JETON = "https://oauth.piste.gouv.fr/api/oauth/token"
INTERVALLE = 1.1
PLAFOND = 500

# Sélection des QPC « code sans rédaction » (même règles que docs/sources/qpc_loi_origine.md, § 2)
DEB = re.compile(r"relatives? à la conformité|portant sur la conformité")
FIN = re.compile(
    r"Au vu des textes|Vu la Constitution|enregistrée? au secrétariat|LE CONSEIL CONSTITUTIONNEL,|"
    r"Le Conseil constitutionnel,? au vu"
)
LOI = re.compile(r"\b(loi|ordonnance|décret)(?: organique)? n° ?(\d{2,4}[-–]\d+)")
SAISI = re.compile(
    r"(?:Conseil constitutionnel est (?:donc )?saisi|question (?:prioritaire de constitutionnalité )?porte (?:donc )?"
    r"sur|doit être considérée comme portant sur)(.{0,500}?rédactions? (?:résultant|issues?) de (?:l'article \S+ de )?"
    r"(?:la )?(?:loi|ordonnance)(?: organique)?( n° ?\d{2,4}[-–]\d+)? du \d{1,2}(?:er)? \w+ \d{4})"
)
# Dispositif
ARTICLE_DISP = re.compile(r"Article (?:\d+|1er)\s*\.?\s*[-–—]")
CONTRAIRE = re.compile(r"contraires? à la Constitution")
MOTS = re.compile(r"«\s*(.+?)\s*»")
NUM = (
    r"(?:[LRDAO]\.? ?\*?)?\d+(?:[-–. ]\d+)*(?: (?:bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies|[A-Z]))*"
)
REF = re.compile(
    rf"articles? ((?:{NUM})(?:(?:, | et | ainsi que ){NUM})*)(?: du (code [^,;.«»]+?|livre des procédures fiscales|même code)"
    rf"(?= est| sont| ainsi| était| étaient| figurant| issu| modifié| tel| en tant qu|,|;|\.|:| dans| à | en | et |$))?"
)


def cle(t):
    t = unicodedata.normalize("NFD", t.replace("’", "'"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)).lower())


VIDES = {"de", "la", "le", "les", "des", "du", "d", "l", "et"}


def cle_code(t):
    """Titre de code comparable malgré les coquilles (« code la santé publique », « action sociales »)."""
    mots = re.findall(
        r"[a-z0-9]+",
        " ".join(cle(m) for m in t.replace("'", " ").replace("’", " ").split()),
    )
    return " ".join(m.rstrip("s") for m in mots if m not in VIDES)


def num_api(n):
    """« L. 134-6 » → « L134-6 », « 253 bis » → « 253 bis »."""
    n = n.replace("–", "-").replace("*", "")
    return re.sub(r"^([LRDAO])\.? ?", r"\1", n.strip())


# ---------------------------------------------------------------- API


class Api:
    def __init__(self, hors_ligne=False):
        self.hors_ligne = hors_ligne
        self.jeton, self.expire, self.dernier = None, 0, 0.0
        self.requetes = collections.Counter()
        os.makedirs(CACHE, exist_ok=True)

    def _identifiants(self):
        env = {}
        with open(os.path.join(RACINE, ".env"), encoding="utf-8") as fh:
            for ligne in fh:
                if "=" in ligne and not ligne.startswith("#"):
                    k, v = ligne.strip().split("=", 1)
                    env[k] = v.strip().strip('"').strip("'")
        return env["PISTE_CLIENT_ID"], env["PISTE_CLIENT_SECRET"]

    def _attendre(self):
        if self.requetes.total() >= PLAFOND:
            raise SystemExit(f"Plafond de {PLAFOND} requêtes atteint : arrêt (relancer, les réponses sont gardées).")
        d = time.monotonic() - self.dernier
        if d < INTERVALLE:
            time.sleep(INTERVALLE - d)
        self.dernier = time.monotonic()

    def _envoyer(self, req, nom):
        for essai in (1, 2):
            self._attendre()
            self.requetes[nom] += 1
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    if essai == 1:
                        print(
                            f"  {nom} : HTTP {e.code}, nouvel essai dans 60 s",
                            file=sys.stderr,
                        )
                        time.sleep(60)
                        continue
                    raise SystemExit(f"{nom} : HTTP {e.code} deux fois : arrêt.") from None
                return e.code, e.read()
        raise AssertionError

    def _token(self):
        if self.jeton and time.time() < self.expire - 60:
            return self.jeton
        cid, secret = self._identifiants()
        corps = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": cid,
                "client_secret": secret,
                "scope": "openid",
            }
        ).encode()
        req = urllib.request.Request(
            JETON,
            data=corps,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        code, brut = self._envoyer(req, "jeton")
        if code != 200:
            raise SystemExit(f"Jeton : HTTP {code} : arrêt.")
        o = json.loads(brut)
        self.jeton, self.expire = (
            o["access_token"],
            time.time() + int(o.get("expires_in", 3600)),
        )
        return self.jeton

    def post(self, chemin, corps):
        """Réponse JSON (code HTTP, objet), prise dans le cache si la même question a déjà été posée."""
        donnees = json.dumps(corps, sort_keys=True, ensure_ascii=False)
        h = hashlib.sha256(f"{chemin} {donnees}".encode()).hexdigest()[:24]
        f = os.path.join(CACHE, f"{h}.json")
        if os.path.exists(f):
            with open(f, encoding="utf-8") as fh:
                o = json.load(fh)
            return o["code"], o["reponse"]
        if self.hors_ligne:
            return None, None
        req = urllib.request.Request(
            BASE + chemin,
            data=donnees.encode(),
            headers={
                "Authorization": f"Bearer {self._token()}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        code, brut = self._envoyer(req, chemin)
        try:
            rep = json.loads(brut)
        except ValueError:
            rep = None
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "adresse": BASE + chemin,
                    "question": corps,
                    "code": code,
                    "date": datetime.now(UTC).isoformat(timespec="seconds"),
                    "empreinte_sha256": hashlib.sha256(brut).hexdigest(),
                    "reponse": rep,
                },
                fh,
                ensure_ascii=False,
            )
        return code, rep


# ---------------------------------------------------------------- décisions


def selection(constit):
    """QPC avec une censure au fond dont la saisine ne cite qu'un article de code, sans rédaction."""
    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["nature"] == "QPC":
            k = d["numero"]
            if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
                vus[k] = d
    res = []
    for _k, d in sorted(vus.items()):
        if not any(m == "fond" for m, *_ in A.censures(d)):
            continue
        t = d["texte"] = d["texte"].replace("&nbsp;", " ")
        m = DEB.search(t)
        if not m:
            continue
        f = FIN.search(t, m.end())
        s = t[m.end() : f.start() if f else m.end() + 1500]
        if LOI.search(s) or SAISI.search(t):
            continue
        d["saisine"] = s
        res.append(d)
    return res


def cibles(d):
    """(code, numéro d'article, mots censurés ou []) pour chaque article déclaré contraire dans le dispositif."""
    t = d["texte"]
    m = A.DISPOSITIF.search(t)
    disp = t[m.end() :] if m else ""
    disp = re.split(r"Délibéré par le Conseil|La présente décision sera publiée", disp)[0]
    code_saisine = re.search(
        r"du (code [^,;.]+?)(?= relatifs?| aux droits| en tant qu|[,;.]|$)",
        d["saisine"],
    )
    dernier_code = code_saisine.group(1) if code_saisine else None
    res = []
    morceaux = ARTICLE_DISP.split(disp)
    for p in morceaux:
        if not CONTRAIRE.search(p) or re.search(r"\bnon contraire|ne sont pas contraires|n'est pas contraire", p):
            continue
        # ne pas lire la partie déclarée conforme ni les mots qui servent seulement de repère
        p = re.split(r"\bconformes? à la Constitution|Le surplus|Sous (?:la|les) réserves?", p)[0]
        p = re.sub(r"(?:après|avant) les mots :? ?«[^»]*»", "", p)
        mots = [x for x in MOTS.findall(p) if len(x) >= 3]
        refs = list(REF.finditer(p))
        for r in refs:
            code = r.group(2)
            if code and code != "même code":
                dernier_code = code
            code = dernier_code if (not code or code == "même code") else code
            for n in re.split(r", | et | ainsi que ", r.group(1)):
                res.append((code, num_api(n), mots))
    # un même article cité deux fois : fusionner les mots
    fusion = collections.OrderedDict()
    for code, n, mots in res:
        fusion.setdefault((code, n), []).extend(mots)
    return [(c, n, m) for (c, n), m in fusion.items()]


# ---------------------------------------------------------------- historique d'un article


def codes(api):
    """Titre normalisé → identifiant LEGITEXT, pour tous les codes (en vigueur et abrogés)."""
    res, page = {}, 1
    while True:
        code, rep = api.post(
            "/list/code",
            {
                "pageSize": 100,
                "pageNumber": page,
                "states": ["VIGUEUR", "ABROGE", "VIGUEUR_DIFF"],
            },
        )
        if code != 200 or not rep:
            break
        for r in rep.get("results", []):
            res.setdefault(cle_code(r["titre"]), (r["id"], r.get("etat"), r["titre"]))
        if page * 100 >= rep.get("totalResultNumber", 0) or not rep.get("results"):
            break
        page += 1
    return res


def trouver_code(table, code):
    """LEGITEXT du code : titre identique, sinon le seul titre qui commence ainsi (en vigueur de préférence ;
    le dispositif coupe parfois le titre : « code de l'action sociale », « code rural »)."""
    k = cle_code(code or "")
    if not k:
        return None
    if k in table:
        return table[k]
    debut = [(t, v) for t, v in table.items() if t.startswith(k + " ") and not t.endswith(" ancien")]
    vigueur = [v for t, v in debut if v[1] == "VIGUEUR"]
    choix = vigueur if len(vigueur) == 1 else ([v for _, v in debut] if len(debut) == 1 else [])
    return choix[0] if choix else None


def ms(x):
    return datetime.fromtimestamp(x / 1000, UTC).date().isoformat()


def present(mots, texte):
    tt = cle(texte)
    return all(cle(m) in tt for m in mots)


CREATRICES = {"MODIFICATION", "MODIFIE", "CREATION", "CREE", "CODIFICATION", "DEPLACE"}


def textes_source(art):
    """Textes qui ont produit cette version. L'API donne le lien tantôt côté « source » (MODIFICATION, CREATION),
    tantôt côté « cible » (MODIFIE, CREE). Les liens d'une version sont propres à cette version."""
    debut = ms(art["dateDebut"])
    liens = [
        li
        for li in art.get("lienModifications") or []
        if li.get("linkType") in CREATRICES and li.get("natureText") != "DECISION"
    ]

    # la date d'effet du lien est souvent l'entrée en vigueur du texte, antérieure au début de la version quand
    # celui-ci a différé l'application (« (V) ») : on garde tous les liens de la version, la date exacte d'abord,
    # puis la plus récente, les dates inconnues en dernier
    def rang(li):
        d = li.get("dateDebutCible") or "2999-01-01"
        return (d != debut, d == "2999-01-01" or d > debut, "".join(chr(255 - ord(c)) for c in d))

    retenus = sorted(liens, key=rang)
    return [
        {
            "titre": re.sub(r"\s+", " ", li.get("textTitle") or ""),
            "nature": li.get("natureText"),
            "lien": li.get("linkType"),
            "date": li.get("dateSignaTexte"),
        }
        for li in retenus
    ]


def classer_textes(textes):
    """Catégorie (loi, ordonnance, autre, inconnue) et texte retenu."""
    lois = [t for t in textes if t["nature"] in ("LOI", "LOI_ORGANIQUE") and t["lien"] != "CODIFICATION"]
    ordos = [t for t in textes if "rdonnance" in t["titre"] or t["nature"] == "ORDONNANCE"]
    if lois:
        return "loi", lois[0]["titre"], ""
    if ordos:
        ratif = [t["titre"] for t in textes if t["nature"] in ("LOI", "LOI_ORGANIQUE")]
        return "ordonnance", ordos[0]["titre"], "; ".join(ratif)
    # code adopté par une loi de codification (code de procédure pénale, loi n° 57-1426) : la loi a voté la
    # rédaction codifiée
    codif = [t for t in textes if re.match(r"loi\b", t["titre"], re.IGNORECASE)]
    if codif:
        return "loi (codification)", codif[0]["titre"], ""
    if textes:
        return "autre", textes[0]["titre"], ""
    return "inconnue", "", ""


def chercher(api, legitext, num, date_dec):
    """Identifiant de l'article en vigueur à la date de la décision, par la table des matières du code à cette date
    (article abrogé depuis, que /consult/getArticleWithIdAndNum ne trouve pas ; /search répondait 500 le 09/11)."""
    code, rep = api.post(
        "/consult/legi/tableMatieres",
        {"textId": legitext, "date": date_dec, "nature": "CODE"},
    )
    if code != 200 or not rep:
        return None, code
    cible = num.replace(" ", "").lower()
    pile = [rep]
    while pile:
        x = pile.pop()
        if isinstance(x, dict):
            if (x.get("num") or "").replace(" ", "").lower() == cible and str(x.get("id", "")).startswith("LEGIARTI"):
                return x["id"], code
            pile.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            pile.extend(x)
    return None, code


MOIS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
SAISINE = re.compile(r"saisi (?:par [^,(]{0,40} )?(?:le )?(\d{1,2})(?:er)? (\w+) (\d{4})", re.IGNORECASE)


def date_saisine(d):
    """Date à laquelle le Conseil d'État ou la Cour de cassation a saisi le Conseil (AAAA-MM-JJ), ou None."""
    m = SAISINE.search(d["texte"])
    if not m or m.group(2).lower() not in MOIS:
        return None
    return f"{m.group(3)}-{MOIS.index(m.group(2).lower()) + 1:02d}-{int(m.group(1)):02d}"


def remonter(api, legitext, num, mots, date_dec, date_ref=None):
    """Résultat du rattachement d'un article (dict). La version examinée est celle en vigueur à `date_ref` (date de
    saisine du Conseil, règle du porteur du 09/11/2026), à défaut à la date de la décision."""
    date_ref = date_ref or date_dec
    r = {
        "etape": "",
        "versions": 0,
        "version_retenue": "",
        "methode": "mots remontés" if mots else "version en vigueur",
    }
    code, rep = api.post("/consult/getArticleWithIdAndNum", {"id": legitext, "num": num})
    if code is None:
        return {**r, "etape": "hors ligne"}
    art = (rep or {}).get("article") if code == 200 else None
    if not art:
        ident, code = chercher(api, legitext, num, date_dec)
        if ident:
            code, rep = api.post("/consult/getArticle", {"id": ident})
            art = (rep or {}).get("article") if code == 200 else None
            r["methode"] += ", par la table des matières"
    if not art:
        return {**r, "etape": f"article non trouvé (HTTP {code})"}
    versions = sorted(art.get("articleVersions") or [], key=lambda v: v["dateDebut"])
    r["versions"] = len(versions)
    avant = [v for v in versions if ms(v["dateDebut"]) <= date_ref]
    if not avant:
        return {**r, "etape": "aucune version avant la décision"}
    i = len(avant) - 1
    retenue = None
    while i >= 0:
        code, v = api.post("/consult/getArticle", {"id": avant[i]["id"]})
        if code is None:
            return {**r, "etape": "hors ligne"}
        v = (v or {}).get("article") if code == 200 else None
        if not v:
            return {**r, "etape": f"version illisible (HTTP {code})"}
        if not mots:
            retenue = v
            break
        if retenue is None:
            # mots cités dans le dispositif qui figurent bien dans cet article (le dispositif peut citer des mots
            # d'autres articles ou des repères)
            mots = [m for m in mots if present([m], v.get("texte") or "")]
            if not mots:
                break
        if present(mots, v.get("texte") or ""):
            retenue = v
            i -= 1
            continue
        break
    if retenue is None:
        return {**r, "etape": "mots censurés absents de la version en vigueur"}
    textes = textes_source(retenue)
    cat, texte, ratif = classer_textes(textes)
    return {
        **r,
        "etape": "résolu" if cat in ("loi", "loi (codification)", "ordonnance") else "non résolu",
        "version_retenue": f"{retenue['id']} ({ms(retenue['dateDebut'])})",
        "premiere_version": i < 0,
        "categorie": cat,
        "texte": texte,
        "ratification": ratif,
        "tous_textes": " | ".join(f"{t['lien']} {t['titre']}" for t in textes),
    }


# ---------------------------------------------------------------- programme


def main(constit, max_dec=None, hors_ligne=False):
    api = Api(hors_ligne)
    decs = selection(constit)
    print(f"Décisions « code sans rédaction » : {len(decs)}")
    table = codes(api)
    lignes, stats = [], collections.Counter()
    for d in decs[:max_dec]:
        cs = cibles(d)
        if not cs:
            stats["dispositif non lu"] += 1
            lignes.append(
                {
                    "decision": d["numero"],
                    "date": d["date"],
                    "etape": "dispositif non lu",
                }
            )
            continue
        if all(c is None for c, _, _ in cs):
            stats["article de loi, pas de code"] += 1
            lignes.append(
                {
                    "decision": d["numero"],
                    "date": d["date"],
                    "etape": "article de loi, pas de code",
                }
            )
            continue
        for code, num, mots in cs:
            ligne = {
                "decision": d["numero"],
                "date": d["date"],
                "code": code,
                "article": num,
                "mots": " / ".join(mots),
            }
            trouve = trouver_code(table, code)
            if not trouve:
                ligne["etape"] = "code non trouvé"
            else:
                ligne.update(remonter(api, trouve[0], num, mots, d["date"], date_saisine(d)))
            stats[ligne["etape"]] += 1
            if ligne.get("categorie"):
                stats[f"  {ligne['categorie']}"] += 1
            lignes.append(ligne)
            print(f"  {d['numero']:12} {num:14} {ligne['etape']:30} {ligne.get('texte', '')[:70]}")
    sortie = os.path.join(CACHE, "resultats.csv")
    champs = [
        "decision",
        "date",
        "code",
        "article",
        "mots",
        "methode",
        "etape",
        "versions",
        "version_retenue",
    ]
    champs += ["premiere_version", "categorie", "texte", "ratification", "tous_textes"]
    with open(sortie, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, champs, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    print("\nRésultats par article :")
    for k, v in sorted(stats.items()):
        print(f"  {k:50} {v}")
    print(f"\nRequêtes envoyées cette exécution : {api.requetes.total()} {dict(api.requetes)}")
    print(f"Détail : {os.path.relpath(sortie, RACINE)}")


SELON_SAISINE = "--decision" not in sys.argv  # --decision : ancienne règle (version au jour de la décision)
RED = re.compile(r"rédactions? (?:résultant|issues?)|dans (?:sa|leur) version")


def temoins(constit):
    """QPC témoins (mesure du 09/11/2026) : la saisine cite elle-même la loi (« dans sa rédaction résultant de la
    loi n° … ») ; on garde les numéros de loi cités."""
    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["nature"] == "QPC":
            k = d["numero"]
            if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
                vus[k] = d
    res = []
    for _k, d in sorted(vus.items()):
        if not any(m == "fond" for m, *_ in A.censures(d)):
            continue
        t = d["texte"] = d["texte"].replace("&nbsp;", " ")
        m = DEB.search(t)
        if not m:
            continue
        f = FIN.search(t, m.end())
        s = t[m.end() : f.start() if f else m.end() + 1500]
        lois = [n.replace("–", "-") for nature, n in LOI.findall(s) if nature == "loi"]
        if RED.search(s) and lois:
            d["saisine"], d["lois_citees"] = s, set(lois)
            res.append(d)
    return res


def mesurer(constit, hors_ligne=False):
    """Précision de la chaîne dispositif → article → version en vigueur → texte créateur, sur les témoins."""
    api = Api(hors_ligne)
    decs = temoins(constit)
    print(f"QPC témoins (loi citée par la décision) : {len(decs)}")
    table = codes(api)
    lignes, par_dec = [], {}
    for d in decs:
        verdicts = []
        for code, num, _mots in cibles(d):
            ligne = {"decision": d["numero"], "date": d["date"], "code": code, "article": num}
            ligne["lois_citees"] = " ".join(sorted(d["lois_citees"]))
            trouve = trouver_code(table, code) if code else None
            if not trouve:
                ligne["etape"] = "code non trouvé" if code else "pas un article de code"
            else:
                ligne.update(remonter(api, trouve[0], num, [], d["date"], date_saisine(d) if SELON_SAISINE else None))
            if ligne.get("etape") == "résolu":
                nums = set(re.findall(r"(\d{2,4}-\d+)", ligne.get("tous_textes", "")))
                ligne["verdict"] = "concorde" if nums & d["lois_citees"] else "diffère"
            else:
                ligne["verdict"] = "non résolu"
            verdicts.append(ligne["verdict"])
            lignes.append(ligne)
        # une décision concorde si un de ses articles résolus renvoie à une loi citée
        if "concorde" in verdicts:
            par_dec[d["numero"]] = "concorde"
        elif "diffère" in verdicts:
            par_dec[d["numero"]] = "diffère"
        else:
            par_dec[d["numero"]] = "non résolu" if verdicts else "dispositif non lu"
    sortie = os.path.join(CACHE, "temoins.csv")
    champs = ["decision", "date", "code", "article", "lois_citees", "etape", "verdict", "versions"]
    champs += ["version_retenue", "categorie", "texte", "tous_textes"]
    with open(sortie, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, champs, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)
    print("Par décision :", dict(collections.Counter(par_dec.values())))
    print("Par article :", dict(collections.Counter(x["verdict"] for x in lignes)))
    print(f"Requêtes envoyées cette exécution : {api.requetes.total()} {dict(api.requetes)}")
    print(f"Détail : {os.path.relpath(sortie, RACINE)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    mx = int(a[a.index("--max-decisions") + 1]) if "--max-decisions" in a else None
    if "--temoins" in a:
        mesurer(a[0], "--hors-ligne" in a)
    else:
        main(a[0], mx, "--hors-ligne" in a)
