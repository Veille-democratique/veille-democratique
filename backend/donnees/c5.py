# ruff: noqa: E501  (expressions copiées à l'identique de l'exploration, pour pouvoir les comparer ligne à ligne)
"""C5 : articles de la loi déférée visés par une censure pour cavalier ou entonnoir (jalon 2).

Reprise en code testé de `explorations/c5_articles.py` (lecture complète du passage du 11/11/2026, mesurée dans
`docs/sources/c5_articles.md` : 28/29 paragraphes justes et complets, 7 décomptes publiés sur 8 retrouvés). Les
expressions sont copiées à l'identique ; toute modification se fait d'abord dans l'exploration, avec une mesure,
puis ici, avec une nouvelle `REGLES_VERSION`.
"""

import re

from .censures import DISPOSITIF

REGLES_VERSION = "2026-11-15"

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
COMPARAISON_APRES = re.compile(
    r"^\s*(?:[a-z]+ )?(?:au sein d|dans le code|du texte initial|de la loi initiale)"
)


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


def censures_dispositif(t):
    """Articles de la loi déférée que le dispositif déclare (en tout ou en partie) contraires à la Constitution."""
    m = DISPOSITIF.search(t)
    if not m:
        return set()
    disp = FIN_DISPOSITIF.split(t[m.end() :])[0]
    res = set()
    for p in re.split(r"Article (?:\d+|1er)\s*\.?\s*[-–—]", disp):
        if re.search(r"contraires? à la Constitution", p) and not re.search(
            r"\bconformes? à la Constitution", p
        ):
            res.update(articles_cites(p))
    return res


def articles(texte, segment, motif, disp):
    """(motif relu, articles cités, articles retenus) pour une censure classée cavalier, cavalier financier ou
    entonnoir. `texte` : texte entier de la décision ; `segment` : raisonnement depuis la conclusion précédente ;
    `disp` : articles censurés au dispositif (`censures_dispositif`). Motifs aux libellés de l'exploration."""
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
        debut = texte.find(segment)
        amont = re.sub(r"«[^»]*»", " ", texte[max(0, debut - 3000) : debut]) if debut > 0 else ""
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
    return motif, cites, retenus
