"""Exploration jalon 2 (C5) : décompte des cavaliers par article de la loi déférée.

Usage : python3 -I explorations/c5_articles.py data/raw/constit/merged [--echantillon]

Pour chaque conclusion de censure classée « cavalier », « cavalier financier » ou « procédure : entonnoir »
(`axe_c_censures.py`), lit le raisonnement entier depuis la conclusion précédente, en tire les articles de la loi
déférée qu'il vise, puis ne garde que ceux que le dispositif déclare contraires à la Constitution.
`--echantillon` affiche en entier le tirage de la graine 2037 parmi les paragraphes jamais lus (hors de ceux listés
dans `docs/sources/c5_paragraphes_lus.csv`). Au 11/11/2026, les 236 paragraphes actuels ont tous été lus : une nouvelle mesure
devra relire des paragraphes déjà lus, et le dire. Le contrôle externe (`TEMOINS`) est lancé à chaque exécution.

Script d'exploration, pas du code de production.
"""

import collections
import csv
import glob
import itertools
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axe_c_censures as A

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = r"\d+(?:er)?(?: (?:bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies)\b)?(?: [A-Z]\b)?"
LISTE = rf"{NUM}(?:(?:, | et | ainsi que | à ){NUM})*"
ARTICLES = re.compile(rf"\barticles? ({LISTE})")
# ce qui suit le numéro et désigne un autre texte que la loi déférée
AUTRE_TEXTE = re.compile(
    r"^\s*(?:,? ?(?:alinéa|premier alinéa)[^,;.]{0,20})?(?:de la Constitution|du code|de l'ordonnance|de la loi organique (?:n°|du)|"
    r"de la loi (?:n°|du)|du projet de loi|de la proposition de loi|du texte|du décret|de la Charte|"
    r"de la Déclaration|du règlement|de l'arrêté|de cette loi organique|du même code|L\.)"
)
# premier passage qui énonce le motif : la désignation des dispositions le précède
MOTIF = re.compile(
    r"lien,? même indirect|pas (?:sa|leur) place dans|ne rel[eè]v(?:e|ent) pas|étrangères? au domaine|"
    r"relation directe avec une disposition|après la première lecture"
)
# fin d'un paragraphe de censure (borne de la lecture en amont)
# (10/11/2026, erreurs de la graine 2034 : 2016-732, 2023-855) « elles lui sont donc contraires », « il lui est donc
# contraire » : la Constitution n'est pas répétée
FIN_CENSURE = re.compile(
    r"(?:procédure contraire|(?:sont|est) donc contraires?|sont contraires|est contraire) à la Constitution|"
    r"\b(?:lui|leur) (?:sont|est) donc contraires?\b"
)
# la censure précédente peut s'étendre « par voie de conséquence » à d'autres articles (2016-732)
SUITE_CENSURE = re.compile(r"^\W*Il en (?:va|est) de même[^.;]*[.;]")
FIN_DISPOSITIF = re.compile(r"Délibéré par le Conseil|La présente décision sera publiée|Jugé par le Conseil")


def numeros(liste):
    """« 3, 5 à 7 et 12 bis » → ['3', '5', '6', '7', '12 bis']."""
    res = []
    for x in re.split(r", | et | ainsi que ", liste):
        if " à " in x:
            a, b = x.split(" à ", 1)
            if a.isdigit() and b.isdigit() and int(a) < int(b) <= int(a) + 60:
                res += [str(i) for i in range(int(a), int(b) + 1)]
                continue
            res += [a, b]
        else:
            res.append(x)
    return [re.sub(r"^1er$", "1", n.replace("1er ", "1 ")) for n in res]


# article cité pour comparaison (règle du 10/11/2026, écrite sur les erreurs de la graine 2033, mesurée sur la graine
# 2034) : dans la même proposition, après « avec » (« ne présente pas de lien … avec son article 3 », « avec celles
# précitées de l'article 14 ») ; ou article de code introduit par la loi (« un nouvel article 59 duovicies au sein
# du code des douanes ») ; ou article du texte initial
COMPARAISON_AVANT = re.compile(r"\bavec\b|\bnouvel\s*$")
COMPARAISON_APRES = re.compile(r"^\s*(?:[a-z]+ )?(?:au sein d|dans le code|du texte initial|de la loi initiale)")


