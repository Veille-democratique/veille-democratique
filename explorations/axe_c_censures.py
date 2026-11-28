"""Exploration jalon 2 (axe C) : censures des décisions DC et QPC depuis 2010, motifs et normes méconnues.

Usage : python3 -I explorations/axe_c_censures.py data/raw/constit/merged [--exemples N] [--echantillon N GRAINE FICHIER]

Pour chaque décision DC ou QPC depuis le 01/01/2010, repère dans les motifs chaque conclusion de censure
(« sont contraires à la Constitution », « doivent être déclarés contraires à la Constitution »…), découpe le
raisonnement qui la précède (depuis la conclusion précédente « … à la Constitution »), classe le motif
(cavalier, cavalier financier, procédure, fond) et, pour le fond, la famille de la norme méconnue
(docs/jalon2/jalon2-definitions.md, § 2). Compare les périodes 2010-2016 (considérants) et 2017-2026 (paragraphes).

Script d'exploration, pas du code de production.
"""

import collections
import glob
import html
import re
import sys
import xml.etree.ElementTree as ET

# Conclusion de censure : « contraire(s) à la Constitution » dans les motifs, sauf négation, conditionnel
# (grief des requérants : « aurait été adoptée selon une procédure contraire… ») ou formule générale.
# « déclaré conforme à la Constitution avant le …, puis contraire à celle-ci à compter de cette date » :
# non-conformité de date à date (règle du 12/11/2026, décision du porteur : comptée comme censure au fond ;
# 2016-595 et 2017-692, seules décisions changées sur 1 397)
CENSURE = re.compile(r"contraires? à la Constitution|contraires? à celle-ci")
NON_CENSURE = re.compile(
    r"non contraires?|pas contraires?|ne sont pas|n'est pas|n'était pas|aurai(?:t|ent)|seraient|serait|"
    r"soutien(?:t|nent)|selon (?:les|eux|lui)|disposition contraire|nonobstant|font valoir|reprochent|"
    r"n'(?:ont|a) pas(?:, [^,]{0,20},)? été adoptée?s?|ni contraires?|dispositions? déclarées? contraires?|(?<!être )déclarée?s? contraires? ?$|"
    r"appartient au Conseil|interprétation contraire|demande(?:nt)? de déclarer|article 62|abrogation|effets de la déclaration|déclaration d'inconstitutionnalité|"
    # règles du 11/11/2026 (censures absentes des tables relues, graine 2040, docs/sources/censures_reperage_lus.csv) :
    # négations (« n'entraîne donc pas de rupture d'égalité contraire », « aucune de ces dispositions n'est contraire »),
    # citation de l'article 11 (« sans être contraire »)
    r"n'entraîn\w* (?:donc |ainsi )?pas\b|\baucune?\b[^.;]{0,80}\bn'(?:est|sont)\b|\bsans être\b|"
    # griefs au conditionnel singulier (« entraînerait une différence de traitement contraire ») et attribués aux
    # requérants (« ils estiment ») : cherchés près de la conclusion seulement, pas dans la phrase entière
    # (« s'il serait loisible au législateur … l'article 52 est contraire », 2025-875 ; « la commission … estime »
    # dans une disposition citée, 2010-611 : vraies censures écartées par la première écriture de la règle)
    r"\w+(?:erait|îtrait)\b|\b(?:[Ii]ls|[Ee]lles|requérant\w*|députés|sénateurs) (?:\w+ )?estiment\b|"
    # même date, mesure sur les 44 autres censures absentes des tables : demandes et conclusions des requérants
    # (« il demande au Conseil constitutionnel de déclarer contraires », « elle en conclut que … est contraire »),
    # négation (« ne doit pas conduire à juger cette contribution … contraire »)
    r"demande(?:nt)? au Conseil (?:constitutionnel )?de déclarer|\ben conclu(?:t|ent)\b|pas conduire à"
)
# Rappel d'une décision antérieure ou formule générale, cherché dans toute la phrase
RAPPEL = re.compile(
    r"\ba déclarée?s?\b|\bles a déclarée?s?\b|\bavait déclarée?s?\b|déclarant|\bVu |aucune de ses dispositions|"
    r"objet analogue|réécrire|déclarées? contraires? à la Constitution par|soutien(?:t|nent)|font valoir|reprochent|"
    r"demandent|\w+(?:eraient|îtraient|iraient)\b|ne porten?t? pas\b[^.;]*atteinte contraire|"
    # règles du 11/11/2026 (graine 2040) : rappels (« le Conseil constitutionnel a donc déclaré »), griefs au
    # subjonctif (« qu'il conviendrait … qu'il le déclare contraire »)
    r"\ba (?:donc |ainsi |alors |déjà )?déclarée?s?\b|\bavait (?:donc |ainsi |déjà )?déclarée?s?\b|"
    r"conviendrait|\bqu'il (?:le|la|les) déclare\b"
)
# Doublons (règle du 11/11/2026, graine 2040) : une phrase seule, sans raisonnement, qui suit immédiatement une
# censure pour un motif de procédure (« Elles ont donc été adoptées selon une procédure contraire à la Constitution.
# Par conséquent, … l'article 30 … est contraire à la Constitution ») ou un récapitulatif bref (« il résulte de ce
# qui précède que … doivent être déclarés contraires ») redit la censure précédente : elle n'est pas comptée.
# Même règle après l'énoncé seul de la méconnaissance (« portent au principe d'impartialité des juridictions une
# atteinte contraire à la Constitution ; que, par suite, l'article L. 251-3 … est contraire », 2011-635).
RECAPITULATIF = re.compile(r"[Ii]l résulte de (?:tout )?ce qui précède")
ENONCE = re.compile(r"(?:atteinte|procédure) contraire à la Constitution$")
# Fin de phrase : un point ou un point-virgule suivi d'une espace, sauf après une initiale (« L. 621-15 »,
# « L.O. 135 ») ; la règle précédente coupait la phrase au milieu d'une référence (2015-513/514/526).
FRONTIERE = re.compile(r"(?<!\b[A-Z])\. |; ")
DOUBLON_LONGUEUR = 300
# Censure par voie de conséquence : reprend le motif et la norme de la censure précédente
CONSEQUENCE = re.compile(
    r"n'(?:en )?(?:est|sont) pas séparables?|inséparables?|par coordination|par voie de conséquence|"
    r"pour les mêmes motifs|pour le même motif|qui en sont indissociables|indissociables?"
)
# « conforme à la Constitution avant le …, puis contraire à celle-ci » : la première moitié de la phrase ne borne
# pas le raisonnement de la censure qui la suit (règle du 12/11/2026)
CONCLUSION = re.compile(r"à la Constitution(?! avant le [^.;]{0,40}, puis contraires? à celle-ci)|contraires? à celle-ci")
DISPOSITIF = re.compile(r"D\s*É\s*C\s*I\s*D\s*E\b|LE CONSEIL CONSTITUTIONNEL DÉCIDE|Le Conseil constitutionnel décide")

