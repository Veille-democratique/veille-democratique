"""Jalon 3 : première exploration des indicateurs I1, I3 et I4 sur le corpus classé (jalon3-definitions.md, § 4).

Usage :
  python3 -I explorations/cr_indicateurs.py mots <dossier data/raw/an> <mots.json>
      mots prononcés par mois (tous orateurs, interruptions comprises, didascalies comprises), et les trois
      mots témoins (« amendement », « commission », « article ») ;
  python3 -I explorations/cr_indicateurs.py calculer <occurrences.jsonl> <classement.jsonl> <mots.json> \
      <rapport.md> <series.csv> [<corrections.csv>]
      I1 (premiers emplois), I3 (comptes et taux pour un million de mots), I4 (nombre de groupes) et I6 (part
      de chaque terme dans sa famille) par législature et par année, et les séries mensuelles en CSV.
      <corrections.csv> (docs/jalon3/corrections-relecture.csv) : classes corrigées par la relecture de l'agent.

Épreuve de robustesse (§ 7 bis, décisions du porteur du 19/11) : I8 b écartée du jalon 3 ; I1 seulement pour les
dates postérieures au début du corpus (avant le 01/01/2018 : « dès le début du corpus »), chaque date relue ; I7 en
comptes par législature, sans série ni I4 ; I6 par année, parts affichées si la famille compte au moins 50
emplois dans l'année, termes de moins de 20 emplois en nombres seulement.

Règle commune (§ 4) : seuls les emplois comptent ; les mises à distance sont données à côté, jamais
additionnées ; le hors sujet et l'indécis sont écartés. Un classement des consignes v1 à v4 est lu avec la
correspondance des classes (premier degré → emploi, dénonciation ou citation → mise à distance, nom propre et
autre sens → hors sujet ; décision du 18/11). Les groupes ne sont pas nommés (M16) ; les non-inscrits et le Gouvernement à part.
"""

import collections
import csv
import glob
import json
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://schemas.assemblee-nationale.fr/referentiel}"
MOT = re.compile(r"\w+")
TEMOINS = {
    "amendement": re.compile(r"\bamendements?\b", re.IGNORECASE),
    "commission": re.compile(r"\bcommissions?\b", re.IGNORECASE),
    "article": re.compile(r"\barticles?\b", re.IGNORECASE),
}
LEGISLATURES = ("15", "16", "17")
ECARTEES = ("I8b régimes autoritaires",)  # § 5.2, décision du porteur du 19/11
DEBUT_I1 = (
    "2018-01-01"  # avant : début du corpus, une « première » n'aurait pas de sens
)
SEUIL_I6_FAMILLE = 50  # emplois de la famille dans l'année
SEUIL_I6_TERME = 20  # emplois du terme sur toute la période
ANCIENNES_CLASSES = {
    "premier_degre": "emploi",
    "denonciation_ou_citation": "mise_a_distance",
    "nom_propre": "hors_sujet",
    "autre_sens_ou_ambigu": "hors_sujet",
}
# Mêmes bornes que cr_listes.py (copie : les scripts sont lancés avec -I, sans import du dossier) ; la séance
# du 01/02/2021 recopiée dans l'archive cr16 est écartée (revue n° 16).
BORNES = {
    "15": ("2017-06-21", "2022-06-21"),
    "16": ("2022-06-22", "2024-06-09"),
    "17": ("2024-07-18", "9999-12-31"),
}


def texte(p):
    t = p.find(NS + "texte")
    return " ".join("".join(t.itertext()).split()) if t is not None else ""


