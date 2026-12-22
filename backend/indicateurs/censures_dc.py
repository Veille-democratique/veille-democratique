"""HC : censures du Conseil constitutionnel en contrôle a priori (DC) depuis 1959, section « Depuis 1959 » de
la page C1 (phase E, docs/synthese/sources.md, fiche 7 ; faits : donnees/decisions_historiques.py).

Règle écrite le 01/12/2026, avant le premier calcul (réponses du porteur du même jour) :
- **faits** : jusqu'au 18/06/2002, `DecisionHistoriqueCC` (législatures 1 à 11) ; ensuite, `DecisionCC` de
  nature DC (12e législature et suivantes). Jamais les deux pour une même décision ;
- **unité** : la décision DC sur une loi ordinaire (DC04, lois de finances et de financement de la sécurité
  sociale comprises) ou organique (DC03). Traités (DC01), règlements des assemblées (DC02) et décisions
  annexes (issue « autre » : rejet, irrecevabilité, non-lieu…) exclus ;
- **censure** : issue principale « non-conformité partielle » ou « non-conformité totale », quel qu'en soit
  le motif (fond, procédure, cavalier) : ce n'est pas la « censure au fond » de C1. Les réserves ne sont pas
  comptées (champ incomplet avant 1990, fiche 7, § 3) ;
- **périodes** : année parlementaire (octobre à septembre) de la date de la décision, et législature ;
  année parlementaire en cours et législature en cours marquées incomplètes ;
- **ventilations** : `decisions_lois_ordinaires`, `decisions_lois_organiques`, `censures_lois_ordinaires`,
  `censures_lois_organiques` ; `part_censure_ordinaires` = censures / décisions sur des lois ordinaires, avec
  marge à 95 % (Wilson) ; les lois organiques, toujours examinées, sont comptées à part ;
- **lois promulguées** (à partir de l'année parlementaire 1978-1979 et de la 6e législature, la liste du
  Sénat commençant en 1977) : `lois_ordinaires_promulguees` = lois de la liste des lois promulguées du Sénat,
  hors lois organiques, constitutionnelles et de traités (même règle de titre que `Loi.Nature.TRAITE`),
  par date de promulgation, plus les lois censurées en totalité (jamais promulguées) à la date de la
  décision ; `part_promulguees_censurees` = `censures_lois_ordinaires` / ce nombre, avec marge à 95 % ;
  **correction du 02/12/2026** (épreuve de lecture : 233 lois ordinaires en 15e législature ici, 227 dans les
  facteurs) : la liste du Sénat donne à certaines lois de traités un titre court (« Accord France-… »,
  « Convention fiscale… », « approbation de l'avenant… »), que la règle de titre laissait passer. Une loi
  connue de l'Assemblée (`Loi`, par son numéro) prend sa nature ; les autres sont aussi des lois de traités
  si leur titre commence par accord, convention, approbation, adhésion, avenant, protocole, traité ou
  ratification (`TITRE_COURT_TRAITE`). Contrôle sur les 1 317 lois connues des deux sources : aucune loi
  ordinaire écartée à tort ; 3 lois de traités sans aucun de ces titres, que seule l'Assemblée classe ;
- **ruptures** à marquer sur la page, sans les corriger : saisine par 60 députés ou 60 sénateurs (révision
  du 29/10/1974) ; question prioritaire de constitutionnalité (01/03/2010), qui ouvre un contrôle après la
  promulgation, compté dans C1 et pas ici.
"""

import datetime as dt
import re
from collections import Counter, defaultdict

from donnees.decisions_historiques import legislature as legislature_ancienne
from donnees.legislatures import a_la_date
from donnees.sessions import annee_parlementaire

from .c1 import wilson

ORDINAIRE, ORGANIQUE = "DC04", "DC03"
CENSURES = ("nc_partielle", "nc_totale")
DEBUT_PROMULGUEES = dt.date(1978, 10, 1)  # année parlementaire 1978-1979
PREMIERE_LEG_PROMULGUEES = 6
TITRE_COURT_TRAITE = re.compile(
    r"(accords?|conventions?|approbation|adhésion|avenants?|protocoles?|traités?|ratification)\b"
)
VENTILATIONS = (
    "decisions_lois_ordinaires",
    "decisions_lois_organiques",
    "censures_lois_ordinaires",
    "censures_lois_organiques",
)


def _legislatures_ouvertes():
    from donnees.models import Legislature

    return sorted((lg.date_debut, lg.numero) for lg in Legislature.objects.all())


def legislature_de(jour: dt.date, ouvertes) -> int | None:
    """Législature à une date : table des législatures (12e et suivantes), sinon les bornes historiques."""
    leg = a_la_date(((n, d) for d, n in ouvertes), jour)
    return leg if leg is not None else legislature_ancienne(jour)