CAVALIER = re.compile(r"lien,? même indirect|ne présenten?t? pas de lien avec")
# lien reconnu (« ne peuvent être regardées comme dépourvues de lien, même indirect ») et citation de l'article 45 :
# pas un cavalier (règle du 10/11/2026, erreurs des graines 2034 et 2035 de c5_articles.py : 2011-635, 2022-846)
LIEN_RECONNU = re.compile(r"«[^»]*»|dépourvue?s? de (?:tout )?lien,? (?:même|au moins) indirect")
# grief écarté juste après la conclusion : « le grief tiré de ce que cet article a été adopté selon une procédure
# contraire à la Constitution doit être écarté » (même règle, 2011-635)
# griefs des requérants (« soutiennent que cet article aurait été introduit … selon une procédure contraire ») et
# griefs écartés : ils ne disent pas le motif de la censure (même règle, 2022-846)
GRIEFS = re.compile(
    r"[^.;]*(?:soutien(?:t|nent)|font valoir|reprochent|estiment|aurai(?:t|ent)|serai(?:t|ent)|grief tiré de ce que)[^.;]*[.;]"
)
GRIEF_ECARTE = re.compile(r"^\s*(?:doi(?:t|vent) être (?:écartés?|rejetés?)|ne (?:peut|peuvent) qu'être écartés?|manquent? en fait)")
FINANCIER = re.compile(
    r"(?:n'(?:a|ont)|ne trouven?t?)(?: donc| ainsi)? pas (?:sa|leur) place dans (?:une|la) loi de (?:finances|financement)|"
    r"ne rel[eè]v(?:e|ent) pas davantage d'une des autres catégories|"
    r"ne rel[eè]v(?:e|ent) pas (?:du domaine|de la catégorie)|domaine des lois de (?:finances|financement)|"
    r"étrangères? au domaine des lois de"
)
ENTONNOIR = re.compile(r"entonnoir|relation directe avec une disposition restant en discussion|après la première lecture")
# « irrecevab » retiré le 15/11/2026 (revue de nuit n° 13) : le mot vient presque toujours de la disposition
# examinée ou de la procédure devant le Conseil (« toute nouvelle demande … est déclarée irrecevable », « les
# conclusions aux fins d'irrecevabilité de cette intervention sont rejetées »), pas du motif de la censure. Mesure :
# les 9 censures classées « procédure » par ce seul mot depuis 2010 étaient toutes des censures au fond
# (2010-611 DC, 2010-15/23, 2011-190, 2019-774, 2021-900, 2023-863 DC, 2024-1105, 2025-1149 QPC), aucune autre ne change
PROCEDURE = re.compile(
    r"selon une procédure contraire|adoptée?s? selon une procédure|article 40 de la Constitution|"
    r"au terme d'une procédure contraire|entonnoir|en nouvelle lecture|après la réunion de la commission mixte paritaire"
)

