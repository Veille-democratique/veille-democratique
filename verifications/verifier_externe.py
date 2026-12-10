#!/usr/bin/env python3
"""Contrôle interne de véracité : compare les indicateurs publiés à des sources externes indépendantes.

Demande du porteur du 07/11/2026 : outil **interne**, lancé lors des revues de nuit (rien n'est affiché sur le
site). Les sources externes ne sont pas des sources primaires : une concordance renforce la confiance, un
écart est à **expliquer** (définition différente, erreur chez nous ou chez la source), jamais à
corriger d'office.

  python3 verifications/verifier_externe.py [--site https://veille-democratique.fr] [--json]

Sources :
- Wikipédia, « Liste des usages de l'article 49 alinéa 3 … » : engagements et motions provoquées, par
  législature ;
- Assemblée nationale, fiche statistique de session (`static/{lég}/statistiques/fiche22.pdf`, lue avec
  `pdftotext`) : engagements et motions de censure de la législature.
Code de sortie 1 s'il reste un écart non expliqué, 2 si une source n'a pas pu être lue.
"""

import argparse
import email.utils
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

UA = "veille-democratique-verifications/1.0 (+https://veille-democratique.fr)"
LEGISLATURES = {15: "XVe", 16: "XVIe", 17: "XVIIe"}
PAGE_493 = "Liste des usages de l'article 49 alinéa 3 de la Constitution de la Cinquième République française"
# Écarts déjà analysés : (indicateur, législature, source) → explication. Un écart de cette taille exactement
# est « expliqué » ; tout autre écart reste à analyser.
EXPLIQUES = {
    ("motions_493", 15, "wikipedia"): (
        1,
        "29/02/2020 : deux motions déposées (LR et gauche), toutes deux votées le 03/03/2020 "
        "(148 et 91 voix) ; "
        "Wikipédia ne liste que la première.",
    ),
    ("motions_493", 17, "wikipedia"): (
        1,
        "02/12/2024 : deux motions déposées contre le gouvernement Barnier ; celle du RN n'a pas été votée "
        "(la première a été adoptée). Nous comptons les motions déposées, Wikipédia celles mises aux voix.",
    ),
}
DATE = (
    r"\{\{[Dd]ate\|[^}]*\d{4}[^}]*\}\}"
    r"|\b\d{1,2}(?:er)? (?:janv|févr?|fév|mars|avr|mai|juin|juil|août|sept|oct|nov|déc)\w*\.?(?: \d{4})?"
)


MOIS = {
    "janvier": 1,
    "février": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
}


def cellule_de_dates(ligne: str) -> str | None:
    """Contenu d'une cellule qui ne contient QUE des dates (un titre peut contenir {{date|2023}})."""
    if not ligne.startswith("|"):
        return None
    contenu = re.sub(r'^\|\s*(?:align="?\w+"?\s*\|)?', "", ligne).strip()
    # Appels de note (<ref>…</ref>, <ref … />) : pas du contenu de la cellule (ligne du 08/12/2026)
    contenu = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", contenu).strip()
    reste = re.sub(DATE, "", contenu)
    if not contenu or not re.search(DATE, contenu) or re.sub(r"<br\s*/?>|\s|-", "", reste):
        return None
    return contenu


def lire(url: str, entetes: dict | None = None) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        if entetes is not None:
            entetes.update({k.lower(): v for k, v in r.headers.items()})
        return r.read()


def compter_wikipedia(wikitexte: str) -> dict[int, dict[str, int]]:
    """Engagements (lignes du tableau) et motions provoquées (dates de dépôt) par législature."""
    res = {}
    for leg, romain in LEGISLATURES.items():
        m = re.search(rf"\[\[{romain} législature de la Cinquième République française", wikitexte)
        if not m:
            continue
        suite = wikitexte[m.end() :]
        fin = re.search(r"colspan=9 bgcolor", suite)
        section = suite[: fin.start()] if fin else suite
        engagements = motions = 0
        for ligne in section.split("\n|-\n"):
            # Cellules de date : écrites {{date|…}} ou en texte (« 3 fév. 2025 ») selon les contributeurs
            cellules = [c for c in map(cellule_de_dates, ligne.split("\n")) if c]
            if not cellules:
                continue
            engagements += 1
            if len(cellules) > 1:
                motions += len(re.findall(DATE, cellules[1]))
        res[leg] = {"engagements": engagements, "motions_493": motions}
    return res


def compter_fiche_an(texte: str) -> dict[str, int]:
    """Colonne « législature » (cumul) de la fiche statistique de session de l'Assemblée."""
    res = {}
    if m := re.search(r"Motion de censure\s+(\S+)\s+(\d+)", texte):
        res["motions"] = int(m.group(2))
    if m := re.search(r"Gouvernement sur un texte \(art\. 49\s+(\S+)\s+(\S+)", texte):
        res["engagements"] = 0 if m.group(2) == "-" else int(m.group(2))
    if m := re.search(r"Session (\d{4})-(\d{4})", texte):
        res["session"] = f"{m.group(1)}-{m.group(2)}"
        res["arret"] = f"{m.group(2)}-09-30"  # fin de l'année parlementaire, à défaut de date d'arrêt
    return res


