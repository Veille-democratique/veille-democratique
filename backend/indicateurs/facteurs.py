"""Facteurs confondants publiés à côté de H (définitions du jalon 2 v0.6, § 1) : taux de saisine, volume
législatif, activité QPC. La composition du Conseil suit, lue dans les décisions (`PresenceDecision`).

- Lois : celles de C1 et de H (promulguées depuis le 1er janvier 2010, hors traités et lois
  constitutionnelles), plus les lois déférées censurées en totalité, jamais promulguées, à la date de la
  décision (comme dans C1).
- Taux de saisine : lois ordinaires (lois de finances et de financement de la sécurité sociale comprises)
  déférées au Conseil et examinées par lui (`c3.lois_deferees`), rapportées aux lois ordinaires ; les lois
  organiques, toujours examinées, sont comptées à part. Marge à 95 % de Wilson.
- Activité QPC : décisions QPC rendues (décisions annexes exclues), à la date de la décision.
Périodes : législature (13e à partir de 2010, jusqu'à la 17e) et année parlementaire.
"""

from collections import defaultdict

from .c1 import DEBUT, wilson

ORDINAIRE, ORGANIQUE = "ordinaire", "organique"


def resultats(lois, deferees, decisions_qpc, periodes_de):
    """`lois` : {clé: (date, nature)} avec nature « ordinaire » ou « organique » ; `deferees` : clés des
    lois déférées ; `decisions_qpc` : dates des décisions QPC ; `periodes_de(date)` : [(type, période)]."""
    comptes = defaultdict(lambda: defaultdict(int))
    for cle, (jour, nature) in lois.items():
        if jour < DEBUT:
            continue
        for p in periodes_de(jour):
            comptes[p]["lois"] += 1
            comptes[p][f"lois_{nature}s"] += 1
            if cle in deferees:
                comptes[p][f"lois_{nature}s_deferees"] += 1
    for jour in decisions_qpc:
        if jour >= DEBUT:
            for p in periodes_de(jour):
                comptes[p]["decisions_qpc"] += 1
    lignes = []
    for (ptype, periode), c in sorted(comptes.items()):
        base = {"periode_type": ptype, "periode": periode, "serie": ""}
        for v in ("lois", "lois_ordinaires", "lois_organiques", "lois_organiques_deferees", "decisions_qpc"):
            lignes.append({**base, "ventilation": v, "numerateur": c[v]})
        k, n = c["lois_ordinaires_deferees"], c["lois_ordinaires"]
        if n:
            lignes.append(
                {
                    **base,
                    "ventilation": "taux_saisine",
                    "numerateur": k,
                    "denominateur": n,
                    "bornes": wilson(k, n),
                }
            )
    return lignes


def charger() -> tuple[dict, set, list]:
    from donnees.models import DecisionCC, Loi

    from .c3 import lois_deferees

    lois = {
        str(lo.pk): (lo.date_promulgation, ORGANIQUE if lo.nature == Loi.Nature.ORGANIQUE else ORDINAIRE)
        for lo in Loi.objects.filter(date_promulgation__gte=DEBUT).exclude(
            nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE]
        )
    }
    deferees = {str(pk) for pk in lois_deferees()}
    # lois censurées en totalité, jamais promulguées : déférées, à la date de la décision (comme C1)
    for d in DecisionCC.objects.filter(
        nature="DC",
        nature_qualifiee__in=["DC03", "DC04"],
        annexe="",
        date__gte=DEBUT,
        loi__isnull=True,
        issue_principale=DecisionCC.Issue.NC_TOTALE,
    ):
        cle = f"dc:{d.numero}"
        lois[cle] = (d.date, ORGANIQUE if d.nature_qualifiee == "DC03" else ORDINAIRE)
        deferees.add(cle)
    qpc = list(
        DecisionCC.objects.filter(nature="QPC", annexe="", date__gte=DEBUT).values_list("date", flat=True)
    )
    return lois, deferees, qpc