# liste de comparaison coupée par des virgules (règle du 15/11/2026, revue de nuit n° 13 ; erreur de la graine 2035,
# 2023-863 : « pas de lien, même indirect, avec celles précitées de l'article 9 du projet de loi initial, celles de
# l'article 11 … et celles de l'article 14 ») : dans la même phrase, tout article cité après « lien … avec » est
# un terme de la comparaison
LIEN_AVEC = re.compile(r"\blien,? (?:même indirect,? )?avec\b")


def comparaison(texte, m):
    avant = re.split(r"[,;.:]", texte[max(0, m.start() - 150) : m.start()])[-1]
    phrase = re.split(r"[;.] ", texte[max(0, m.start() - 600) : m.start()])[-1]
    return bool(
        COMPARAISON_AVANT.search(avant)
        or LIEN_AVEC.search(phrase)
        or COMPARAISON_APRES.match(texte[m.end() : m.end() + 40])
    )


def articles_cites(texte):
    """Numéros d'articles de la loi déférée cités dans un passage (hors Constitution, codes, autres textes, articles
    cités pour comparaison)."""
    texte = re.sub(r"«[^»]*»", " ", texte)  # citations (article 45 de la Constitution, articles de code)
    res = []
    for m in ARTICLES.finditer(texte):
        if AUTRE_TEXTE.match(texte[m.end() : m.end() + 60]) or comparaison(texte, m):
            continue
        res += numeros(m.group(1))
    return res


# phrases qui citent des articles sans désigner les dispositions censurées : griefs des requérants, description du
# projet ou de la proposition de loi initial (règle du 09/11/2026, après lecture de l'échantillon de la graine 2030)
# (« saisi » seul retiré le 09/11/2026 après la mesure de la graine 2031 : « le juge doit être saisi »)
# (10/11/2026, erreur de la graine 2033, 2020-801) : description du texte initial à l'imparfait, « Son article 1er
# instaurait … », « Ses articles 2 à 4 prévoyaient … »
# (11/11/2026, lecture complète du passage, erreur de 2019-794 : « Enfin, les articles 31 à 50, composant le titre V,
# rassemblaient … ») : même description quand l'article est sujet du verbe à l'imparfait, avec ou sans apposition
DESCRIPTION = re.compile(
    r"requérant|projet de loi|proposition de loi|auteurs de la (?:\w+ )?saisine|^(?:Son|Ses) articles? .{0,40}?\b\w+(?:ait|aient)\b|"
    rf"^(?:\w+(?: \w+)?, )?(?:[Ll]es |[Ll]')articles? {LISTE}(?:, [^,]{{0,80}},)? \w+(?:ait|aient)\b"
)


def articles_designes(texte):
    """Articles cités dans les phrases qui désignent les dispositions examinées (voir DESCRIPTION) ; une phrase
    qui énonce le motif est toujours gardée."""
    res = []
    for phrase in re.split(r"(?<=[.;])\s+", texte):
        if DESCRIPTION.search(phrase) and not MOTIF.search(phrase):
            continue
        res += articles_cites(phrase)
    return res


def censures_dispositif(d):
    """Articles de la loi déférée que le dispositif déclare (en tout ou en partie) contraires à la Constitution."""
    t = d["texte"]
    m = A.DISPOSITIF.search(t)
    if not m:
        return set()
    disp = FIN_DISPOSITIF.split(t[m.end() :])[0]
    res = set()
    for p in re.split(r"Article (?:\d+|1er)\s*\.?\s*[-–—]", disp):
        if re.search(r"contraires? à la Constitution", p) and not re.search(r"\bconformes? à la Constitution", p):
            res.update(articles_cites(p))
    return res


def cle_article(a):
    return (int(re.match(r"\d+", a).group()), a) if re.match(r"\d+", a) else (10**6, a)


def decisions(constit):
    """Décisions DC (lois ordinaires et de finances), la version la plus longue de chaque numéro."""
    vus = {}
    for f in glob.glob(f"{constit}/**/*.xml", recursive=True):
        d = A.lire(f)
        if d and d["nature"] == "DC" and d["nq"] in ("DC03", "DC04", ""):
            d["texte"] = d["texte"].replace("&nbsp;", " ")
            k = d["numero"]
            if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
                vus[k] = d
    return vus


