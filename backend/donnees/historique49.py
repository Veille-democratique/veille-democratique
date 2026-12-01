"""Historique du 49.3 et des motions de censure depuis 1958 (phase E, docs/synthese/sources.md, fiche 5 ;
réponses du porteur du 30/11/2026 : page de l'Assemblée jusqu'à la 14e législature, puis les données
ouvertes ; année parlementaire ; erreurs de la page corrigées par une correction datée et publiée).

Fonctions pures, testées dans tests/test_historique49.py. Règles écrites le 30/11/2026, avant le calcul :
- **législatures retenues** : 1 à 14. À partir de la 15e (21/06/2017), les faits viennent des données ouvertes
  (Engagement493, MotionCensure) ; la page de l'Assemblée n'y sert qu'au contrôle ;
- **date d'un engagement** : la première date de la cellule (« 29.05.1986 (séance du 28) » : 29/05/1986) ;
- **motions d'un engagement** : les dates de dépôt de la ligne, chacune avec la date de vote, la majorité
  requise et les voix de même rang ; « - » ou une cellule vide : pas de vote ;
- **texte budgétaire** : intitulé qui contient « loi de finances » (rectificative comprise), « financement
  (rectificative) de la sécurité sociale » ou « règlement » du budget, comme les procédures budgétaires de G1
  (PLF, PLFR, PLFSS, loi de règlement) ;
- **motion adoptée** : voix pour au moins égales à la majorité requise, ou mention « adoptée ».
"""

import datetime as dt
import re

DERNIERE_LEGISLATURE = 14
DATE = re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})")
BUDGETAIRE = re.compile(
    r"loi\s+de\s+finances|financement\s+(?:rectificative\s+)?de\s+la\s+s[ée]curit[ée]\s+sociale|"
    r"r[èe]glement\s+(?:du\s+budget|d[ée]finitif)",
    re.IGNORECASE,
)
_ENTIER = re.compile(r"\d+")
_PREMIER_MINISTRE = re.compile(r"\(([^()]+)\)\s*$")

# Erreurs de la page relevées le 30/11/2026 (fiche 5, § 3), corrigées par une correction datée : clé (alinéa,
# législature, date lue, début de l'intitulé) → (champ, valeur retenue, justification, preuve)
CORRECTIONS = {
    ("49-3", 12, "2005-02-10", "Égalité des chances"): (
        "date",
        "2006-02-10",
        "Année de l'engagement erronée dans la page de l'Assemblée : la loi pour l'égalité des chances a été "
        "débattue en 2006, et Dominique de Villepin n'était pas Premier ministre avant le 31 mai 2005",
        "Loi n° 2006-396 du 31 mars 2006 pour l'égalité des chances ; la page indique « séance du 9 », "
        "le 9 février 2006",
    ),
}


def dates(valeurs: list[str]) -> list[dt.date]:
    res = []
    for v in valeurs:
        for j, m, a in DATE.findall(v):
            try:
                res.append(dt.date(int(a), int(m), int(j)))
            except ValueError:
                continue
    return res


def _entier(valeur: str | None) -> int | None:
    m = _ENTIER.search(valeur or "")
    return int(m.group(0)) if m else None


def _rang(valeurs: list[str], i: int) -> str | None:
    return valeurs[i] if i < len(valeurs) else None


def adoptee(requis: int | None, pour: int | None, mention: str = "") -> bool:
    return "adopt" in mention.lower() or (requis is not None and pour is not None and pour >= requis)


def engagements(lignes: list[dict]) -> list[dict]:
    """Engagements (article 49, alinéa 3) des législatures retenues, avec leurs motions, dans l'ordre de la
    page ; `cle` identifie la ligne (législature, date lue, rang parmi les lignes de même date)."""
    res, rangs = [], {}
    for ligne in lignes:
        leg, c = ligne["legislature"], ligne["cellules"]
        d = dates(c[2])
        if leg > DERNIERE_LEGISLATURE or not d:
            continue
        texte = " ".join(c[1])
        rangs[(leg, d[0])] = rangs.get((leg, d[0]), 0) + 1
        depots, votes = dates(c[3]), dates(c[4])
        requis, pour = (c[5] if len(c) > 5 else []), (c[6] if len(c) > 6 else [])
        motions = [
            {
                "date_depot": depot,
                "date_vote": _rang(votes, i),
                "majorite_requise": _entier(_rang(requis, i)),
                "voix_pour": _entier(_rang(pour, i)),
            }
            for i, depot in enumerate(depots)
        ]
        for m in motions:
            m["adoptee"] = adoptee(m["majorite_requise"], m["voix_pour"])
        res.append(
            {
                "cle": f"49-3/L{leg}/{d[0].isoformat()}/{rangs[(leg, d[0])]}",
                "legislature": leg,
                "gouvernement": " ".join(c[0]),
                "texte": texte,
                "date": d[0],
                "budgetaire": bool(BUDGETAIRE.search(texte)),
                "motions": motions,
            }
        )
    return res


def motions_spontanees(lignes: list[dict]) -> list[dict]:
    """Motions de l'article 49, alinéa 2, des législatures retenues."""
    res, rangs = [], {}
    for ligne in lignes:
        leg, c = ligne["legislature"], ligne["cellules"]
        d = dates(c[0])
        if leg > DERNIERE_LEGISLATURE or not d:
            continue
        rangs[(leg, d[0])] = rangs.get((leg, d[0]), 0) + 1
        objet = " ".join(c[3])
        pm = _PREMIER_MINISTRE.search(objet)
        votes = dates(c[4])
        requis, pour = _entier(" ".join(c[5])), _entier(" ".join(c[6]) if len(c) > 6 else "")
        res.append(
            {
                "cle": f"49-2/L{leg}/{d[0].isoformat()}/{rangs[(leg, d[0])]}",
                "legislature": leg,
                "date_depot": d[0],
                "date_vote": votes[0] if votes else None,
                "auteurs": " ".join(c[1]),
                "objet": _PREMIER_MINISTRE.sub("", objet).strip(),
                "premier_ministre": pm.group(1).strip() if pm else "",
                "majorite_requise": requis,
                "voix_pour": pour,
                "adoptee": adoptee(requis, pour, " ".join(c[6]) if len(c) > 6 else ""),
            }
        )
    return res


def correction(alinea: str, fait: dict) -> tuple | None:
    """Correction écrite pour ce fait, s'il y en a une (clé : alinéa, législature, date lue, intitulé)."""
    date = fait.get("date") or fait.get("date_depot")
    texte = fait.get("texte") or fait.get("objet") or ""
    for (a, leg, jour, debut), valeur in CORRECTIONS.items():
        if (a, leg, jour) == (alinea, fait["legislature"], date.isoformat()) and texte.startswith(debut):
            return valeur
    return None
