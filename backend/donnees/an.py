"""Lecture des structures JSON de l'Assemblée nationale (règles établies dans docs/sources/)."""

ACTE_ENGAGEMENT = "AN21-DGVT"
ACTE_MOTION = "AN21-MOTION"
ACTE_VOTE_MOTION = "AN21-MOTION-VOTE"
PROCEDURE_ENGAGEMENT = "13"
PROCEDURES_BUDGETAIRES = {"3", "4", "21", "33"}  # PLF, PLFSS (et rectificatives), PLF rectificative, LRG


def liste(valeur) -> list:
    if valeur is None:
        return []
    return valeur if isinstance(valeur, list) else [valeur]


def actes(arbre) -> list[dict]:
    """Aplatit l'arbre des actes législatifs (dict ou liste, imbriqués)."""
    if arbre is None:
        return []
    if isinstance(arbre, dict) and "acteLegislatif" in arbre:
        arbre = arbre["acteLegislatif"]
    res = []
    for acte in liste(arbre):
        res.append(acte)
        res += actes(acte.get("actesLegislatifs"))
    return res


def est_engagement_493(acte: dict) -> bool:
    """`AN21-DGVT` sert aussi aux déclarations de l'article 50-1 : filtrer sur le type."""
    return (
        acte.get("codeActe") == ACTE_ENGAGEMENT
        and (acte.get("typeDeclaration") or {}).get("fam_code") == "Art.49.3"
    )


def vote_de_motion(motion: dict) -> dict:
    votes = [a for a in actes(motion.get("actesLegislatifs")) if a.get("codeActe") == ACTE_VOTE_MOTION]
    return votes[0] if votes else {}


def numero_texte(declaration: str) -> str:
    """`DECLANR5L17B0638-N0` → `DECLANR5L17B0638` (rapprochement avec le dossier du texte)."""
    return declaration.split("-N")[0] if declaration else ""


def date(valeur: str | None) -> str | None:
    return valeur[:10] if valeur else None


# ---------- liens vers les sources primaires (phase E5, formats vérifiés le 02/11/2026) ----------

SITE_AN = "https://www.assemblee-nationale.fr/dyn"
LEGIFRANCE_JORF = "https://www.legifrance.gouv.fr/jorf/id/"


def url_dossier(legislature, uid: str) -> str:
    """Page d'un dossier sur le site de l'Assemblée (dossiers législatifs, d'engagement, de motion)."""
    return f"{SITE_AN}/{int(legislature)}/dossiers/{uid}"


def url_scrutin(legislature, numero) -> str:
    """Page d'analyse d'un scrutin sur le site de l'Assemblée."""
    return f"{SITE_AN}/{int(legislature)}/scrutins/{int(numero)}"


def url_legifrance(jorftext: str) -> str:
    """Texte publié au Journal officiel, sur Légifrance (identifiant JORFTEXT lu dans DOLE)."""
    return f"{LEGIFRANCE_JORF}{jorftext}"
