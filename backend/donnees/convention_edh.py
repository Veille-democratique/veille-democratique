"""Articles de la Convention européenne des droits de l'homme et de ses protocoles : intitulé officiel et
libellé court, pour ne jamais citer un numéro d'article sans dire de quoi il s'agit (règle D11 de
docs/synthese/cedh-definitions.md, demande du porteur du 16/12/2026).

Intitulés relevés le 16/12/2026 dans le texte publié par la Cour
(https://www.echr.coe.int/documents/d/echr/convention_fra, Convention telle qu'amendée par le protocole
n° 15). Les libellés courts sont de l'observatoire.

Codes : ceux de HUDOC, ramenés à l'article (« 8 », « P1-1 » = protocole n° 1, article 1).
"""

# code : (intitulé officiel, libellé court)
ARTICLES: dict[str, tuple[str, str]] = {
    "2": ("Droit à la vie", "droit à la vie"),
    "3": ("Interdiction de la torture", "torture et traitements inhumains"),
    "4": ("Interdiction de l'esclavage et du travail forcé", "esclavage et travail forcé"),
    "5": ("Droit à la liberté et à la sûreté", "liberté et sûreté"),
    "6": ("Droit à un procès équitable", "procès équitable"),
    "7": ("Pas de peine sans loi", "pas de peine sans loi"),
    "8": ("Droit au respect de la vie privée et familiale", "vie privée et familiale"),
    "9": ("Liberté de pensée, de conscience et de religion", "liberté de pensée et de religion"),
    "10": ("Liberté d'expression", "liberté d'expression"),
    "11": ("Liberté de réunion et d'association", "liberté de réunion et d'association"),
    "12": ("Droit au mariage", "droit au mariage"),
    "13": ("Droit à un recours effectif", "recours effectif"),
    "14": ("Interdiction de discrimination", "discrimination"),
    "15": ("Dérogation en cas d'état d'urgence", "dérogation en cas d'état d'urgence"),
    "16": ("Restrictions à l'activité politique des étrangers", "activité politique des étrangers"),
    "17": ("Interdiction de l'abus de droit", "abus de droit"),
    "18": ("Limitation de l'usage des restrictions aux droits", "usage des restrictions aux droits"),
    "34": ("Requêtes individuelles", "requêtes individuelles"),
    "38": ("Examen contradictoire de l'affaire", "examen contradictoire"),
    "46": ("Force obligatoire et exécution des arrêts", "exécution des arrêts"),
    "P1-1": ("Protection de la propriété", "propriété"),
    "P1-2": ("Droit à l'instruction", "droit à l'instruction"),
    "P1-3": ("Droit à des élections libres", "élections libres"),
    "P4-1": ("Interdiction de l'emprisonnement pour dette", "emprisonnement pour dette"),
    "P4-2": ("Liberté de circulation", "liberté de circulation"),
    "P4-3": ("Interdiction de l'expulsion des nationaux", "expulsion des nationaux"),
    "P4-4": ("Interdiction des expulsions collectives d'étrangers", "expulsions collectives"),
    "P6-1": ("Abolition de la peine de mort", "peine de mort"),
    "P7-1": ("Garanties procédurales en cas d'expulsion d'étrangers", "expulsion d'étrangers"),
    "P7-2": ("Droit à un double degré de juridiction en matière pénale", "double degré de juridiction"),
    "P7-3": ("Droit d'indemnisation en cas d'erreur judiciaire", "erreur judiciaire"),
    "P7-4": ("Droit à ne pas être jugé ou puni deux fois", "être jugé deux fois"),
    "P7-5": ("Égalité entre époux", "égalité entre époux"),
    "P12-1": ("Interdiction générale de la discrimination", "discrimination (règle générale)"),
    "P13-1": ("Abolition de la peine de mort", "peine de mort en toutes circonstances"),
}


def article(code_hudoc: str) -> str:
    """Ramène un code de HUDOC à l'article : « 6-1 » → « 6 », « P1-1-1 » → « P1-1 ». Un code combiné
    (« 14+8-1 », article 14 combiné avec l'article 8) est ramené à son premier article, comme la Cour le
    compte dans ses tableaux annuels."""
    code = code_hudoc.strip().split("+")[0]
    morceaux = code.split("-")
    if code.upper().startswith("P") and len(morceaux) >= 2:
        return f"{morceaux[0].upper()}-{morceaux[1]}"
    return morceaux[0]


def libelle(code: str) -> str:
    """« article 8 (vie privée et familiale) », « article 1 du protocole n° 1 (propriété) ». Un code
    absent de la table reste lisible, sans libellé (« article 57 »)."""
    code = article(code)
    if code.startswith("P"):
        protocole, numero = code[1:].split("-")
        texte = f"article {numero} du protocole n° {protocole}"
    else:
        texte = f"article {code}"
    if code in ARTICLES:
        texte += f" ({ARTICLES[code][1]})"
    return texte