def mots(base, sortie):
    par_mois = collections.defaultdict(
        collections.Counter
    )  # "AAAA-MM" -> {mots, témoins, législature}
    for leg in LEGISLATURES:
        for f in sorted(glob.glob(f"{base}/cr{leg}/x/xml/compteRendu/*.xml")):
            r = ET.parse(f).getroot()
            d = r.find(NS + "metadonnees").findtext(NS + "dateSeance")
            mois = f"{d[:4]}-{d[4:6]}"
            if not BORNES[leg][0] <= f"{mois}-{d[6:8]}" <= BORNES[leg][1]:
                print(f"séance écartée, hors de la {leg}e législature : {f}")
                continue
            c = par_mois[(leg, mois)]
            for p in r.iter(NS + "paragraphe"):
                s = texte(p)
                c["mots"] += len(MOT.findall(s))
                for nom, rx in TEMOINS.items():
                    c[nom] += len(rx.findall(s))
    res = [
        {"legislature": leg, "mois": mois, **c}
        for (leg, mois), c in sorted(par_mois.items())
    ]
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=0)
    total = sum(x["mots"] for x in res)
    print(f"{len(res)} mois (législature, mois) ; {total:,} mots".replace(",", " "))


def par_million(n, m):
    return n / m * 1e6 if m else 0.0


