"""C1 : famille d'une censure au fond d'après les tables analytiques du Conseil et la table de correspondance.

Reprise en code testé de `explorations/correspondance_tables_cc.py` (règles du porteur du 08/11/2026 :
famille principale, départage, rubriques ignorées ; complétées le 11/11/2026 : « chaque famille compte »).
La table de correspondance versionnée
`donnees/referentiels/correspondance_tables_cc.csv` fait foi ; la base en garde une copie (décision du
11/11/2026).
"""

import csv
from pathlib import Path

from .tables_cc import NIVEAU_1, cle

FICHIER = Path(__file__).resolve().parent / "referentiels" / "correspondance_tables_cc.csv"
REGLES_VERSION = "2026-11-11"  # table révisée après la relecture juridique (définitions v0.6, § 8)


def charger(fichier):
    regles = []
    with open(fichier, encoding="utf-8") as fh:
        for ligne in csv.DictReader((x for x in fh if not x.startswith("#")), delimiter=";"):
            regles.append(([cle(s) for s in ligne["chemin"].split("›")], ligne["famille"].strip()))
    return regles


def debut(intitule, s):
    """L'intitulé des tables commence par celui du fichier, ou l'inverse quand les tables l'ont coupé."""
    return intitule.startswith(s) or (len(intitule) >= 20 and s.startswith(intitule))


def famille(chemin, regles):
    """Famille de la rubrique (« 1 » à « 6 », « article », « ignorée ») et précision, ou (None, 0)."""
    p = [cle(s) for s in chemin.split(" › ")]
    while p and p[0] in NIVEAU_1:
        p = p[1:]
    meilleure, score = None, (0, 0)
    for segs, fam in regles:
        if len(segs) <= len(p) and all(debut(p[i], s) for i, s in enumerate(segs)):
            sc = (len(segs), sum(map(len, segs)))
            if sc > score:
                meilleure, score = fam, sc
    return meilleure, score[0]


def principale(familles):
    """Famille principale parmi les familles des rubriques : un droit (1 à 5) l'emporte sur la famille 6."""
    droits = sorted({f for f in familles if f in "12345"})
    if len(droits) == 1:
        return droits[0], "un droit"
    if len(droits) > 1:
        return None, "plusieurs droits"
    if "6" in familles:
        return "6", "organisation"
    return None, "aucune famille"


def principale_departagee(familles, regle):
    """Famille principale et cas, avec les règles décidées par le porteur le 08/11/2026 :
    - deux droits de familles différentes : la famille de la règle de lecture (dernière norme nommée dans la
      conclusion) si elle est parmi celles des tables ; à défaut, la première dans l'ordre 1 à 5 (« départage
      par défaut ») ;
    - aucune famille dans les tables (rubriques toutes ignorées) : la famille de la règle de lecture."""
    p, cas = principale(familles)
    if cas == "plusieurs droits":
        if regle in familles:
            return regle, "plusieurs droits, départage par les règles"
        return min(f for f in familles if f in "12345"), "plusieurs droits, départage par défaut"
    if cas == "aucune famille":
        return regle, "aucune famille, règles de lecture"
    return p, cas


def classer(extrait, regle, entrees_decision, regles):
    """Famille d'une censure au fond d'après les tables (même boucle que `classer` dans l'exploration).

    `extrait` : 900 derniers caractères du raisonnement ; `regle` : famille de la règle de lecture
    (« 1 » à « 7 ») ; `entrees_decision` : entrées des tables pour la décision, au format de
    `tables_cc.entrees`. Renvoie None si la censure n'est retrouvée dans aucune entrée, sinon
    (famille principale, familles des tables, cas, rubriques non couvertes)."""
    from .tables_cc import rattacher

    tr = rattacher(extrait, entrees_decision)
    if not tr:
        return None
    fams, non_couvertes = set(), []
    for e in tr:
        fam, _ = famille(e[4], regles)
        if fam is None:
            non_couvertes.append(e[4])
        elif fam == "article":
            fams.add(regle)
        elif fam != "ignorée":
            fams.add(fam)
    p, cas = principale_departagee(fams, regle)
    return p, fams, cas, non_couvertes


def familles_comptees(principale, secondaires, origine):
    """Familles dans lesquelles une censure compte pour C1 et H (décisions du porteur du 11/11/2026,
    définitions v0.6, § 2 et § 8) :
    - classement par les tables du Conseil : la famille principale et chaque autre droit (familles 1 à 5) sous
      lequel le Conseil range la censure ; la famille 6 n'est qu'indiquée quand un droit est présent ;
    - classement provisoire par les règles de lecture (censure absente des tables, ou décision pas encore
      couverte) : la famille principale seule ; les familles secondaires lues ne sont qu'indiquées.
    `origine` : valeur de `ClassementCensure.origine` (« tables » ou « provisoire »)."""
    if origine != "tables":
        return {principale}
    return {principale} | {f for f in secondaires if 1 <= f <= 5}