def est_traite(titre: str, nature_assemblee: str | None) -> bool:
    """Loi de traité dans la liste du Sénat : nature lue à l'Assemblée si elle connaît la loi, sinon titre."""
    from donnees.transformation.outils import TITRES_TRAITE

    if nature_assemblee:
        return nature_assemblee == "traite"
    titre = re.sub(r"^(projet|proposition) de loi\s+", "", titre.lower())
    return titre.startswith(TITRES_TRAITE) or bool(TITRE_COURT_TRAITE.match(titre))


def charger() -> tuple[list[dict], list[dict]]:
    """Décisions DC sur une loi (date, législature, nature, censure, totale) et lois ordinaires promulguées
    de la liste du Sénat (date, législature)."""
    from collecte.models import Source
    from donnees.models import DecisionCC, DecisionHistoriqueCC, Loi
    from donnees.transformation.outils import _bruts

    ouvertes = _legislatures_ouvertes()
    decisions = [
        {
            "date": d.date,
            "legislature": d.legislature,
            "nature": d.nature_qualifiee,
            "censure": d.issue_principale in CENSURES,
            "totale": d.issue_principale == "nc_totale",
        }
        for d in DecisionHistoriqueCC.objects.filter(nature_qualifiee__in=[ORDINAIRE, ORGANIQUE], annexe="")
    ] + [
        {
            "date": d.date,
            "legislature": d.legislature_id,
            "nature": d.nature_qualifiee,
            "censure": d.issue_principale in CENSURES,
            "totale": d.issue_principale == "nc_totale",
        }
        for d in DecisionCC.objects.filter(
            nature="DC", nature_qualifiee__in=[ORDINAIRE, ORGANIQUE], annexe=""
        )
    ]
    natures = dict(Loi.objects.exclude(numero=None).values_list("numero", "nature"))
    promulguees = []
    for brut in _bruts(Source.SENAT_PROMULGUEES):
        c = brut.contenu
        jour = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", c.get("Date de promulgation") or "")
        type_dossier = (c.get("Type de dossier") or "").lower()
        if not jour or "organique" in type_dossier or "constitutionnelle" in type_dossier:
            continue
        if est_traite(c.get("Titre") or "", natures.get(c.get("Numéro de la loi") or "")):
            continue
        j, m, a = jour.groups()
        date = dt.date(int(a), int(m), int(j))
        promulguees.append({"date": date, "legislature": legislature_de(date, ouvertes)})
    return decisions, promulguees


def _periodes(fait):
    return [
        ("annee_parlementaire", annee_parlementaire(fait["date"])),
        ("legislature", str(fait["legislature"])),
    ]


def _avec_promulguees(ptype: str, periode: str) -> bool:
    if ptype == "annee_parlementaire":
        return periode >= annee_parlementaire(DEBUT_PROMULGUEES)
    return int(periode) >= PREMIERE_LEG_PROMULGUEES


def resultats(decisions, promulguees, aujourdhui: dt.date) -> list[dict]:
    comptes: defaultdict = defaultdict(Counter)
    for d in decisions:
        sorte = "ordinaires" if d["nature"] == ORDINAIRE else "organiques"
        cles = [f"decisions_lois_{sorte}"] + ([f"censures_lois_{sorte}"] if d["censure"] else [])
        if d["nature"] == ORDINAIRE and d["totale"]:
            cles.append("lois_ordinaires_promulguees")  # jamais promulguée : comptée à la date de la décision
        for p in _periodes(d):
            comptes[p].update(cles)
    for lo in promulguees:
        for p in _periodes(lo):
            comptes[p]["lois_ordinaires_promulguees"] += 1
    en_cours = annee_parlementaire(aujourdhui)
    derniere = str(max((d["legislature"] for d in decisions), default=0))
    lignes = []
    for (ptype, periode), c in sorted(comptes.items()):
        if not (c["decisions_lois_ordinaires"] or c["decisions_lois_organiques"]) and not _avec_promulguees(
            ptype, periode
        ):
            continue  # liste du Sénat seule, avant 1978 : rien à publier
        base = {
            "periode_type": ptype,
            "periode": periode,
            "serie": "",
            "incomplet": periode == (en_cours if ptype == "annee_parlementaire" else derniere),
        }
        for v in VENTILATIONS:
            lignes.append({**base, "ventilation": v, "numerateur": c[v], "denominateur": None})
        k, n = c["censures_lois_ordinaires"], c["decisions_lois_ordinaires"]
        if n:
            lignes.append(
                {**base, "ventilation": "part_censure_ordinaires", "numerateur": k, "denominateur": n,
                 "bornes": wilson(k, n)}
            )  # fmt: skip
        n = c["lois_ordinaires_promulguees"]
        if n and _avec_promulguees(ptype, periode):
            lignes.append(
                {**base, "ventilation": "lois_ordinaires_promulguees", "numerateur": n, "denominateur": None}
            )
            lignes.append(
                {**base, "ventilation": "part_promulguees_censurees", "numerateur": k, "denominateur": n,
                 "bornes": wilson(k, n)}
            )  # fmt: skip
    return lignes
