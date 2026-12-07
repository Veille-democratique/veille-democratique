"""Import des fichiers du jalon 3 produits sur le poste (docs/modele_donnees.md, § 7.3).

Fichiers : `occurrences.jsonl` (explorations/cr_listes.py, et explorations/cr_senat.py pour le Sénat depuis le
jalon 5 : lignes « chambre » = « senat », sans législature), le classement en vigueur
(explorations/cr_classer.py), `mots.json` (explorations/cr_indicateurs.py mots), et, depuis le dépôt, le
registre (docs/jalon3/registre.json) et les corrections de relecture (docs/jalon3/corrections-relecture.csv).
L'import remplace tout le contenu des tables dans une transaction ; les expressions sont mises à jour
depuis le registre, jamais effacées.
"""

import collections
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

from django.db import transaction
from django.utils import timezone

from donnees.models import GroupePolitique, Legislature
from listes.models import (
    Classement,
    Expression,
    ImportListes,
    Occurrence,
    OccurrenceExpression,
    PropositionMot,
    Seance,
    VolumeMensuel,
)

CATEGORIES = {
    "député": Occurrence.Categorie.DEPUTE,
    "sénateur": Occurrence.Categorie.SENATEUR,
    "Gouvernement": Occurrence.Categorie.GOUVERNEMENT,
}
STATUTS = {"active": "active", "retirée": "retiree", "en attente": "en_attente"}
URL_SEANCE = "https://www.assemblee-nationale.fr/dyn/{leg}/comptes-rendus/seance/{uid}"


class ErreurImport(Exception):
    pass