def decompte(constit):
    vus = decisions(constit)
    paragraphes, stats = [], collections.Counter()
    for k, d in sorted(vus.items()):
        disp = censures_dispositif(d)
        for motif, _, segment, _ in A.censures(d, longueur=None):
            if not (motif.startswith("cavalier") or "entonnoir" in motif):
                continue
            # 1. la conclusion (« il s'ensuit que les articles 7 et 10 ont été adoptés… »), après le dernier énoncé
            #    du motif ; 2. à défaut, tout le passage qui précède le dernier énoncé du motif, depuis la fin de la
            #    censure précédente (avant le 11/11/2026 : les 3 000 derniers caractères seulement, ce qui perdait les
            #    premiers articles quand le Conseil enchaîne plusieurs cavaliers avant une seule conclusion ; trouvé
            #    par un contrôle externe, 2026-903 : 25 cavaliers publiés, 11 retenus ; revue de nuit n° 9)
            # citations retirées d'abord : l'article 45 de la Constitution, souvent cité, contient lui-même le motif
            seg = re.sub(r"«[^»]*»", " ", segment)
            seg = re.sub(r"Sans préjudice de l'application des articles 40 et 41[^;.]*", " ", seg)
            motifs = list(MOTIF.finditer(seg))
            conclusion = seg[motifs[-1].end() :] if motifs else ""
            avant = seg[: motifs[-1].start()] if motifs else seg
            # le segment découpé peut contenir une censure précédente entière : on ne garde que ce qui la suit
            # (sans compter la censure qui termine le segment lui-même, quand le motif n'a pas été repéré)
            fins = [m for m in FIN_CENSURE.finditer(avant) if len(seg) - m.end() > 200]
            if fins:
                avant = SUITE_CENSURE.sub("", avant[fins[-1].end() :])
            cites = list(dict.fromkeys(articles_cites(conclusion)))
            retenus = [a for a in cites if a in disp]
            if not retenus:
                # 2. la désignation, dans le paragraphe lui-même (avant le dernier énoncé du motif)
                cites = list(dict.fromkeys(cites + articles_designes(avant)))
                retenus = [a for a in cites if a in disp]
            if not retenus:
                # 3. la désignation peut précéder le début du raisonnement découpé (considérant de principe pris
                #    pour une conclusion) : on lit les 3 000 caractères qui précèdent, mais seulement après la
                #    dernière censure qu'ils contiennent, pour ne pas reprendre les articles du paragraphe de
                #    censure précédent (revue n° 7 du 10/11/2026 : 43 articles comptés dans deux catégories)
                # segment cherché en entier (11/11/2026) : ses 200 premiers caractères peuvent être une formule
                # répétée (« les dispositions adoptées en méconnaissance de la règle de procédure relative au contenu
                # des lois de finances »), qui renvoyait au premier paragraphe de ce type (2025-874, article 177)
                debut = d["texte"].find(segment)
                amont = re.sub(r"«[^»]*»", " ", d["texte"][max(0, debut - 3000) : debut]) if debut > 0 else ""
                fins = list(FIN_CENSURE.finditer(amont))
                if fins:
                    amont = SUITE_CENSURE.sub("", amont[fins[-1].end() :])
                cites = list(dict.fromkeys(cites + articles_designes(amont + " " + avant)))
                retenus = [a for a in cites if a in disp]
            # motif lu dans le dernier énoncé, quand il est proche de la conclusion (un paragraphe peut écarter un
            # cavalier puis censurer pour l'entonnoir)
            if motifs and len(seg) - motifs[-1].end() < 1500:
                dernier = motifs[-1].group(0)
                if "indirect" in dernier:
                    motif = "cavalier"
                elif re.search(r"relation directe|première lecture", dernier):
                    motif = "procédure : entonnoir"
                else:
                    motif = "cavalier financier"
            cas = "articles retenus" if retenus else ("articles hors dispositif" if cites else "aucun article lu")
            stats[cas] += 1
            paragraphes.append(
                {
                    "decision": k,
                    "date": d["date"],
                    "motif": motif,
                    "cites": cites,
                    "retenus": retenus,
                    "cas": cas,
                    "segment": segment,
                }
            )
    return paragraphes, stats


# contrôle externe automatique (11/11/2026, revue de nuit n° 9) : décomptes publiés par d'autres, comparés à chaque
# exécution. Valeur attendue : un nombre d'articles, ou la liste des articles quand la source la donne. Catégorie :
# celle que la source compte (None : toutes). Une source « non lue en entier » est un indice, pas une preuve.
TEMOINS = [
    ("2016-745", "cavalier", 36, "B. Fargeaud, JP blog, 12/02/2024"),
    ("2018-771", "cavalier", 23, "B. Fargeaud, JP blog, 12/02/2024"),
    ("2023-863", "cavalier", 32, "B. Fargeaud, JP blog, 12/02/2024 (33 avant la règle du 15/11/2026)"),
    (
        "2025-874",
        "cavalier financier",
        {"155", "174", "176", "177", "179", "180", "181", "187", "194"},
        "LCP, 13/02/2025",
    ),
    ("2025-874", "procédure : entonnoir", {"108"}, "LCP, 13/02/2025"),
    ("2025-876", None, 11, "résultat de recherche, non lu en entier"),
    ("2026-903", None, 25, "Robert & Associés (« 25 des 84 articles … cavaliers législatifs »)"),
    ("2026-915", None, {"10", "18", "26", "41", "65"}, "résultat de recherche, non lu en entier"),
]