FAMILLES = {
    1: r"vie privée|liberté individuelle|aller et venir|liberté d'expression|libre communication des pensées|"
    r"liberté d'association|liberté de conscience|liberté religieuse|vie familiale normale|domicile|"
    r"liberté personnelle|secret des correspondances|droit d'expression collective|liberté de réunion|"
    r"dignité de la personne|droit d'asile|article 66 de la Constitution|liberté de manifest|"
    r"article 11 de la Déclaration|article 10 de la Déclaration|pluralisme|liberté de communication",
    2: r"légalité des délits|nécessité des peines|proportionnalité des peines|"
    r"(?:peine|sanction|amende)s? manifestement disproportionnées?|manifestement hors de proportion avec la gravité|"
    r"non-rétroactivité|présomption d'innocence|droits de la défense|recours juridictionnel effectif|"
    r"droit à un recours|procès équitable|individualisation des peines|article 8 de la Déclaration|"
    r"article 9 de la Déclaration|rigueur (?:qui ne serait pas )?nécessaire|impartialité|"
    r"indépendance des juridictions|principe du contradictoire|équilibre des droits des parties|"
    r"justice (?:pénale )?des mineurs|droit au maintien des liens|garde à vue|équilibre du droit des parties|"
    r"droits? des victimes|droit de se taire",
    3: r"égalité devant la loi|principe d'égalité|égalité devant les charges publiques|"
    r"article 13 de la Déclaration|article 6 de la Déclaration|égalité devant la justice|égal accès|"
    r"égalité devant le suffrage|rupture (?:caractérisée )?de l'égalité|critères objectifs et rationnels|"
    r"différence de traitement|rapport direct avec l'objet de la loi",
    4: r"droit de propriété|article 17 de la Déclaration|liberté d'entreprendre|liberté contractuelle|"
    r"situations légalement acquises|attentes légitimes|économie des contrats|article 4 de la Déclaration|"
    r"garantie des droits|motif impérieux d'intérêt général|sécurité juridique",
    5: r"Préambule de (?:la Constitution du 27 octobre )?1946|droit de grève|liberté syndicale|"
    r"participation des travailleurs|protection de la santé|Charte de l'environnement|"
    r"droit d'obtenir un emploi|alinéa du Préambule|participation du public",
    6: r"étendue de sa compétence|incompétence négative|séparation des pouvoirs|libre administration|"
    r"article 34 de la Constitution|article 72|intelligibilité|accessibilité de la loi|"
    r"article 3 de la Constitution|souveraineté|article 21 de la Constitution|article 13 de la Constitution|"
    r"pouvoir réglementaire|domaine de la loi organique|autonomie financière|article 47-1|"
    r"article 2 de la Constitution|article 37-1|article 38 de la Constitution|article 48 de la Constitution|"
    r"injonction au Gouvernement|loi organique du 1er août 2001|loi organique relative aux lois de financement|"
    r"article 12 de la Déclaration|article 24 de la Constitution|article 20 de la Constitution|portée normative|"
    r"inintelligibles?",
}
FAMILLES = {k: re.compile(v) for k, v in FAMILLES.items()}

