# ruff: noqa: E501  (commentaires repris tels quels de l'exploration, pour la comparaison ligne à ligne)
"""Historique des versions d'un article de code (API Légifrance) : texte qui a donné la rédaction censurée.

Reprise sans changement de `explorations/legifrance_qpc.py` (fonctions `codes`, `trouver_code`, `chercher`,
`remonter`, `textes_source`, `classer_textes`) ; mesures et limites : `docs/sources/qpc_loi_origine.md`, § 4 à 6.

Règle (décision du porteur du 09/11/2026) : version de l'article en vigueur à la date de saisine du Conseil ;
si le dispositif cite les mots censurés, on remonte les versions tant que les mots y figurent ; le texte retenu
est celui qui a créé la plus ancienne version qui les contient. Rattachement « probable » (environ 72 % de
justesse sur les témoins, 80 % pour la remontée des mots).

Les mêmes fonctions servent à la collecte (API en ligne : les réponses sont gardées) et à la transformation
(API hors ligne : seules les réponses gardées sont lues).
"""

import re
import unicodedata
from datetime import UTC, datetime

REGLES_VERSION = "legifrance-2026-11-09"


def cle(t: str) -> str:
    t = unicodedata.normalize("NFD", t.replace("’", "'"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)).lower())


VIDES = {"de", "la", "le", "les", "des", "du", "d", "l", "et"}


def cle_code(t: str) -> str:
    """Titre de code comparable malgré les coquilles (« code la santé publique », « action sociales »)."""
    mots = re.findall(r"[a-z0-9]+", " ".join(cle(m) for m in t.replace("'", " ").replace("’", " ").split()))
    return " ".join(m.rstrip("s") for m in mots if m not in VIDES)


def codes(api) -> dict:
    """Titre normalisé → (LEGITEXT, état, titre), pour tous les codes (en vigueur et abrogés)."""
    res, page = {}, 1
    while True:
        code, rep = api.post(
            "/list/code",
            {"pageSize": 100, "pageNumber": page, "states": ["VIGUEUR", "ABROGE", "VIGUEUR_DIFF"]},
        )
        if code != 200 or not rep:
            break
        for r in rep.get("results", []):
            res.setdefault(cle_code(r["titre"]), (r["id"], r.get("etat"), r["titre"]))
        if page * 100 >= rep.get("totalResultNumber", 0) or not rep.get("results"):
            break
        page += 1
    return res


def trouver_code(table: dict, code: str | None):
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


def ms(x) -> str:
    return datetime.fromtimestamp(x / 1000, UTC).date().isoformat()


def present(mots: list[str], texte: str) -> bool:
    tt = cle(texte)
    return all(cle(m) in tt for m in mots)


CREATRICES = {"MODIFICATION", "MODIFIE", "CREATION", "CREE", "CODIFICATION", "DEPLACE"}


def textes_source(art: dict) -> list[dict]:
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

    return [
        {
            "titre": re.sub(r"\s+", " ", li.get("textTitle") or ""),
            "nature": li.get("natureText"),
            "lien": li.get("linkType"),
            "date": li.get("dateSignaTexte"),
            "cid": li.get("textCid") or "",
        }
        for li in sorted(liens, key=rang)
    ]


def classer_textes(textes: list[dict]) -> tuple[str, str, str]:
    """(catégorie : loi, loi (codification), ordonnance, autre, inconnue ; texte retenu ; lois de ratification)."""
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


def chercher(api, legitext: str, num: str, date_dec: str):
    """Identifiant de l'article en vigueur à la date de la décision, par la table des matières du code à cette
    date (article abrogé depuis, que /consult/getArticleWithIdAndNum ne trouve pas)."""
    code, rep = api.post(
        "/consult/legi/tableMatieres", {"textId": legitext, "date": date_dec, "nature": "CODE"}
    )
    if code != 200 or not rep:
        return None, code
    cible = num.replace(" ", "").lower()
    pile = [rep]
    while pile:
        x = pile.pop()
        if isinstance(x, dict):
            if (x.get("num") or "").replace(" ", "").lower() == cible and str(x.get("id", "")).startswith(
                "LEGIARTI"
            ):
                return x["id"], code
            pile.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            pile.extend(x)
    return None, code


def remonter(
    api, legitext: str, num: str, mots: list[str], date_dec: str, date_ref: str | None = None
) -> dict:
    """Résultat du rattachement d'un article (dict). Version examinée : celle en vigueur à `date_ref` (date de
    saisine du Conseil), à défaut à la date de la décision. `etape` vaut « hors ligne » quand une réponse
    manque (transformation avant la collecte de la question)."""
    date_ref = date_ref or date_dec
    r = {"etape": "", "versions": 0, "methode": "mots remontés" if mots else "version en vigueur"}
    code, rep = api.post("/consult/getArticleWithIdAndNum", {"id": legitext, "num": num})
    if code is None:
        return {**r, "etape": "hors ligne"}
    art = (rep or {}).get("article") if code == 200 else None
    if not art:
        ident, code = chercher(api, legitext, num, date_dec)
        if code is None:
            return {**r, "etape": "hors ligne"}
        if ident:
            code, rep = api.post("/consult/getArticle", {"id": ident})
            if code is None:
                return {**r, "etape": "hors ligne"}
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
        "version_retenue": retenue["id"],
        "date_version": ms(retenue["dateDebut"]),
        "premiere_version": i < 0,
        "categorie": cat,
        "texte": texte,
        "ratification": ratif,
        "textes": textes,
    }


def source_affichee(brut) -> dict | None:
    """Mention de source d'un fait tiré de l'API Légifrance (CGU, art. IX ; `docs/sources/legifrance_api.md`
    § 6) : lien vers l'article sur legifrance.gouv.fr et date de consultation de la réponse gardée."""
    if brut is None:
        return None
    contenu = brut.contenu or {}
    article = (contenu.get("reponse") or {}).get("article") or {}
    ident = article.get("id") or article.get("cid")
    return {
        "url": f"https://www.legifrance.gouv.fr/codes/article_lc/{ident}"
        if ident
        else "https://www.legifrance.gouv.fr/",
        "consulte_le": (contenu.get("date") or "")[:10],
    }
