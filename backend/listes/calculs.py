"""Jalon 3 : indicateurs calculés depuis la base (docs/jalon3/jalon3-definitions.md, §§ 4, 7 bis et 11).

Règles publiées :
- seuls les emplois comptent ; les mises à distance sont données à côté, jamais additionnées (§ 4) ;
- L1 : premier emploi daté seulement à partir du 01/01/2018, sinon « dès le début du corpus » (§ 7 bis) ;
- L7 : comptes par législature, sans série ni L4 ;
- L8 a : par année pour la liste (emplois, taux pour un million de mots, L4, Gouvernement), par législature
  pour chaque expression ; L4 sur l'année : un groupe renommé compte comme le groupe qu'il suit, et les années
  de changement de législature sont coupées en deux (décisions du porteur du 19/11/2026) ;
- L6 : parts par année, affichées si la famille compte au moins 50 emplois dans l'année et le terme au moins
  20 emplois sur toute la période ; sinon, nombres seuls.

Jalon 5 (décision du porteur du 22/11/2026) : chaque calcul porte sur une chambre, l'Assemblée par défaut ;
les deux chambres ne sont jamais additionnées. Le Sénat n'a pas de législature : ses lignes « par
législature » n'ont qu'une ligne sans numéro, et ses pages se lisent par année.

Les résultats sont gardés en mémoire jusqu'à l'import suivant (`ImportListes`).
"""

import bisect
import collections
import datetime as dt
import hashlib
import json
import re
import threading
import unicodedata

from django.db.models import Count, Q

from donnees.models import AppartenanceGroupe, Depute, GroupePolitique, Senateur
from indicateurs.c1 import wilson
from listes import cadres
from listes import reception as regle_reception
from listes.models import (
    Chambre,
    Classement,
    Expression,
    ImportListes,
    Occurrence,
    OccurrenceExpression,
    Seance,
    VolumeMensuel,
)

AN = Chambre.AN
PARLEMENTAIRES = (Occurrence.Categorie.DEPUTE, Occurrence.Categorie.SENATEUR)
# Sénat : libellés d'un même groupe (même code dans la table libgrppol de la base des sénateurs, lue le
# 23/11/2026), ramenés au libellé le plus récent, pour qu'un groupe renommé dans l'année compte comme
# le groupe qu'il suit (même règle que les groupes de l'Assemblée).
# Un nouveau changement de nom est à ajouter ici.
SENAT_SUCCESSEURS = {
    # avant juin 2017 (débats depuis 2010, ajoutés le 06/12/2026)
    "UMP": "Les Républicains",
    "SOC": "SER",
    "SOC-EELVr": "SER",
    "CRC-SPG": "CRCE-K",
    "UCR": "UCI",
    "UDI-UC": "UCI",
    "UC": "UCI",
    "CRC": "CRCE-K",
    "CRCE": "CRCE-K",
    "SOCR": "SER",
    "INDEP": "Les Indépendants",
    "LaREM": "RDPI",
}

DEBUT_L1 = dt.date(2011, 1, 1)  # corpus depuis le 01/01/2010 (06/12/2026) ; avant : 01/01/2018
SEUIL_FAMILLE = 50
SEUIL_TERME = 20
CLASSES = ("emploi", "mise_a_distance", "hors_sujet", "indecis")

# Listes publiées : liste du registre -> (code du site, adresse, intitulé)
L7 = "I7 disqualifier les arbitres"
L8A = "I8a hors de la communauté politique"
L9 = cadres.LISTE  # « I9 cadres de la guerre et de l'exception » (définitions § 5.3, 26/11/2026)
LISTES = {
    L7: ("L7", "disqualifier-les-arbitres", "Disqualifier les arbitres"),
    L8A: ("L8 a", "hors-de-la-communaute-politique", "Placer un adversaire hors de la communauté politique"),
    L9: ("L9", "cadres-de-la-guerre-et-de-l-exception", "Cadres de la guerre et de l'exception"),
}
PREFIXE_FAMILLE = "famille "