# Normes citées par numéro : « articles 7, 8 et 9 de la Déclaration de 1789 », « articles 72 et 77 de la Constitution »
ENUMERATION = re.compile(
    r"articles? ((?:\d+(?:-\d+)?(?:er)?(?:, | et | ou ))*\d+(?:-\d+)?(?:er)?) (?:de la Déclaration|de la Constitution|de la Charte de l'environnement)"
)
DECLARATION = {1: 3, 2: 1, 4: 4, 6: 3, 7: 2, 8: 2, 9: 2, 10: 1, 11: 1, 12: 6, 13: 3, 14: 6, 15: 6, 16: 2, 17: 4}
CONSTITUTION = {1: 3, 66: 1, "66-1": 2}  # autres articles de la Constitution : organisation des pouvoirs (6)


SECURITE_JURIDIQUE = re.compile(
    r"situations légalement acquises|attentes légitimes|motif impérieux d'intérêt général|validation|"
    r"sécurité juridique|effets qui peuvent légitimement être attendus|rétroacti"
)


def familles_enumeration(m, contexte=""):
    """Famille majoritaire des articles énumérés (à égalité, la première citée). L'article 16 de la Déclaration
    protège le droit au recours (2) ou, quand le raisonnement porte sur la sécurité juridique, la garantie des
    droits (4)."""
    numeros = re.findall(r"\d+(?:-\d+)?", m.group(1))
    if "Charte" in m.group(0):
        return 5
    if "Déclaration" in m.group(0):
        if numeros == ["16"] and SECURITE_JURIDIQUE.search(contexte):
            return 4
        fams = [DECLARATION[int(n)] for n in numeros if n.isdigit() and int(n) in DECLARATION]
    else:
        fams = [CONSTITUTION.get(int(n) if n.isdigit() else n, 6) for n in numeros]
    return max(fams, key=fams.count) if fams else None