def nombre(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def calculer(entree, classement, fichier_mots, rapport, series, corrections=None):
    occ = {}
    with open(entree, encoding="utf-8") as f:
        for x in f:
            o = json.loads(x)
            occ[o["id"]] = o
    with open(classement, encoding="utf-8") as f:
        classe = {
            c["id"]: ANCIENNES_CLASSES.get(c["classe"], c["classe"])
            for c in map(json.loads, f)
        }
    if corrections:
        with open(corrections, encoding="utf-8") as f:
            for c in csv.DictReader(f):
                classe[c["id"]] = c["classe"]
    with open(fichier_mots, encoding="utf-8") as f:
        volumes = json.load(f)
    mots_leg = collections.Counter()
    mots_an = collections.Counter()
    mots_mois = {}
    temoins_leg = collections.defaultdict(collections.Counter)
    for v in volumes:
        mots_leg[v["legislature"]] += v["mots"]
        mots_an[v["mois"][:4]] += v["mots"]
        mots_mois[(v["legislature"], v["mois"])] = v["mots"]
        for t in TEMOINS:
            temoins_leg[v["legislature"]][t] += v[t]

    # Une occurrence compte dans chacune de ses listes (« khmers verts »), une seule fois par liste, sous
    # l'expression de cette liste (« dictature des juges » : I7 ; « dictature » : I8 b).
    lignes = []  # (liste, expression, occurrence, classe)
    for i, o in occ.items():
        par_liste = o.get("expression_par_liste", {})
        for liste in dict.fromkeys(o["listes"]):
            if liste in ECARTEES:
                continue
            lignes.append(
                (liste, par_liste.get(liste, o["expressions"][0]), o, classe[i])
            )

    # I4 (§ 4) : par mois, nombre de groupes (non-inscrits exclus) dont un député a employé l'expression (ou une
    # expression de la liste) en emploi. Par mois, un groupe renommé ne compte qu'une fois ou presque ;
    # un compte sur toute une législature compterait chaque sigle (MODEM et DEM, LAREM et RE…).
    groupes_mois = collections.defaultdict(
        set
    )  # (liste, expression ou "", législature, mois) -> sigles
    for liste, e, o, c in lignes:
        if c == "emploi" and o["categorie"] == "député" and o["groupe"] != "NI":
            for cle_e in ("", e):
                groupes_mois[(liste, cle_e, o["legislature"], o["jour"][:7])].add(
                    o["groupe"]
                )
    mois_leg = collections.defaultdict(list)
    for leg, mois in sorted(mots_mois):
        mois_leg[leg].append(mois)

    def i4_resume(liste, leg):
        """Médiane et maximum d'I4 sur tous les mois de séance de la législature."""
        n = sorted(len(groupes_mois[(liste, "", leg, m)]) for m in mois_leg[leg])
        return (n[len(n) // 2], n[-1]) if n else (0, 0)

    listes = sorted({x[0] for x in lignes})

    out = ["# Jalon 3 : exploration des indicateurs I1, I3 et I4\n"]
    out.append(
        "*Exploration, non publiée. Classement automatisé (Claude Haiku 5.5, effort « medium » ; consignes v7 depuis "
        "le 19/11, classes v1 à v4 lues comme v5) : interprétation, avec un accord de 92 à 97 % sur les occurrences "
        "de référence, et d'environ 90 % sur la frontière emploi / hors sujet de la sous-liste I8 b, la plus fragile. "
        "Seuls les emplois (E) comptent ; les mises à distance (M) sont données à côté, jamais additionnées.*\n"
    )

    # Volume de parole et témoins.
    out.append("## Volume de parole et mots témoins\n")
    out.append(
        "| Législature | Mots prononcés | amendement (/ M mots) | commission | article |"
    )
    out.append("|---|---:|---:|---:|---:|")
    for leg in LEGISLATURES:
        m = mots_leg[leg]
        t = temoins_leg[leg]
        out.append(
            f"| {leg}e | {nombre(m, 0)} | {nombre(par_million(t['amendement'], m), 0)} | "
            f"{nombre(par_million(t['commission'], m), 0)} | {nombre(par_million(t['article'], m), 0)} |"
        )
    out.append("")

    # I3 et I4 par liste et par législature.
    out.append("## I3 et I4 par liste et par législature\n")
    out.append(
        "E et M : nombre d'emplois et de mises à distance ; E / M mots : emplois pour un million de mots ; I4 : "
        "nombre de groupes (non-inscrits exclus) dont au moins un député a employé une expression de la liste "
        "dans le mois, résumé par sa médiane et son maximum sur les mois de séance de la législature ; "
        "Gouv. et NI : au moins un emploi dans la législature (oui ou non).\n"
    )
    out.append(
        "| Liste | Lég. | E | M | E / M mots | I4 médian | I4 max | Gouv. | NI |"
    )
    out.append("|---|---|---:|---:|---:|---:|---:|---|---|")
    for liste in listes:
        for leg in LEGISLATURES:
            sel = [x for x in lignes if x[0] == liste and x[2]["legislature"] == leg]
            p = [x for x in sel if x[3] == "emploi"]
            d = sum(x[3] == "mise_a_distance" for x in sel)
            # I7 : effectifs trop faibles pour I4 (§ 7 bis) ; comptes seulement.
            med, maxi = ("—", "—") if liste.startswith("I7") else i4_resume(liste, leg)
            gouv = any(x[2]["categorie"] == "Gouvernement" for x in p)
            ni = any(x[2]["groupe"] == "NI" for x in p)
            out.append(
                f"| {liste} | {leg}e | {len(p)} | {d} | {nombre(par_million(len(p), mots_leg[leg]))} | "
                f"{med} | {maxi} | {'oui' if gouv else 'non'} | {'oui' if ni else 'non'} |"
            )
    out.append("")

    # I3 par année (P pour un million de mots).
    annees = sorted(mots_an)
    out.append("## I3 par année : emplois pour un million de mots\n")
    out.append("| Liste | " + " | ".join(annees) + " |")
    out.append("|---|" + "---:|" * len(annees))
    for liste in listes:
        c = collections.Counter(
            x[2]["jour"][:4] for x in lignes if x[0] == liste and x[3] == "emploi"
        )
        out.append(
            f"| {liste} | "
            + " | ".join(nombre(par_million(c[a], mots_an[a])) for a in annees)
            + " |"
        )
    out.append("")
    out.append(
        "*2017 et 2026 sont des années incomplètes (début de la 15e législature, données arrêtées à la "
        "collecte) : le taux reste comparable, le compte non.*\n"
    )

    # I1 par expression.
    out.append("## I1 : premiers emplois (depuis juin 2017)\n")
    out.append(
        "Le corpus commence avec la 15e législature : une « première occurrence » est la première du corpus, "
        "pas la première de l'histoire de l'Assemblée. Avant le 01/01/2018, la date n'est pas donnée (« dès le "
        "début du corpus »). Chaque date donnée a été relue par l'agent (corrections : corrections-relecture.csv).\n"
    )
    out.append(
        "| Liste | Expression | E | M | Premier emploi | Premier emploi par le Gouvernement |"
    )
    out.append("|---|---|---:|---:|---|---|")
    for liste in listes:
        exprs = sorted({x[1] for x in lignes if x[0] == liste})
        for e in exprs:
            sel = sorted(
                (x for x in lignes if x[0] == liste and x[1] == e),
                key=lambda x: (x[2]["jour"], x[2]["id"]),
            )
            p = [x for x in sel if x[3] == "emploi"]
            d = sum(x[3] == "mise_a_distance" for x in sel)
            prem = p[0][2] if p else None
            gv = next((x[2] for x in p if x[2]["categorie"] == "Gouvernement"), None)

            def date(o):
                if not o:
                    return "—"
                if o["jour"] < DEBUT_I1:
                    return "dès le début du corpus"
                return f"{o['jour'][8:]}/{o['jour'][5:7]}/{o['jour'][:4]}"

            prem_txt = f"{date(prem)} ({prem['categorie']})" if prem else "—"
            out.append(f"| {liste} | {e} | {len(p)} | {d} | {prem_txt} | {date(gv)} |")
    out.append("")

    # I6 par année : part de chaque terme dans sa famille (§ 7 bis).
    out.append("## I6 : part de chaque terme dans sa famille, par année\n")
    out.append(
        f"Parts des emplois, affichées si la famille compte au moins {SEUIL_I6_FAMILLE} emplois dans l'année "
        f"(sinon, nombre d'emplois entre parenthèses) ; termes de moins de {SEUIL_I6_TERME} emplois sur la période : "
        "nombres seulement.\n"
    )
    for liste in (x for x in listes if x.startswith("famille")):
        emp = [x for x in lignes if x[0] == liste and x[3] == "emploi"]
        tot_terme = collections.Counter(x[1] for x in emp)
        par_an = collections.Counter((x[2]["jour"][:4], x[1]) for x in emp)
        tot_an = collections.Counter(x[2]["jour"][:4] for x in emp)
        out.append(f"### {liste}\n")
        out.append("| Terme | " + " | ".join(annees) + " | Total |")
        out.append("|---|" + "---:|" * (len(annees) + 1))
        for e in sorted(tot_terme, key=lambda t: -tot_terme[t]):
            cases = []
            for a in annees:
                n = par_an[(a, e)]
                if tot_terme[e] < SEUIL_I6_TERME or tot_an[a] < SEUIL_I6_FAMILLE:
                    cases.append(f"({n})")
                else:
                    cases.append(f"{nombre(n / tot_an[a] * 100, 0)} %")
            out.append(f"| {e} | " + " | ".join(cases) + f" | {tot_terme[e]} |")
        out.append(
            "| *Famille* | "
            + " | ".join(str(tot_an[a]) for a in annees)
            + f" | {len(emp)} |"
        )
        out.append("")

    with open(rapport, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # Séries mensuelles (par liste et par expression).
    cle = collections.Counter()
    for liste, e, o, c in lignes:
        if c in ("emploi", "mise_a_distance"):
            m = (o["legislature"], o["jour"][:7])
            cle[(liste, "", m, c)] += 1
            cle[(liste, e, m, c)] += 1
    with open(series, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["liste", "expression", "legislature", "mois", "mots", "emploi", "mise_a_distance",
             "emploi_par_million", "groupes_i4"]
        )  # fmt: skip
        for liste in listes:
            exprs = [""] + sorted({x[1] for x in lignes if x[0] == liste})
            for e in exprs:
                for (leg, mois), m in sorted(mots_mois.items()):
                    p = cle[(liste, e, (leg, mois), "emploi")]
                    d = cle[(liste, e, (leg, mois), "mise_a_distance")]
                    w.writerow(
                        [
                            liste,
                            e,
                            leg,
                            mois,
                            m,
                            p,
                            d,
                            f"{par_million(p, m):.2f}",
                            len(groupes_mois[(liste, e, leg, mois)]),
                        ]
                    )
    print(f"Rapport : {rapport} ; séries : {series}")


if __name__ == "__main__":
    {"mots": mots, "calculer": calculer}[sys.argv[1]](*sys.argv[2:])