def empreinte(chemin):
    with open(chemin, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()  # lu par blocs (mémoire)


CHAMPS_CLASSEMENT = ("classe", "justification", "consignes", "modele", "effort")


def _lignes(chemin):
    with open(chemin, encoding="utf-8") as f:
        yield from (json.loads(x) for x in f if x.strip())


def _jsonl(chemin, sans=None):
    """Lignes d'un fichier JSONL ; `sans` : champ retiré de chaque ligne à la lecture, et textes courts
    partagés (sys.intern : séance, jour, liste, orateur… se répètent) : mémoire (06/12/2026)."""
    return [{sys.intern(k): _partage(v) for k, v in d.items() if k != sans} for d in _lignes(chemin)]


def _partage(v):
    if isinstance(v, str):
        return sys.intern(v) if len(v) <= 200 else v
    if isinstance(v, list):
        return [_partage(x) for x in v]
    if isinstance(v, dict):
        return {sys.intern(k): _partage(x) for k, x in v.items()}
    return v


def _extraits(chemin):
    """Extraits des occurrences, relus dans l'ordre du fichier au moment de les écrire en base."""
    with open(chemin, encoding="utf-8") as f:
        for x in f:
            if x.strip():
                d = json.loads(x)
                yield d["id"], d["extrait"]


CHAMPS_SOURCES = {"source", "legislature", "fichier", "url", "last_modified", "md5_publie", "md5_calcule"}
SENAT = "senat"


def charger_sources(chemin):
    """Archives de l'Assemblée décrites par `cr_sources.py` (poste) : liste vérifiée avant l'import."""
    sources = json.loads(Path(chemin).read_text(encoding="utf-8"))
    valides = isinstance(sources, list) and all(
        isinstance(s, dict) and CHAMPS_SOURCES <= s.keys() for s in sources
    )
    if not valides:
        raise ErreurImport(f"{Path(chemin).name} : liste d'archives attendue avec {sorted(CHAMPS_SOURCES)}")
    return sources


def charger_reception(chemin):
    """Taux de base de la réception en séance (explorations/cr_reception.py base, poste), vérifié."""
    r = json.loads(Path(chemin).read_text(encoding="utf-8"))
    legs = r.get("par_legislature") if isinstance(r, dict) else None
    valides = isinstance(legs, dict) and all(
        isinstance(v, dict)
        and all(isinstance(v.get(k), int) for k in ("mots_tires", "applaudissements", "protestations"))
        and v["mots_tires"] > 0
        for v in legs.values()
    )
    if not valides:
        raise ErreurImport(f"{Path(chemin).name} : taux de base par législature attendus")
    return r


def charger_registre(chemin):
    """Met à jour les expressions depuis le registre ; renvoie {(liste, expression) : Expression}."""
    fiches = json.loads(Path(chemin).read_text(encoding="utf-8"))["fiches"]
    res = {}
    for f in fiches:
        statut = "hors_liste" if f["liste"].startswith("hors liste") else STATUTS[f["statut"]]
        retrait = f.get("retrait") or {}
        e, _ = Expression.objects.update_or_create(
            liste=f["liste"],
            expression=f["expression"],
            defaults={
                "variantes": f["variantes"],
                "motif": f["motif"],
                "voie": f["voie"],
                "inscription": dt.date.fromisoformat(f["inscription"]),
                "retrospective": f["retrospective"],
                "statut": statut,
                "date_retrait": dt.date.fromisoformat(retrait["date"]) if retrait else None,
                "raison_retrait": retrait.get("raison", ""),
                "limites": f["limites"],
                "entree": None,  # recalculée par `_entrees` (liste d'attente)
            },
        )
        res[(e.liste, e.expression)] = e
    return res


def _cle(texte):
    return " ".join(texte.replace("’", "'").casefold().split())


def marquer_propositions(registre, traitees=None):
    """Propositions du formulaire traitées (plafond de 100 « proposé », décision du porteur du 28/11/2026) :
    mot au registre (expression ou variante, quel que soit le statut de la fiche) : statut « ajouté » ;
    proposition écartée dans `traitees` (CSV id,decision,date, tenu par l'agent sur la réponse du porteur) :
    « refusé ». Seules les propositions encore « proposé » sont touchées : un statut choisi par le porteur
    dans l'administration n'est jamais remplacé (07/12/2026). Un mot inscrit le jour de
    la proposition ou après est « inscrite au registre » ; un mot qui y était déjà est « déjà au registre »
    (revue n° 23, F2 : la revue de nuit les liste quand même, `cr_propositions.py --marquees-depuis`).
    Renvoie le nombre marqué."""
    fiches = json.loads(Path(registre).read_text(encoding="utf-8"))["fiches"]
    inscrits = {}
    for f in fiches:
        for x in [f["expression"], *f["variantes"]]:
            inscrits[_cle(x)] = min(inscrits.get(_cle(x), f["inscription"]), f["inscription"])
    n = 0
    for p in PropositionMot.objects.filter(statut=PropositionMot.Statut.PROPOSE):
        date = inscrits.get(_cle(p.expression))
        if date is not None:
            recue = timezone.localdate(p.recue).isoformat()
            p.statut = PropositionMot.Statut.AJOUTE
            p.decision = "inscrite au registre" if date >= recue else "déjà au registre"
            p.save(update_fields=["statut", "decision"])
            n += 1
    if traitees and Path(traitees).is_file():
        with open(traitees, encoding="utf-8") as f:
            for ligne in csv.DictReader(f):
                n += PropositionMot.objects.filter(
                    pk=int(ligne["id"]), statut=PropositionMot.Statut.PROPOSE
                ).update(statut=PropositionMot.Statut.REFUSE, decision=ligne["decision"])
    return n


def _classe(o, classes, corr):
    k = corr.get(o["id"])
    return k["classe"] if k else classes[o["id"]]["classe"]


def _entrees(expressions, occs, classes, corr):
    """Liste d'attente (décision du porteur du 26/11/2026) : un mot en attente entre dans sa liste à son
    premier emploi classé « emploi » (correction de relecture comprise). Son passé valant zéro, il est alors
    compté comme les autres, depuis 2017 ; `entree` garde le jour de ce premier emploi. Recalculé à chaque
    import."""
    premier = {}
    for o in occs:
        if _classe(o, classes, corr) != Classement.Classe.EMPLOI:
            continue
        jour = dt.date.fromisoformat(o["jour"])
        for liste in dict.fromkeys(o["listes"]):
            e = expressions.get((liste, o.get("expression_par_liste", {}).get(liste, o["expressions"][0])))
            if e is not None and e.statut == Expression.Statut.EN_ATTENTE:
                premier[e.pk] = min(premier.get(e.pk, jour), jour)
    for e in expressions.values():
        if e.pk in premier:
            e.statut, e.entree = Expression.Statut.ACTIVE, premier[e.pk]
            e.save(update_fields=["statut", "entree"])


def _groupes():
    """{(sigle, législature) : [(début, fin, groupe)]} pour relier le sigle lu à la date de la séance."""
    res = {}
    for g in GroupePolitique.objects.exclude(libelle_abrege=""):
        cle = (g.libelle_abrege, g.legislature_id)
        res.setdefault(cle, []).append((g.date_debut, g.date_fin, g))
    return res


def _groupe(groupes, sigle, leg, jour):
    for debut, fin, g in groupes.get((sigle, leg), []):
        if (debut is None or debut <= jour) and (fin is None or jour <= fin):
            return g
    candidats = groupes.get((sigle, leg), [])
    return candidats[0][2] if len(candidats) == 1 else None


PAQUET = 2000


def _occurrence(o, extraits, seances, groupes, non_rattaches):
    """Objet Occurrence d'une ligne lue ; `extraits` : lecture des extraits dans l'ordre du fichier."""
    uid, extrait = next(extraits)
    while uid != o["id"]:  # occurrence non importée (liste retirée) : on passe son extrait
        uid, extrait = next(extraits)
    categorie = CATEGORIES.get(o["categorie"], Occurrence.Categorie.AUTRE)
    jour = dt.date.fromisoformat(o["jour"])
    sigle = o["groupe"] or ""
    # Groupes du Sénat : code seul, sans table (le référentiel en base est celui de l'Assemblée)
    a_rattacher = sigle and sigle != "NI" and o.get("chambre") != SENAT
    groupe = _groupe(groupes, sigle, int(o["legislature"]), jour) if a_rattacher else None
    if a_rattacher and groupe is None:
        non_rattaches[sigle] += 1
    return Occurrence(
        uid=o["id"],
        seance=seances[o["seance"]],
        forme=o["forme"],
        extrait=extrait,
        debut=o["position"][0],
        fin=o["position"][1],
        categorie=categorie,
        qualite=o["qualite"] or "",
        orateur="" if categorie == Occurrence.Categorie.AUTRE else o["orateur"],
        groupe_sigle=sigle,
        groupe=groupe,
        acteur=o.get("acteur") or "",
        interruption=o["interruption"],
    )


@transaction.atomic
def importer(
    occurrences, classement, mots, registre, corrections, consignes, commit="", sources=None, reception=None
):
    expressions = charger_registre(registre)
    occs = _jsonl(occurrences, sans="extrait")  # extraits relus par paquets (_extraits)
    # champs utiles seulement, valeurs courtes partagées (sys.intern) : mémoire (06/12/2026)
    classes = {
        c["id"]: {k: c[k] if k == "justification" else sys.intern(c[k]) for k in CHAMPS_CLASSEMENT}
        for c in _lignes(classement)
    }
    with open(corrections, encoding="utf-8") as f:
        corr = {c["id"]: c for c in csv.DictReader(f)}

    manquants = [o["id"] for o in occs if o["id"] not in classes]
    if manquants:
        raise ErreurImport(f"{len(manquants)} occurrences sans classement, dont {manquants[:3]}")
    _entrees(expressions, occs, classes, corr)

    Seance.objects.all().delete()  # occurrences, rattachements et classements en cascade
    VolumeMensuel.objects.all().delete()
    legs = {str(x.numero): x for x in Legislature.objects.all()}
    groupes = _groupes()

    seances, gardees = {}, []
    for o in occs:
        actives = []
        for liste in dict.fromkeys(o["listes"]):
            e = expressions.get((liste, o.get("expression_par_liste", {}).get(liste, o["expressions"][0])))
            if e is None:
                raise ErreurImport(f"{o['id']} : expression absente du registre pour « {liste} »")
            if e.statut == Expression.Statut.ACTIVE:
                actives.append(e)
        if not actives:
            continue  # occurrence d'une liste retirée (I8 b) : non importée
        if o["seance"] not in seances:
            senat = o.get("chambre") == SENAT
            seances[o["seance"]] = Seance(
                uid=o["seance"],
                chambre=SENAT if senat else "an",
                legislature=None if senat else legs[o["legislature"]],
                jour=dt.date.fromisoformat(o["jour"]),
                # Sénat, et Assemblée avant juin 2017 (pages HTML, cr_an_html.py) : page de la séance, sans
                # l'ancre du paragraphe
                url_compte_rendu=o["url"].split("#")[0]
                if senat or o.get("url")
                else URL_SEANCE.format(leg=o["legislature"], uid=o["seance"]),
            )
        gardees.append((o, actives))
    Seance.objects.bulk_create(seances.values())
    seances = {s.uid: s for s in Seance.objects.all()}

    # Par paquets de 2 000, extraits relus dans le fichier au fil de l'écriture : l'import tient dans les
    # 512 Mo du service avec le corpus depuis 2010 (arrêt par manque de mémoire du 06/12/2026 ; 900 Mo avant).
    non_rattaches = collections.Counter()
    extraits = _extraits(occurrences)
    for i in range(0, len(gardees), PAQUET):
        paquet = gardees[i : i + PAQUET]
        objets = [_occurrence(o, extraits, seances, groupes, non_rattaches) for o, _ in paquet]
        Occurrence.objects.bulk_create(objets)  # PostgreSQL renvoie les clés : objets[k].pk
        liens, cls = [], []
        for occ, (o, actives) in zip(objets, paquet, strict=True):
            liens += [OccurrenceExpression(occurrence_id=occ.pk, expression=e) for e in actives]
            c = classes.pop(o["id"])
            k = corr.get(o["id"])
            cls.append(
                Classement(
                    occurrence_id=occ.pk,
                    classe=k["classe"] if k else c["classe"],
                    justification=c["justification"],
                    consignes=consignes,
                    empreinte_consignes=c["consignes"],
                    modele=c["modele"],
                    effort=c["effort"],
                    corrige=bool(k),
                    motif_correction=k["motif"] if k else "",
                )
            )
        OccurrenceExpression.objects.bulk_create(liens)
        Classement.objects.bulk_create(cls)
        del objets, liens, cls

    volumes = json.loads(Path(mots).read_text(encoding="utf-8"))
    VolumeMensuel.objects.bulk_create(
        VolumeMensuel(
            chambre=v.get("chambre", "an"),
            legislature=legs[v["legislature"]] if v.get("legislature") else None,
            mois=dt.date.fromisoformat(v["mois"] + "-01"),
            mots=v["mots"],
            amendement=v["amendement"],
            commission=v["commission"],
            article=v["article"],
        )
        for v in volumes
    )
    fichiers = [occurrences, classement, mots, registre, corrections]
    fichiers += [f for f in (sources, reception) if f]
    imp = ImportListes.objects.create(
        consignes=consignes,
        occurrences=len(gardees),
        fichiers={Path(p).name: empreinte(p) for p in fichiers},
        commit=commit,
        sources=charger_sources(sources) if sources else [],
        reception=charger_reception(reception) if reception else {},
    )
    # Sigles lus sur le poste et absents des groupes de la base (référentiel AMO30 du poste plus récent ou
    # plus ancien que celui du VPS, groupe renommé) : occurrences gardées, sans lien vers le groupe.
    # Signalé, pas bloquant.
    imp.non_rattaches = dict(non_rattaches)
    # Corrections de relecture sans occurrence (séance révisée par l'Assemblée : identifiants changés) : la
    # correction ne s'applique plus et le classement du modèle revient. Signalé, pas bloquant.
    presentes = {o["id"] for o in occs}
    imp.corrections_orphelines = sorted(set(corr) - presentes)
    return imp