def controle_externe(paragraphes):
    """Compare les articles retenus aux décomptes publiés (TEMOINS) ; renvoie le nombre d'écarts."""
    ecarts = 0
    print("\nContrôle externe (décomptes publiés) :")
    for dec, cat, attendu, source in TEMOINS:
        nous = {a for p in paragraphes if p["decision"] == dec and cat in (None, p["motif"]) for a in p["retenus"]}
        if isinstance(attendu, set):
            ok = nous == attendu
            detail = "" if ok else f" (manquent {sorted(attendu - nous)}, en plus {sorted(nous - attendu)})"
            n_att = len(attendu)
        else:
            ok, detail, n_att = len(nous) == attendu, "", attendu
        ecarts += not ok
        print(
            f"  {'ok   ' if ok else 'ÉCART'} {dec} {cat or 'toutes catégories':22} publié {n_att:3}, nous {len(nous):3}{detail} — {source}"
        )
    return ecarts


def main(constit, echantillon=False):
    paragraphes, stats = decompte(constit)
    print(f"Paragraphes de censure (cavaliers et entonnoir) : {len(paragraphes)}")
    for k, v in stats.most_common():
        print(f"  {k:30} {v}")
    par_motif = collections.defaultdict(set)
    for p in paragraphes:
        for a in p["retenus"]:
            par_motif[p["motif"]].add((p["decision"], a))
    print("\nArticles distincts censurés (décision, article) :")
    for k, v in sorted(par_motif.items()):
        print(f"  {k:30} {len(v)}")
    # articles comptés dans au moins deux catégories (intersections deux à deux ; avant le 10/11/2026, le calcul
    # ne retenait que les articles présents dans les trois à la fois)
    double = {x for a, b in itertools.combinations(par_motif.values(), 2) for x in a & b}
    print(f"  dans deux catégories            {len(double)}")
    print(f"  articles distincts, toutes catégories {len(set().union(*par_motif.values()))}")
    controle_externe(paragraphes)
    if echantillon:
        # paragraphes déjà lus (graines 2030 à 2037 : tous les 236 paragraphes, au 11/11/2026) : listés par décision et fin du segment dans
        # docs/sources/c5_paragraphes_lus.csv (10/11/2026), car le tirage par position change dès que le repérage
        # des censures en amont est corrigé. Graine 2037 (11/11/2026) : mesure de la lecture complète du passage ;
        # paragraphes affichés EN ENTIER, avec les articles du dispositif et ceux que retiennent les autres
        # paragraphes de la décision, pour juger aussi que rien ne manque (la graine 2036 n'affichait que les
        # 2 500 derniers caractères : complétude non jugée, mesure retirée)
        with open(os.path.join(RACINE, "docs/sources/c5_paragraphes_lus.csv"), encoding="utf-8") as fh:
            deja = {(r["decision"], r["fin_du_segment_500"]) for r in csv.DictReader(fh, delimiter=";")}
        cle = [(p["decision"], re.sub(r"\s+", " ", p["segment"][-500:])) for p in paragraphes]
        reste = [i for i, k in enumerate(cle) if k not in deja]
        print(f"\nParagraphes jamais lus : {len(reste)}")
        dispositifs = {d: censures_dispositif(x) for d, x in decisions(constit).items()}
        random.seed(2037)
        tirage = random.sample(reste, min(30, len(reste)))
        for i, j in enumerate(tirage, 1):
            p = paragraphes[j]
            ailleurs = sorted(
                {a for q in paragraphes if q is not p and q["decision"] == p["decision"] for a in q["retenus"]},
                key=cle_article,
            )
            print(f"\n##### {i} {p['decision']} {p['motif']} | cités {p['cites']} | retenus {p['retenus']}")
            print(
                f"      dispositif {sorted(dispositifs[p['decision']], key=cle_article)} | retenus ailleurs {ailleurs}"
            )
            print(re.sub(r"\s+", " ", p["segment"]))


if __name__ == "__main__":
    main(sys.argv[1], "--echantillon" in sys.argv)