def nos_chiffres(site: str, arret: dict[int, str] | None = None) -> dict[int, dict[str, int]]:
    """Nos chiffres par législature ; `arret` : {législature: AAAA-MM-JJ}, pour s'arrêter à la date d'une
    source."""
    res = {}
    for leg in LEGISLATURES:
        fin = (arret or {}).get(leg, "9999")
        eng = [e for e in json.loads(lire(f"{site}/api/engagements?legislature={leg}")) if e["date"] <= fin]
        mot = [m for m in json.loads(lire(f"{site}/api/motions?legislature={leg}")) if m["date_depot"] <= fin]
        res[leg] = {
            "engagements": len(eng),
            "motions_493": sum(1 for m in mot if m["alinea"] == 3),
            "motions": len(mot),
            "motions_votees": sum(1 for m in mot if m["scrutin"]),
        }
    return res


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--site", default="https://veille-democratique.fr")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    nous = nos_chiffres(a.site.rstrip("/"))
    lignes, illisibles = [], []

    def comparer(indicateur, leg, source, notre, leur, detail=""):
        ecart = notre - leur
        statut = "concordant" if ecart == 0 else "écart"
        explication = ""
        if ecart and (connu := EXPLIQUES.get((indicateur, leg, source))) and connu[0] == ecart:
            statut, explication = "écart expliqué", connu[1]
        lignes.append(
            {
                "indicateur": indicateur,
                "legislature": leg,
                "source": source,
                "observatoire": notre,
                "source_valeur": leur,
                "statut": statut,
                "explication": explication,
                "detail": detail,
            }
        )

    try:
        r = json.loads(
            lire(
                "https://fr.wikipedia.org/w/api.php?"
                + urllib.parse.urlencode(
                    {"action": "parse", "page": PAGE_493, "prop": "wikitext|revid", "format": "json"}
                )
            )
        )["parse"]
        wiki = compter_wikipedia(r["wikitext"]["*"])
        for leg, c in wiki.items():
            for k in ("engagements", "motions_493"):
                comparer(k, leg, "wikipedia", nous[leg][k], c[k], f"révision {r['revid']}")
    except Exception as e:  # noqa: BLE001
        illisibles.append(f"Wikipédia : {type(e).__name__} {e}")

    for leg in LEGISLATURES:
        try:
            entetes = {}
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(
                    lire(
                        f"https://www2.assemblee-nationale.fr/static/{leg}/statistiques/fiche22.pdf", entetes
                    )
                )
                f.flush()
                texte = subprocess.run(
                    ["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True, check=True
                ).stdout
            c = compter_fiche_an(texte)
            # Date d'arrêt = date de publication du fichier : la mention « travaux achevés le … » ne concerne
            # que les commissions (fiche de la 17e : « 15 avril », publiée le 1er juillet 2026 ; fiche de la
            # 16e publiée le 25/04/2024, avant les deux motions du 31/05/2024 ; constats du 07/11/2026)
            if lm := entetes.get("last-modified"):
                c["arret"] = min(
                    c.get("arret", "9999"), email.utils.parsedate_to_datetime(lm).date().isoformat()
                )
            # Cumul de la législature à la date de la fiche : nos chiffres arrêtés à la même date
            a_date = nos_chiffres(a.site.rstrip("/"), {leg: c.get("arret", "9999")})[leg]
            detail = f"fiche de la session {c.get('session', '?')}, arrêtée au {c.get('arret', '?')}"
            if "engagements" in c:
                comparer("engagements", leg, "an_fiche", a_date["engagements"], c["engagements"], detail)
            if "motions" in c:  # la fiche compte les motions DÉPOSÉES (vérifié le 07/11/2026 sur la 17e)
                comparer("motions", leg, "an_fiche", a_date["motions"], c["motions"], detail)
        except Exception as e:  # noqa: BLE001
            illisibles.append(f"AN, fiche {leg}e : {type(e).__name__} {e}")

    if a.json:
        print(json.dumps({"comparaisons": lignes, "illisibles": illisibles}, ensure_ascii=False, indent=1))
    else:
        for x in lignes:
            print(
                f"{x['statut']:15} {x['indicateur']:15} {x['legislature']}e  {x['source']:9} "
                f"observatoire {x['observatoire']:>3} / source {x['source_valeur']:>3}  {x['detail']}"
                + (f"\n{'':16}↳ {x['explication']}" if x["explication"] else "")
            )
        for i in illisibles:
            print("ILLISIBLE", i)
    if illisibles:
        return 2
    return 1 if any(x["statut"] == "écart" for x in lignes) else 0


if __name__ == "__main__":
    sys.exit(main())