def slug(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def nom_famille(liste: str) -> str:
    return liste.removeprefix(PREFIXE_FAMILLE)


_CACHE: dict = {}  # (numéro d'import, clé) -> valeur
_VERROU = threading.Lock()


def _memo(cle, calcul):
    """Mémo par processus des calculs lents des listes, rangé avec le numéro de l'import sur lequel chaque
    valeur a été calculée (audit de qualité du 14/12/2026, B1). Le numéro est lu avant le calcul : une valeur
    commencée avant un import est rangée sous l'ancien numéro et n'est jamais servie pour le nouveau, même si
    un autre fil a vu le nouvel import entre-temps. Le calcul se fait hors du verrou (gunicorn gthread) : au
    pire, deux fils font le même calcul."""
    dernier = ImportListes.objects.order_by("-date").values_list("pk", flat=True).first()
    with _VERROU:
        valeur = _CACHE.get((dernier, cle))
    if valeur is None:
        valeur = calcul()
        with _VERROU:
            # valeurs des imports précédents (numéros croissants) ; jamais celles d'un import plus récent,
            # rangées par un autre fil pendant ce calcul
            for ancienne in [k for k in _CACHE if (k[0] or 0) < (dernier or 0)]:
                del _CACHE[ancienne]
            _CACHE[(dernier, cle)] = valeur
    return valeur


def dernier_import():
    return ImportListes.objects.order_by("-date").first()


# ---------- lignes de calcul ----------


def _lignes(liste=None, expression=None, chambre=AN):
    """Une ligne par (occurrence, expression active) : une occurrence compte une fois dans chaque liste."""
    q = OccurrenceExpression.objects.filter(
        expression__statut=Expression.Statut.ACTIVE, occurrence__seance__chambre=chambre
    )
    if liste:
        q = q.filter(expression__liste=liste)
    if expression:
        q = q.filter(expression__expression=expression)
    return list(
        q.values(
            "expression__liste",
            "expression__expression",
            "occurrence_id",
            "occurrence__seance_id",
            "occurrence__seance__jour",
            "occurrence__seance__legislature_id",
            "occurrence__categorie",
            "occurrence__groupe_id",
            "occurrence__groupe_sigle",
            "occurrence__interruption",
            "occurrence__classement__classe",
        )
    )


def _comptes(lignes):
    c = collections.Counter(x["occurrence__classement__classe"] for x in lignes)
    emplois = [x for x in lignes if x["occurrence__classement__classe"] == "emploi"]
    return {
        **{k: c[k] for k in CLASSES},
        "interruptions": sum(x["occurrence__interruption"] for x in emplois),
        "gouvernement": sum(x["occurrence__categorie"] == Occurrence.Categorie.GOUVERNEMENT for x in emplois),
        # Séances distinctes où la liste ou le terme est employé (étape 2 c du plan du 25/11/2026) : dix
        # emplois dans un même débat ne pèsent pas comme dix emplois dans dix séances
        "seances": len({x["occurrence__seance_id"] for x in emplois}),
    }


def _fiches():
    """{uid AN ou matricule du Sénat : adresse de la fiche du parlementaire sur le site de sa chambre},
    lue par la collecte (AMO30, listes des sénateurs de senat.fr ; 27/11/2026)."""

    def calcul():
        return {
            **dict(Depute.objects.exclude(url_source="").values_list("uid", "url_source")),
            **dict(Senateur.objects.exclude(url_source="").values_list("matricule", "url_source")),
        }

    return _memo("fiches", calcul)


def fiche(o: Occurrence) -> str:
    """Fiche officielle de l'orateur s'il est député ou sénateur, sinon chaîne vide."""
    return _fiches().get(o.acteur, "") if o.acteur and o.categorie in PARLEMENTAIRES else ""


def extrait(o: Occurrence) -> dict:
    s = o.seance
    return {
        "uid": o.uid,
        "chambre": s.chambre,
        "jour": s.jour,
        "legislature": s.legislature_id,
        "url": s.url_compte_rendu,
        "forme": o.forme,
        "extrait": o.extrait,
        "debut": o.debut,
        "fin": o.fin,
        "categorie": o.categorie,
        "orateur": o.orateur,
        "qualite": o.qualite if o.categorie not in PARLEMENTAIRES else "",
        "groupe": o.groupe_sigle if o.categorie in PARLEMENTAIRES else "",
        "fiche": fiche(o),
        "interruption": o.interruption,
        "classe": o.classement.classe,
        "justification": o.classement.justification,
        "corrige": o.classement.corrige,
        "motif_correction": o.classement.motif_correction,
    }


CATEGORIES_ORATEUR = ("deputes", "interruptions", "gouvernement", "autres")


def occurrences(
    expression=None,
    liste=None,
    classe=None,
    legislature=None,
    orateur_=None,
    annee=None,
    categorie=None,
    chambre=AN,
):
    """Extraits filtrés ; `orateur_` : « gouvernement » (membres du Gouvernement) ou « interruptions »,
    comme les colonnes « dont » des tableaux ; `annee` : année de la séance ; `categorie` : catégorie
    exclusive d'orateur des graphiques (`orateur()`), pour qu'un segment cliqué mène exactement aux extraits
    qu'il compte (relecture du porteur du 21/11/2026)."""
    q = Occurrence.objects.select_related("seance", "classement").filter(
        expressions__statut=Expression.Statut.ACTIVE, seance__chambre=chambre
    )
    if legislature:
        q = q.filter(seance__legislature_id=legislature)
    if annee:
        q = q.filter(seance__jour__year=annee)
    if orateur_ == "gouvernement":
        q = q.filter(categorie=Occurrence.Categorie.GOUVERNEMENT)
    elif orateur_ == "interruptions":
        q = q.filter(interruption=True)
    if categorie == "interruptions":
        q = q.filter(interruption=True)
    elif categorie == "deputes":  # parlementaires : députés, ou sénateurs au Sénat
        q = q.filter(interruption=False, categorie__in=PARLEMENTAIRES)
    elif categorie == "gouvernement":
        q = q.filter(interruption=False, categorie=Occurrence.Categorie.GOUVERNEMENT)
    elif categorie == "autres":
        q = q.filter(interruption=False).exclude(
            categorie__in=[*PARLEMENTAIRES, Occurrence.Categorie.GOUVERNEMENT]
        )
    if expression:
        q = q.filter(expressions__expression=expression)
    if liste:
        q = q.filter(expressions__liste=liste)
    if classe:
        q = q.filter(classement__classe=classe)
    return q.distinct().order_by("seance__jour", "uid")


def _premier(expression, gouvernement=False, chambre=AN):
    q = occurrences(expression=expression, classe=Classement.Classe.EMPLOI, chambre=chambre)
    if gouvernement:
        q = q.filter(categorie=Occurrence.Categorie.GOUVERNEMENT)
    o = q.first()
    if o is None:
        return None
    if o.seance.jour < DEBUT_L1:
        return {"date_donnee": False}  # « dès le début du corpus » : ni date ni orateur (§ 7 bis)
    return {"date_donnee": True, **extrait(o)}


def orateur(interruption, categorie):
    """Catégorie exclusive d'orateur d'un emploi (graphiques, relecture du 20/11/2026) : les interruptions
    d'abord, puis députés, membres du Gouvernement et autres orateurs ; la somme fait le total."""
    if interruption:
        return "interruptions"
    return {
        Occurrence.Categorie.DEPUTE: "deputes",
        Occurrence.Categorie.SENATEUR: "deputes",  # parlementaires de la chambre
        Occurrence.Categorie.GOUVERNEMENT: "gouvernement",
    }.get(categorie, "autres")


def _orateurs(lignes):
    c = collections.Counter(
        orateur(x["occurrence__interruption"], x["occurrence__categorie"])
        for x in lignes
        if x["occurrence__classement__classe"] == "emploi"
    )
    return {k: c[k] for k in ("deputes", "interruptions", "gouvernement", "autres")}


def _par_legislature(lignes):
    legs = sorted({x["occurrence__seance__legislature_id"] for x in lignes})
    res = []
    for leg in legs:
        sel = [x for x in lignes if x["occurrence__seance__legislature_id"] == leg]
        res.append({"legislature": leg, **_comptes(sel), "orateurs": _orateurs(sel)})
    return res


def cle_fr(texte):
    """Clé de tri alphabétique français : « étrangers » entre « dictature » et « insécurité », pas après « z »
    (relecture du registre du 21/11/2026 : même ordre des familles sur toutes les pages)."""
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().casefold()


def _par_annee_legislature(lignes):
    """Comptes par année et législature (deux lignes les années de changement), orateurs compris."""
    cles = sorted(
        {(x["occurrence__seance__jour"].year, x["occurrence__seance__legislature_id"]) for x in lignes}
    )
    res = []
    for annee, leg in cles:
        sel = [
            x
            for x in lignes
            if x["occurrence__seance__jour"].year == annee and x["occurrence__seance__legislature_id"] == leg
        ]
        res.append({"annee": annee, "legislature": leg, **_comptes(sel), "orateurs": _orateurs(sel)})
    return res


def _expressions_de(liste, chambre=AN):
    lignes = _lignes(liste=liste, chambre=chambre)
    res = []
    for e in Expression.objects.filter(liste=liste, statut=Expression.Statut.ACTIVE).order_by("expression"):
        sel = [x for x in lignes if x["expression__expression"] == e.expression]
        res.append(
            {
                "expression": e.expression,
                "slug": slug(e.expression),
                "variantes": e.variantes,
                **_comptes(sel),
                "par_legislature": _par_legislature(sel),
                "premier_emploi": _premier(e.expression, chambre=chambre),
                "premier_emploi_gouvernement": _premier(e.expression, gouvernement=True, chambre=chambre),
            }
        )
    return lignes, res


# ---------- L4 sur l'année : suite d'un groupe renommé ----------


def racines_groupes():
    """{id de groupe : id du premier groupe de sa suite} ; un groupe qui commence, dans la même législature,
    le lendemain de la fin d'un autre en est la suite (LC → UDI-AGIR, MODEM → DEM, AD → UDR → UDDPLR…)."""
    groupes = list(GroupePolitique.objects.exclude(libelle_abrege="NI"))
    fin = {(g.legislature_id, g.date_fin): g for g in groupes if g.date_fin}
    pere = {}
    for g in groupes:
        if g.date_debut:
            p = fin.get((g.legislature_id, g.date_debut - dt.timedelta(days=1)))
            if p is not None and p.pk != g.pk:
                pere[g.pk] = p.pk
    res = {}
    for g in groupes:
        r = g.pk
        while r in pere:
            r = pere[r]
        res[g.pk] = r
    return res


def _volumes_annuels(chambre=AN):
    """{(année, législature) : {mots, amendement, commission, article}} ; Sénat : législature None."""
    res = collections.defaultdict(collections.Counter)
    for v in VolumeMensuel.objects.filter(chambre=chambre):
        c = res[(v.mois.year, v.legislature_id)]
        for k in ("mots", "amendement", "commission", "article"):
            c[k] += getattr(v, k)
    return res


def _par_million(n, mots):
    return round(n / mots * 1_000_000, 2) if mots else None


def serie_annuelle(lignes, chambre=AN):
    """Une ligne par année et par législature : les années de changement de législature ont deux lignes.
    Sénat : une ligne par année ; groupes comptés par leur code (pas de suite de groupes renommés)."""
    volumes = _volumes_annuels(chambre)
    racines = racines_groupes()
    res = []
    for (annee, leg), v in sorted(volumes.items()):
        sel = [
            x
            for x in lignes
            if x["occurrence__seance__jour"].year == annee and x["occurrence__seance__legislature_id"] == leg
        ]
        emplois = [x for x in sel if x["occurrence__classement__classe"] == "emploi"]
        if chambre == AN:
            groupes = {
                racines.get(x["occurrence__groupe_id"], x["occurrence__groupe_id"])
                for x in emplois
                if x["occurrence__categorie"] == Occurrence.Categorie.DEPUTE and x["occurrence__groupe_id"]
            }
        else:
            groupes = {
                SENAT_SUCCESSEURS.get(x["occurrence__groupe_sigle"], x["occurrence__groupe_sigle"])
                for x in emplois
                if x["occurrence__categorie"] == Occurrence.Categorie.SENATEUR
                and x["occurrence__groupe_sigle"] not in ("", "NI", "AUCUN", "Aucun")
            }
        c = _comptes(sel)
        res.append(
            {
                "annee": annee,
                "legislature": leg,
                "mots": v["mots"],
                **c,
                "emplois_par_million": _par_million(c["emploi"], v["mots"]),
                "mises_a_distance_par_million": _par_million(c["mise_a_distance"], v["mots"]),
                "groupes": len(groupes),
            }
        )
    return res


# ---------- emplois par groupe, rapportés aux sièges (refonte de l'analyse, 04/12/2026) ----------


def _sieges_moyens(chambre=AN):
    """{(législature, racine du groupe) : sièges moyens les jours de séance de la législature}. Un député
    compte dans le groupe auquel il appartient ce jour-là ; un groupe renommé compte avec le groupe qu'il
    suit."""
    jours = collections.defaultdict(set)
    for leg, jour in Seance.objects.filter(chambre=chambre).values_list("legislature_id", "jour"):
        if leg:
            jours[leg].add(jour)
    jours = {leg: sorted(j) for leg, j in jours.items()}
    racines = racines_groupes()
    somme = collections.Counter()
    for gid, leg, debut, fin in AppartenanceGroupe.objects.exclude(groupe__libelle_abrege="NI").values_list(
        "groupe_id", "groupe__legislature_id", "date_debut", "date_fin"
    ):
        j = jours.get(leg)
        if not j or debut is None:
            continue
        a = bisect.bisect_left(j, debut)
        b = bisect.bisect_right(j, fin) if fin else len(j)
        if b > a:
            somme[(leg, racines.get(gid, gid))] += b - a
    return {k: v / len(jours[k[0]]) for k, v in somme.items()}


def par_groupe(liste, chambre=AN):
    """Emplois d'une liste par groupe politique et par législature, avec les sièges moyens du groupe et les
    emplois pour 100 sièges (décision du porteur du 04/12/2026 : les groupes sont nommés, la règle M16 est
    levée). Assemblée seulement ; députés seulement (Gouvernement compté à part) ; non-inscrits à part."""
    if chambre != AN:
        return None

    def calcul():
        racines = racines_groupes()
        groupes = GroupePolitique.objects.in_bulk()
        suites = collections.defaultdict(list)
        for gid, r in racines.items():
            suites[r].append(groupes[gid])
        sieges = _sieges_moyens(chambre)
        emplois = collections.Counter()
        for x in _lignes(liste, chambre=chambre):
            if (
                x["occurrence__classement__classe"] == "emploi"
                and x["occurrence__categorie"] == Occurrence.Categorie.DEPUTE
                and x["occurrence__groupe_id"]
            ):
                r = racines.get(x["occurrence__groupe_id"], x["occurrence__groupe_id"])
                emplois[(x["occurrence__seance__legislature_id"], r)] += 1
        res = []
        for (leg, r), n_sieges in sorted(sieges.items()):
            if n_sieges < 1:
                continue
            suite = sorted(suites[r], key=lambda g: g.date_debut or dt.date.min)
            n = emplois.get((leg, r), 0)
            res.append(
                {
                    "legislature": leg,
                    "groupe": " → ".join(g.libelle_abrege or g.libelle for g in suite),
                    "libelle": suite[-1].libelle,
                    "couleur": suite[-1].couleur,
                    "emplois": n,
                    "sieges_moyens": round(n_sieges, 1),
                    "pour_100_sieges": round(100 * n / n_sieges, 1),
                }
            )
        res.sort(key=lambda x: (x["legislature"], -x["pour_100_sieges"], x["groupe"]))
        return res

    return _memo(f"par-groupe-{liste}-{chambre}", calcul)


# ---------- résultats publiés ----------


def temoins(chambre=AN):
    """Mots témoins (§ 4) pour un million de mots, par année et législature."""

    def calcul():
        return [
            {
                "annee": a,
                "legislature": leg,
                "mots": v["mots"],
                **{k: _par_million(v[k], v["mots"]) for k in ("amendement", "commission", "article")},
            }
            for (a, leg), v in sorted(_volumes_annuels(chambre).items())
        ]

    return _memo(f"temoins-{chambre}", calcul)


def resume(chambre=AN):
    def calcul():
        lignes = _lignes(chambre=chambre)
        par_liste = collections.defaultdict(list)
        for x in lignes:
            par_liste[x["expression__liste"]].append(x)
        res = []
        for liste, sel in sorted(par_liste.items(), key=lambda x: cle_fr(x[0])):
            code, adresse, intitule = LISTES.get(liste, ("L6", "familles", nom_famille(liste)))
            res.append(
                {
                    "liste": liste,
                    "code": code,
                    "adresse": adresse,
                    "intitule": intitule,
                    "famille": liste.startswith(PREFIXE_FAMILLE),
                    "expressions": len({x["expression__expression"] for x in sel}),
                    **_comptes(sel),
                }
            )
        return res

    return _memo(f"resume-{chambre}", calcul)


def l7(chambre=AN):
    """L7 : comptes par législature (Sénat : par année) et par expression. Les extraits sont sur la page
    d'extraits de la liste (`extraits_liste`, audit des pages Débats, 27/11/2026)."""

    def calcul():
        lignes, exprs = _expressions_de(L7, chambre)
        return {
            **_comptes(lignes),
            "par_legislature": _par_legislature(lignes),
            "par_annee_orateurs": _par_annee_legislature(lignes),
            "par_groupe": par_groupe(L7, chambre),
            "expressions": exprs,
        }

    return _memo(f"l7-{chambre}", calcul)


def liste_par_adresse(adresse):
    """Liste publiée (L7, L8 a, L9) de l'adresse de sa page, ou None."""
    return next((k for k, v in LISTES.items() if v[1] == adresse), None)


def extraits_liste(liste, expression=None, **filtres):
    """Extraits d'une liste publiée (page d'extraits, niveau 2 B de l'audit des pages Débats, 27/11/2026) :
    filtres d'`occurrences`, plus `expression` (texte)."""
    return occurrences(liste=liste, expression=expression, **filtres).prefetch_related("expressions")


def extrait_de_liste(o, liste):
    """Extrait, avec les adresses de ses expressions de la liste (filtre par expression)."""
    return {
        **extrait(o),
        "expressions": sorted(
            slug(e.expression)
            for e in o.expressions.all()
            if e.liste == liste and e.statut == Expression.Statut.ACTIVE
        ),
    }


def l8a(chambre=AN):
    def calcul():
        lignes, exprs = _expressions_de(L8A, chambre)
        return {
            **_comptes(lignes),
            "par_legislature": _par_legislature(lignes),
            "par_annee": serie_annuelle(lignes, chambre),
            # Graphique commun aux pages des listes (classes, puis législatures, puis années) : comptes par
            # année et législature, orateurs compris (demande du porteur du 21/11/2026, qui revient sur « L8 a
            # par législature seulement » du 20/11)
            "par_annee_orateurs": _par_annee_legislature(lignes),
            "par_groupe": par_groupe(L8A, chambre),
            "expressions": exprs,
        }

    return _memo(f"l8a-{chambre}", calcul)


def l9(chambre=AN):
    """L9, cadres de la guerre et de l'exception : comme L8 a, plus les domaines auxquels les cadres sont
    appliqués (définitions § 5.3) : domaines distincts par année, premier emploi de chaque domaine, et par le
    Gouvernement."""

    def calcul():
        lignes, exprs = _expressions_de(L9, chambre)
        return {
            **_comptes(lignes),
            "par_legislature": _par_legislature(lignes),
            "par_annee": serie_annuelle(lignes, chambre),
            "par_annee_orateurs": _par_annee_legislature(lignes),
            "par_groupe": par_groupe(L9, chambre),
            "expressions": exprs,
            **_domaines(chambre),
        }

    return _memo(f"l9-{chambre}", calcul)


def _premier_leger(o):
    """Premier emploi d'un domaine : date, orateur et lien vers le compte rendu (pas l'extrait entier)."""
    if o is None:
        return None
    if o.seance.jour < DEBUT_L1:
        return {"date_donnee": False}
    return {
        "date_donnee": True,
        "jour": o.seance.jour,
        "url": o.seance.url_compte_rendu,
        "categorie": o.categorie,
        "orateur": o.orateur,
        "qualite": o.qualite if o.categorie not in PARLEMENTAIRES else "",
        "groupe": o.groupe_sigle if o.categorie in PARLEMENTAIRES else "",
        "fiche": fiche(o),
    }


def _domaines(chambre=AN):
    """Domaines des emplois des cadres à case libre (règle de `cadres.domaine`), du plus ancien au plus
    récent."""
    par_domaine, par_annee = {}, collections.defaultdict(set)
    q = occurrences(liste=L9, classe=Classement.Classe.EMPLOI, chambre=chambre)
    q = q.prefetch_related("expressions")
    for o in q:
        expr = next(e.expression for e in o.expressions.all() if e.liste == L9)
        d = cadres.domaine(expr, o.forme)
        if d is None:
            continue
        x = par_domaine.setdefault(
            d, {"domaine": d, "cadres": [], "emplois": 0, "premier": o, "gouvernement": None}
        )
        x["emplois"] += 1
        if expr not in x["cadres"]:
            x["cadres"].append(expr)
        if x["gouvernement"] is None and o.categorie == Occurrence.Categorie.GOUVERNEMENT:
            x["gouvernement"] = o
        par_annee[o.seance.jour.year].add(d)
    premiers = collections.Counter(x["premier"].seance.jour.year for x in par_domaine.values())
    return {
        "domaines_par_annee": [
            {"annee": a, "domaines": len(par_annee[a]), "nouveaux": premiers[a]} for a in sorted(par_annee)
        ],
        "domaines": [
            {
                **x,
                "cadres": sorted(x["cadres"]),
                "premier": _premier_leger(x["premier"]),
                "gouvernement": _premier_leger(x["gouvernement"]),
            }
            for x in sorted(par_domaine.values(), key=lambda x: (x["premier"].seance.jour, x["premier"].uid))
        ],
    }


def familles(chambre=AN):
    def calcul():
        res = []
        listes = (
            Expression.objects.filter(liste__startswith=PREFIXE_FAMILLE, statut=Expression.Statut.ACTIVE)
            .values_list("liste", flat=True)
            .distinct()
        )
        annees = sorted(
            {x.year for x in VolumeMensuel.objects.filter(chambre=chambre).values_list("mois", flat=True)}
        )
        # Mots prononcés par année, toutes législatures (relecture du porteur du 20/11/2026 : emplois de
        # chaque terme pour un million de mots, indépendamment de la part dans la famille)
        mots = collections.Counter()
        for (a, _leg), v in _volumes_annuels(chambre).items():
            mots[a] += v["mots"]
        for liste in sorted(set(listes), key=cle_fr):
            lignes = _lignes(liste=liste, chambre=chambre)
            emplois = [x for x in lignes if x["occurrence__classement__classe"] == "emploi"]
            tot_an = collections.Counter(x["occurrence__seance__jour"].year for x in emplois)
            termes = []
            for e in Expression.objects.filter(liste=liste, statut=Expression.Statut.ACTIVE):
                sel = [x for x in lignes if x["expression__expression"] == e.expression]
                emp = collections.Counter(
                    x["occurrence__seance__jour"].year
                    for x in sel
                    if x["occurrence__classement__classe"] == "emploi"
                )
                c = _comptes(sel)
                avec_part = c["emploi"] >= SEUIL_TERME
                termes.append(
                    {
                        "expression": e.expression,
                        "slug": slug(e.expression),
                        **c,
                        "par_annee": [
                            {
                                "annee": a,
                                "emploi": emp[a],
                                "par_million": _par_million(emp[a], mots[a]),
                                "part": round(emp[a] / tot_an[a] * 100, 1)
                                if avec_part and tot_an[a] >= SEUIL_FAMILLE
                                else None,
                            }
                            for a in annees
                        ],
                    }
                )
            termes.sort(key=lambda t: (-t["emploi"], t["expression"]))
            res.append(
                {
                    "liste": liste,
                    "famille": nom_famille(liste),
                    "slug": slug(nom_famille(liste)),
                    **_comptes(lignes),
                    "par_annee": [
                        {
                            "annee": a,
                            "emploi": tot_an[a],
                            "mots": mots[a],
                            "par_million": _par_million(tot_an[a], mots[a]),
                        }
                        for a in annees
                    ],
                    "termes": termes,
                }
            )
        return res

    return _memo(f"familles-{chambre}", calcul)


SEUIL_RECEPTION = 50


def _reactions():
    """{occurrence : (applaudissements, protestations ou exclamations)} pour les emplois de l'Assemblée."""
    q = Occurrence.objects.filter(seance__chambre=AN, classement__classe=Classement.Classe.EMPLOI)
    return {pk: regle_reception.reaction(t, fin) for pk, t, fin in q.values_list("pk", "extrait", "fin")}


def reception(chambre=AN):
    """Réception en séance (docs/jalon5/reception-en-seance.md) : part des emplois suivis
    d'applaudissements, puis de protestations ou exclamations, rapportée au taux de base de la législature ;
    indice seulement si la liste compte au moins 50 emplois dans la législature. Assemblée seulement
    (format du Sénat à examiner)."""
    if chambre != AN:
        return None

    def calcul():
        imp = dernier_import()
        base = (imp.reception if imp else {}).get("par_legislature", {})
        reactions = _reactions()
        par_liste = collections.defaultdict(lambda: collections.defaultdict(set))
        for x in _lignes(chambre=AN):
            if x["occurrence__classement__classe"] == "emploi":
                leg = x["occurrence__seance__legislature_id"]
                par_liste[x["expression__liste"]][leg].add(x["occurrence_id"])

        def indice(n, emplois, b, cle):
            if emplois < SEUIL_RECEPTION or not b or not b[cle]:
                return None
            return round(n / emplois / (b[cle] / b["mots_tires"]), 1)

        def marge(n, emplois, b, cle):
            """Marge à 95 % de l'indice : bornes de Wilson de la part, divisées par le taux de base."""
            if indice(n, emplois, b, cle) is None:
                return None
            taux = b[cle] / b["mots_tires"]
            return [round(x / taux, 1) for x in wilson(n, emplois)]

        listes = []
        for liste in sorted(
            par_liste, key=lambda x: (x not in LISTES, list(LISTES).index(x) if x in LISTES else 0, cle_fr(x))
        ):
            code, adresse, intitule = LISTES.get(liste, ("L6", "familles", nom_famille(liste)))
            lignes = []
            for leg, occs in sorted(par_liste[liste].items()):
                b = base.get(str(leg))
                a = sum(reactions.get(o, (False, False))[0] for o in occs)
                p = sum(reactions.get(o, (False, False))[1] for o in occs)
                lignes.append(
                    {
                        "legislature": leg,
                        "emplois": len(occs),
                        "applaudissements": a,
                        "protestations": p,
                        "indice_applaudissements": indice(a, len(occs), b, "applaudissements"),
                        "indice_protestations": indice(p, len(occs), b, "protestations"),
                        "marge_applaudissements": marge(a, len(occs), b, "applaudissements"),
                        "marge_protestations": marge(p, len(occs), b, "protestations"),
                    }
                )
            listes.append(
                {
                    "liste": liste,
                    "code": code,
                    "adresse": adresse,
                    "intitule": intitule,
                    "famille": liste.startswith(PREFIXE_FAMILLE),
                    "slug": slug(nom_famille(liste)),
                    "par_legislature": lignes,
                }
            )
        return {
            "seuil": SEUIL_RECEPTION,
            "graine": (imp.reception if imp else {}).get("graine"),
            "base": [
                {
                    "legislature": int(leg),
                    **b,
                    "taux_applaudissements": round(100 * b["applaudissements"] / b["mots_tires"], 2),
                    "taux_protestations": round(100 * b["protestations"] / b["mots_tires"], 2),
                }
                for leg, b in sorted(base.items())
            ],
            "listes": listes,
        }

    return _memo("reception", calcul)


REACTIONS = ("applaudissements", "protestations")  # ordre de regle_reception.reaction()


def extraits_reception(liste, legislature, reaction):
    """Emplois d'une liste à l'Assemblée dans une législature suivis de la réaction demandée, du plus
    ancien au plus récent, avec la position de la note de réaction lue (`reaction` : [début, fin] dans
    l'extrait) : chaque nombre de la page Réception en séance mène aux extraits qu'il compte."""
    k = REACTIONS.index(reaction)
    return [
        {**extrait(o), "reaction": regle_reception.didascalie(o.extrait, o.fin)}
        for o in occurrences(liste=liste, classe=Classement.Classe.EMPLOI, legislature=legislature)
        if regle_reception.reaction(o.extrait, o.fin)[k]
    ]


def expression(s: str, chambre=AN):
    """Fiche d'une expression active (toutes ses listes), sans les extraits (paginés à part)."""
    fiches = [
        e for e in Expression.objects.filter(statut=Expression.Statut.ACTIVE) if slug(e.expression) == s
    ]
    if not fiches:
        return None
    texte = fiches[0].expression
    lignes = _lignes(expression=texte, chambre=chambre)
    # une occurrence n'est comptée qu'une fois, même si l'expression est dans deux listes
    uniques = list({x["occurrence_id"]: x for x in lignes}.values())
    return {
        "expression": texte,
        "slug": s,
        "listes": [
            {
                "liste": e.liste,
                "code": LISTES.get(e.liste, ("L6",))[0],
                "adresse": LISTES.get(e.liste, ("", f"familles/{slug(nom_famille(e.liste))}"))[1],
                "intitule": LISTES.get(e.liste, ("", "", nom_famille(e.liste)))[2],
                "variantes": e.variantes,
                "voie": e.voie,
                "motif": e.motif,
                "inscription": e.inscription,
                "retrospective": e.retrospective,
                "limites": e.limites,
            }
            for e in fiches
        ],
        **_comptes(uniques),
        "par_legislature": _par_legislature(uniques),
        # Par année pour les seuls termes de L6, dont la définition donne les emplois par année ; les pages
        # d'expression de L7 et L8 a restent par législature, faute de volume (décision du porteur du
        # 20/11/2026 ; la page de la liste L8 a entière a un niveau par année depuis le 21/11)
        # Sénat : toujours par année (pas de législature)
        "par_annee": _par_annee_legislature(uniques)
        if chambre != AN or any(e.liste.startswith(PREFIXE_FAMILLE) for e in fiches)
        else None,
        "premier_emploi": _premier(texte, chambre=chambre),
        "premier_emploi_gouvernement": _premier(texte, gouvernement=True, chambre=chambre),
    }


def frise(s: str):
    """Frise d'une expression active (demande du porteur du 06/12/2026, docs/jalon5/etude-frise-et-2010.md) :
    emplois par année dans chaque chambre, jamais additionnés, et repères datés : premier emploi relevé à
    l'Assemblée, au Sénat, premier emploi par un membre du Gouvernement dans chaque chambre,
    premier texte du Journal officiel dont le titre emploie l'expression (titres publiés seulement)."""
    from donnees.models import TitreJournalOfficiel

    texte = next(
        (
            e.expression
            for e in Expression.objects.filter(statut=Expression.Statut.ACTIVE)
            if slug(e.expression) == s
        ),
        None,
    )
    if texte is None:
        return None

    def par_annee(chambre):
        q = (
            occurrences(expression=texte, classe=Classement.Classe.EMPLOI, chambre=chambre)
            .order_by()
            .values_list("seance__jour__year")
            .annotate(n=Count("id", distinct=True))
        )
        return dict(q)

    an, senat = par_annee(AN), par_annee(Chambre.SENAT)
    annees = [
        {"annee": a, "assemblee": an.get(a, 0), "senat": senat.get(a, 0)}
        for a in range(min(_jours_corpus()).year, max(_jours_corpus()).year + 1)
    ]

    def leger(chambre, gouvernement=False):
        p = _premier(texte, gouvernement=gouvernement, chambre=chambre)
        if not p or not p["date_donnee"]:
            return p
        return {
            k: p[k]
            for k in (
                "date_donnee",
                "chambre",
                "jour",
                "url",
                "categorie",
                "orateur",
                "qualite",
                "groupe",
                "fiche",
            )
        }

    titres = [
        t
        for t in TitreJournalOfficiel.objects.filter(publie=True).order_by(
            "date_publication", "identifiant_source"
        )
        if any(m["expression"] == texte for m in t.mots)
    ]
    jo = titres[0] if titres else None
    return {
        "expression": texte,
        "annees": annees,
        "premier_emploi_assemblee": leger(AN),
        "premier_emploi_senat": leger(Chambre.SENAT),
        # Le Gouvernement s'exprime dans les deux chambres : un repère par chambre (porteur, 06/12/2026)
        "premier_emploi_gouvernement_assemblee": leger(AN, True),
        "premier_emploi_gouvernement_senat": leger(Chambre.SENAT, True),
        "premier_titre_jo": {
            "date_publication": jo.date_publication,
            "titre": jo.titre,
            "url": jo.url_source,
            "nature": jo.nature,
        }
        if jo
        else None,
        "titres_jo": len(titres),
    }


def _jours_corpus():
    """Premier et dernier jour de séance lus, toutes chambres : bornes de l'axe des années de la frise."""

    def calcul():
        from django.db.models import Max, Min

        b = Seance.objects.aggregate(debut=Min("jour"), fin=Max("jour"))
        return (b["debut"], b["fin"])

    return _memo("jours-corpus", calcul)


def registre():
    def calcul():
        actives = {
            e["expression"]
            for e in Expression.objects.filter(statut=Expression.Statut.ACTIVE).values("expression")
        }

        def emplois(chambre):
            return dict(
                OccurrenceExpression.objects.filter(occurrence__seance__chambre=chambre)
                .values_list("expression_id")
                .annotate(n=Count("occurrence", filter=Q(occurrence__classement__classe="emploi")))
            )

        n, n_senat = emplois(AN), emplois(Chambre.SENAT)
        return [
            {
                "liste": e.liste,
                "expression": e.expression,
                "slug": slug(e.expression) if e.expression in actives else None,
                "variantes": e.variantes,
                "motif": e.motif,
                "voie": e.voie,
                "inscription": e.inscription,
                "retrospective": e.retrospective,
                "statut": e.statut,
                "date_retrait": e.date_retrait,
                "raison_retrait": e.raison_retrait,
                "limites": e.limites,
                "entree": e.entree,
                "emplois": n.get(e.pk, 0) if e.statut == Expression.Statut.ACTIVE else None,
                "emplois_senat": n_senat.get(e.pk, 0) if e.statut == Expression.Statut.ACTIVE else None,
            }
            for e in Expression.objects.order_by("liste", "expression")
        ]

    return _memo("registre", calcul)


def empreinte_registre(r):
    """Empreinte du contenu du registre (règles, ouverture, fiches), hors historique : la dernière entrée
    de l'historique la porte, et un test échoue si le registre change sans nouvelle entrée (épreuve D1,
    21/11/2026)."""
    contenu = {k: r[k] for k in ("regles", "ouverture", "fiches")}
    texte = json.dumps(contenu, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texte.encode()).hexdigest()[:16]


def historique_registre(r, entrees_listes=()):
    """Historique daté du registre, du plus récent au plus ancien : inscriptions et retraits lus dans les
    fiches (groupés par date et par liste), autres changements lus dans l'historique du fichier. Le dépôt
    étant privé, c'est ce qui permet au lecteur de vérifier « désigné avant d'être compté » (épreuve D1,
    décision du 21/11). `entrees_listes` : (jour, liste, expression) des mots de la liste d'attente entrés
    dans leur liste (`entrees_attente`)."""
    entrees = [
        {"date": h["date"], "type": "autre", "liste": "", "texte": h["changement"], "expressions": []}
        for h in r.get("historique", [])
    ]
    groupes = collections.defaultdict(list)
    for f in r["fiches"]:
        groupes[(f["inscription"], "inscription", f["liste"], "")].append(f["expression"])
        if f.get("retrait"):
            groupes[(f["retrait"]["date"], "retrait", f["liste"], f["retrait"]["raison"])].append(
                f["expression"]
            )
    # Liste d'attente : entrée d'un mot dans sa liste à son premier emploi (calculée à l'import, hors fichier)
    for jour, liste, expression in entrees_listes:
        groupes[(jour.isoformat(), "entree", liste, "premier emploi en séance")].append(expression)
    for (date, type_, liste, raison), exprs in groupes.items():
        entrees.append(
            {
                "date": date,
                "type": type_,
                "liste": liste,
                "texte": raison,
                "expressions": sorted(exprs, key=cle_fr),
            }
        )
    # Du plus récent au plus ancien ; dans une journée : autres changements, retraits, entrées, inscriptions
    rang = {"autre": 0, "retrait": 1, "entree": 2, "inscription": 3}
    entrees.sort(key=lambda e: (rang[e["type"]], cle_fr(e["liste"])))
    return sorted(entrees, key=lambda e: e["date"], reverse=True)


def entrees_attente():
    return list(Expression.objects.filter(entree__isnull=False).values_list("entree", "liste", "expression"))


def relecture(dossier, chambre=AN):
    """Relecture continue (épreuve D3, décision du porteur du 21/11/2026) : pour L7 (toutes les
    occurrences) et L8 a (les emplois), date de la dernière séance relue (docs/jalon3/relecture.json, tenu
    par la revue de nuit) et nombre d'occurrences à relire de séances plus récentes, pour que les pages
    restent exactes si la relecture prend du retard."""

    def calcul():
        chemin = dossier / "relecture.json"
        if not chemin.exists():
            return {}
        contenu = json.loads(chemin.read_text(encoding="utf-8"))
        # Assemblée : « listes » ; Sénat (jalon 5) : « senat »
        dates = contenu["listes"] if chambre == AN else contenu.get("senat", {})
        res = {}
        for liste, date in dates.items():
            code = LISTES.get(liste, (liste,))[0]
            q = Occurrence.objects.filter(
                expressions__liste=liste,
                expressions__statut=Expression.Statut.ACTIVE,
                seance__jour__gt=date,
                seance__chambre=chambre,
            )
            if liste == L8A:
                q = q.filter(classement__classe="emploi")
            res[code] = {"jusqu_au": date, "a_relire": q.distinct().count()}
        return res

    # Gardé jusqu'à l'import suivant ; relecture.json arrive par le déploiement, qui redémarre le site
    return _memo(f"relecture-{chambre}", calcul)