def normaliser(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = t.replace("’", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", t)


def lire(f):
    r = ET.parse(f).getroot()
    nature = (r.findtext(".//NATURE") or "").strip()
    date = (r.findtext(".//DATE_DEC") or "").strip()
    if nature not in ("DC", "QPC") or date < "2010-01-01":
        return None
    contenu = r.find(".//CONTENU")
    texte = normaliser(ET.tostring(contenu, encoding="unicode")) if contenu is not None else ""
    return {
        "numero": (r.findtext(".//NUMERO") or "").strip(),
        "nature": nature,
        "nq": (r.findtext(".//NATURE_QUALIFIEE") or "").strip(),
        "date": date,
        "solution": (r.findtext(".//SOLUTION") or "").strip(),
        "texte": texte,
    }


def censures(d, longueur=900):
    """Liste (motif, familles, extrait, règle) pour chaque conclusion de censure des motifs ; l'extrait garde les
    `longueur` derniers caractères du raisonnement (None : le raisonnement entier, depuis la conclusion précédente)."""
    t = d["texte"]
    m = DISPOSITIF.search(t)
    motifs = t[: m.start()] if m else t
    res = []
    fin_prec = 0
    fin_censure = -1  # fin de la dernière censure retenue
    for c in CONCLUSION.finditer(motifs):
        segment = motifs[fin_prec : c.end()]
        debut = c.start()
        borne = max(fin_prec, debut - 120)
        fin_prec_avant, fin_prec = fin_prec, c.end()
        if not CENSURE.search(motifs[borne : c.end()]):
            continue
        if GRIEF_ECARTE.match(motifs[c.end() : c.end() + 60]):
            continue
        frontiere = max((f.start() for f in FRONTIERE.finditer(motifs, max(0, fin_prec_avant - 1), debut)), default=-1)
        phrase = motifs[max(borne, frontiere) : debut]
        if NON_CENSURE.search(phrase):
            continue
        phrase_entiere = motifs[max(fin_prec_avant, frontiere) : debut]
        if RAPPEL.search(phrase_entiere):
            continue
        if res and CONSEQUENCE.search(phrase_entiere):
            res.append((res[-1][0], res[-1][1], segment[-longueur:] if longueur else segment, res[-1][3]))
            fin_censure = c.end()
            continue
        if res and fin_prec_avant == fin_censure and len(segment) < DOUBLON_LONGUEUR:
            corps = re.sub(r"^[\s.;,]*(?:\d+\.\s*)?", "", motifs[fin_prec_avant:debut])
            enonce = res[-1][0] != "fond" or ENONCE.search(motifs[:fin_censure])
            if enonce and not FRONTIERE.search(corps):
                continue
            if RECAPITULATIF.search(FRONTIERE.split(corps)[-1]):
                continue
        texte_motif = GRIEFS.sub(" ", LIEN_RECONNU.sub(" ", segment))
        if CAVALIER.search(texte_motif):
            motif = "cavalier"
        elif FINANCIER.search(texte_motif):
            motif = "cavalier financier"
        elif ENTONNOIR.search(texte_motif):
            motif = "procédure : entonnoir"
        elif PROCEDURE.search(texte_motif):
            motif = "procédure"
        else:
            motif = "fond"
        fams = []
        if motif == "fond":
            # Norme lue d'abord dans la conclusion (« méconnaît… », « porte atteinte à… »), à défaut dans tout le
            # raisonnement (marqué « large »)
            fin = segment[-450:]
            fams = sorted(k for k, rx in FAMILLES.items() if rx.search(fin))
            if not fams:
                fams = [f"{k} large" for k, rx in FAMILLES.items() if rx.search(segment)]
        res.append((motif, fams, segment[-longueur:] if longueur else segment, norme_principale(segment) if motif == "fond" else None))
        fin_censure = c.end()
    return res


INCOMPETENCE = re.compile(r"étendue de sa compétence|incompétence négative")


def normes(texte, contexte=""):
    """Liste (position de fin, famille, incompétence ?) des normes nommées dans le texte."""
    res = [(m.end(), k, bool(INCOMPETENCE.fullmatch(m.group(0)))) for k, rx in FAMILLES.items() for m in rx.finditer(texte)]
    res += [(m.end(), f, False) for m in ENUMERATION.finditer(texte) if (f := familles_enumeration(m, contexte or texte))]
    return sorted(res)


def norme_principale(segment):
    """(famille principale, familles secondaires). Principale : dernière norme nommée dans la conclusion
    (450 derniers caractères) ; pour une incompétence négative, le dernier droit nommé dans la conclusion s'il y en
    a un (« dans des conditions affectant… ») ; à défaut, première norme rappelée dans le raisonnement ; à défaut, 7.
    Secondaires : les autres familles nommées dans la conclusion."""
    fin = normes(segment[-450:], segment)
    if fin:
        principale = fin[-1][1]
        if fin[-1][2]:
            droits = [f for _, f, inc in fin if f != 6 and not inc]
            principale = droits[-1] if droits else 6
        return principale, sorted({f for _, f, _ in fin} - {principale})
    tout = normes(segment)
    return (tout[0][1] if tout else 7), []


def echantillon(decs, n, graine, chemin):
    """Tire n censures au fond (graine fixe) et les écrit en JSON lignes, avec la famille proposée."""
    import json
    import random

    toutes = [
        (d, c)
        for d in sorted(decs, key=lambda d: (d["nature"], d["numero"]))
        if d["nature"] == "QPC" or d["nq"] in ("DC03", "DC04", "")
        for c in censures(d)
        if c[0] == "fond"
    ]
    tirage = random.Random(graine).sample(toutes, n)
    with open(chemin, "w") as f:
        for i, (d, (_, fs, extrait, principale)) in enumerate(tirage, 1):
            ligne = {"n": i, "nature": d["nature"], "numero": d["numero"], "date": d["date"]}
            ligne |= {"proposee": principale[0], "secondaires": principale[1], "familles": [str(x) for x in fs]}
            ligne["extrait"] = extrait
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    print(f"{n} censures sur {len(toutes)} écrites dans {chemin}")


def main(base, exemples=0, ech=None):
    decs = [d for f in glob.glob(f"{base}/**/*.xml", recursive=True) if (d := lire(f))]
    vus = {}
    for d in decs:  # un numéro peut figurer dans plusieurs versions : garder la plus longue
        k = (d["nature"], d["numero"])
        if k not in vus or len(d["texte"]) > len(vus[k]["texte"]):
            vus[k] = d
    decs = list(vus.values())
    if ech:
        return echantillon(decs, *ech)
    periode = lambda d: "2010-2016" if d["date"] < "2017-01-01" else "2017-2026"
    stats = collections.defaultdict(collections.Counter)
    fams = collections.defaultdict(collections.Counter)
    sans_norme = collections.defaultdict(list)
    non_conf_sans_censure = collections.Counter()
    for d in decs:
        if d["nature"] == "DC" and d["nq"] not in ("DC03", "DC04", ""):
            continue  # lois ordinaires et organiques seulement (comme l'indicateur 3)
        cle = f"{d['nature']} {periode(d)}"
        stats[cle]["décisions"] += 1
        cs = censures(d)
        if "non conformit" in d["solution"].lower():
            stats[cle]["décisions de non-conformité"] += 1
            if not cs:
                non_conf_sans_censure[cle] += 1
        for motif, fs, extrait, principale in cs:
            stats[cle][f"censures : {motif}"] += 1
            if motif == "fond":
                if fs and any("large" in str(f) for f in fs):
                    stats[cle]["fond, norme lue dans tout le raisonnement"] += 1
                stats[cle][f"fond, norme principale {principale[0]}"] += 1
                if principale[1]:
                    stats[cle]["fond, avec familles secondaires"] += 1
                if fs:
                    stats[cle]["fond, norme identifiée"] += 1
                    for f in fs:
                        fams[cle][f] += 1
                else:
                    sans_norme[cle].append((d["numero"], extrait))
    for cle in sorted(stats):
        s = stats[cle]
        fond = s["censures : fond"]
        print(f"\n== {cle}")
        for k, v in sorted(s.items()):
            print(f"  {k:32} {v}")
        if fond:
            print(f"  part du fond avec norme identifiée : {100 * s['fond, norme identifiée'] / fond:.0f} %")
        print(f"  familles (une censure peut en avoir plusieurs) : {dict(sorted(fams[cle].items(), key=str))}")
        print(f"  non-conformités sans conclusion de censure repérée : {non_conf_sans_censure[cle]}")
        for num, ex in sans_norme[cle][:exemples]:
            print(f"    [{num}] …{ex[-300:]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    ech = None
    if "--echantillon" in a:  # --echantillon N GRAINE FICHIER
        i = a.index("--echantillon")
        ech = (int(a[i + 1]), int(a[i + 2]), a[i + 3])
    main(a[0], int(a[a.index("--exemples") + 1]) if "--exemples" in a else 0, ech)
