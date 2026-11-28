# ruff: noqa: E501  (expressions copiées à l'identique de l'exploration, pour pouvoir les comparer ligne à ligne)
"""C1 : norme méconnue lue par les règles de lecture (classement provisoire et départage).

Reprise en code testé de `explorations/axe_c_censures.py` (familles et `norme_principale`, règles du 08/11/2026,
mesurées dans `docs/sources/axe_c_2010.md`). Les expressions sont copiées à l'identique.
"""

import re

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
DECLARATION = {
    1: 3,
    2: 1,
    4: 4,
    6: 3,
    7: 2,
    8: 2,
    9: 2,
    10: 1,
    11: 1,
    12: 6,
    13: 3,
    14: 6,
    15: 6,
    16: 2,
    17: 4,
}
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


INCOMPETENCE = re.compile(r"étendue de sa compétence|incompétence négative")


def normes(texte, contexte=""):
    """Liste (position de fin, famille, incompétence ?) des normes nommées dans le texte."""
    res = [
        (m.end(), k, bool(INCOMPETENCE.fullmatch(m.group(0))))
        for k, rx in FAMILLES.items()
        for m in rx.finditer(texte)
    ]
    res += [
        (m.end(), f, False)
        for m in ENUMERATION.finditer(texte)
        if (f := familles_enumeration(m, contexte or texte))
    ]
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
