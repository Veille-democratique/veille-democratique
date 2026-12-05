# ruff: noqa: E501
"""G8 : recours du Gouvernement à l'article 44, alinéas 2 et 3, de la Constitution, à l'Assemblée nationale
(étude des autres procédures du 04/12/2026, docs/synthese/etude-autres-procedures.md, réponse 3 du porteur).

Registre d'événements, pas de série calculée : chaque recours a été lu dans le compte rendu de la séance
(lecture de l'agent, sans modèle d'IA, le 04/12/2026), parce qu'une mention de l'article par un orateur n'est pas
un usage. Unité (réponse du porteur du 04/12/2026) : un recours par texte et par jour ; les séances du même jour
sont données en liens.
- alinéa 2 : le Gouvernement s'oppose à l'examen des amendements (ou sous-amendements) qui n'ont pas été soumis
  à la commission ;
- alinéa 3 (« vote bloqué ») : l'Assemblée se prononce par un seul vote sur tout ou partie du texte, en ne
  retenant que les amendements proposés ou acceptés par le Gouvernement.

Corpus lu : comptes rendus des séances de la 15e législature (depuis le 27/06/2017), de la 16e, et de la 17e
jusqu'au 30/11/2026. Les demandes refusées par le Gouvernement (26/06/2025, 25/06/2026, 29/10/2026) ne sont pas
des recours. Les nouveaux cas sont repérés par la commande `reperer_article44` (revue de nuit), puis lus avant
d'être ajoutés ici.
"""

LEGISLATURES = (15, 16, 17)
CORPUS_JUSQUAU = "2026-11-30"
URL_CR = "https://www.assemblee-nationale.fr/dyn/{leg}/comptes-rendus/seance/{uid}"
URL_DOSSIER = "https://www.assemblee-nationale.fr/dyn/{leg}/dossiers/{uid}"

# date, législature, alinéa, texte, nature du texte, dossier AN, séances (uid), membre du Gouvernement, ce qui a été fait
REGISTRE = [
    {
        "date": "2021-06-17",
        "legislature": 15,
        "alinea": 3,
        "texte": "Proposition de loi portant diverses mesures de justice sociale (deuxième lecture)",
        "dossier": "DLR5L15N38414",
        "seances": ["CRSANR5L15S2021O1N309"],
        "auteur": "secrétaire d'État chargée des personnes handicapées",
        "objet": "Vote unique sur l'article 3, à l'exclusion de tout amendement.",
    },
    {
        "date": "2025-02-06",
        "legislature": 17,
        "alinea": 2,
        "texte": "Proposition de loi visant à renforcer les conditions d'accès à la nationalité française à Mayotte",
        "dossier": "DLR5L17N51039",
        "seances": ["CRSANR5L17S2025O1N094"],
        "auteur": "ministre d'État, garde des sceaux",
        "objet": "Opposition à l'examen des sous-amendements restant en discussion non soumis à la commission.",
    },
    {
        "date": "2026-01-22",
        "legislature": 17,
        "alinea": 2,
        "texte": "Proposition de loi visant à reconnaître une présomption de légitime défense pour les forces de "
        "l'ordre dans l'exercice de leurs fonctions",
        "dossier": "DLR5L17N51037",
        "seances": ["CRSANR5L17S2026O1N122", "CRSANR5L17S2026O1N123"],
        "auteur": "ministre de l'intérieur",
        "objet": "Opposition à l'examen des amendements et sous-amendements non soumis à la commission.",
    },
    {
        "date": "2026-04-16",
        "legislature": 17,
        "alinea": 2,
        "texte": "Proposition de loi relative à la sécurité, à la rétention administrative et à la prévention des "
        "risques d'attentat",
        "dossier": "DLR5L17N53284",
        "seances": ["CRSANR5L17S2026O1N208"],
        "auteur": "ministre de l'intérieur",
        "objet": "Opposition à l'examen des sous-amendements non soumis à la commission, à la demande du "
        "président de la commission des lois.",
    },
    {
        "date": "2026-07-07",
        "legislature": 17,
        "alinea": 2,
        "texte": "Proposition de loi visant à reconnaître une présomption de légitime défense pour les forces de "
        "l'ordre dans l'exercice de leurs fonctions",
        "dossier": "DLR5L17N51037",
        "seances": ["CRSANR5L17S2026E1N005"],
        "auteur": "ministre de l'intérieur",
        "objet": "Opposition à l'examen des sous-amendements restant en discussion, à la demande du président "
        "de la commission des lois.",
    },
    {
        "date": "2026-11-19",
        "legislature": 17,
        "alinea": 2,
        "texte": "Proposition de loi visant à retrouver la confiance et l'équilibre dans les rapports locatifs "
        "(deuxième lecture)",
        "dossier": "DLR5L17N53069",
        "seances": ["CRSANR5L17S2027O1N069"],
        "auteur": "Gouvernement, à la demande du rapporteur et du président de la commission",
        "objet": "Opposition à l'examen de tous les sous-amendements déposés non soumis à la commission.",
    },
]


def recours():
    """Registre enrichi des liens (compte rendu de chaque séance, dossier législatif), du plus récent au plus ancien."""
    res = []
    for r in REGISTRE:
        leg = r["legislature"]
        res.append(
            {
                **r,
                "dossier_url": URL_DOSSIER.format(leg=leg, uid=r["dossier"]),
                "comptes_rendus": [URL_CR.format(leg=leg, uid=u) for u in r["seances"]],
            }
        )
    return sorted(res, key=lambda r: r["date"], reverse=True)


def comptes():
    """Recours par législature et par alinéa (zéro compris)."""
    return [
        {
            "legislature": leg,
            "alinea_2": sum(1 for r in REGISTRE if r["legislature"] == leg and r["alinea"] == 2),
            "alinea_3": sum(1 for r in REGISTRE if r["legislature"] == leg and r["alinea"] == 3),
        }
        for leg in LEGISLATURES
    ]
