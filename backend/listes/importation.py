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
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


def _jsonl(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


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
    """Propositions du formulaire traitées (plafond de 100 non traitées, décision du porteur du 28/11/2026) :
    mot au registre (expression ou variante, quel que soit le statut), ou proposition écartée dans
    `traitees` (CSV id,decision,date, tenu par l'agent sur la réponse du porteur). Un mot inscrit le jour de
    la proposition ou après est « inscrite au registre » ; un mot qui y était déjà est « déjà au registre »
    (revue n° 23, F2 : la revue de nuit les liste quand même, `cr_propositions.py --marquees-depuis`).
    Renvoie le nombre marqué."""
    fiches = json.loads(Path(registre).read_text(encoding="utf-8"))["fiches"]
    inscrits = {}
    for f in fiches:
        for x in [f["expression"], *f["variantes"]]:
            inscrits[_cle(x)] = min(inscrits.get(_cle(x), f["inscription"]), f["inscription"])
    n = 0
    for p in PropositionMot.objects.filter(traitee=False):
        date = inscrits.get(_cle(p.expression))
        if date is not None:
            recue = timezone.localdate(p.recue).isoformat()
            p.traitee = True
            p.decision = "inscrite au registre" if date >= recue else "déjà au registre"
            p.save(update_fields=["traitee", "decision"])
            n += 1
    if traitees and Path(traitees).is_file():
        with open(traitees, encoding="utf-8") as f:
            for ligne in csv.DictReader(f):
                n += PropositionMot.objects.filter(pk=int(ligne["id"]), traitee=False).update(
                    traitee=True, decision=ligne["decision"]
                )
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


@transaction.atomic
def importer(
    occurrences, classement, mots, registre, corrections, consignes, commit="", sources=None, reception=None
):
    expressions = charger_registre(registre)
    occs = _jsonl(occurrences)
    classes = {c["id"]: c for c in _jsonl(classement)}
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

    objets, non_rattaches = [], collections.Counter()
    for o, _ in gardees:
        categorie = CATEGORIES.get(o["categorie"], Occurrence.Categorie.AUTRE)
        jour = dt.date.fromisoformat(o["jour"])
        sigle = o["groupe"] or ""
        # Groupes du Sénat : code seul, sans table (le référentiel en base est celui de l'Assemblée)
        a_rattacher = sigle and sigle != "NI" and o.get("chambre") != SENAT
        groupe = _groupe(groupes, sigle, int(o["legislature"]), jour) if a_rattacher else None
        if a_rattacher and groupe is None:
            non_rattaches[sigle] += 1
        objets.append(
            Occurrence(
                uid=o["id"],
                seance=seances[o["seance"]],
                forme=o["forme"],
                extrait=o["extrait"],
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
        )
    Occurrence.objects.bulk_create(objets, batch_size=2000)
    par_uid = {x.uid: x for x in Occurrence.objects.all()}

    liens, cls = [], []
    for o, actives in gardees:
        occ = par_uid[o["id"]]
        liens += [OccurrenceExpression(occurrence=occ, expression=e) for e in actives]
        c = classes[o["id"]]
        k = corr.get(o["id"])
        cls.append(
            Classement(
                occurrence=occ,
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
    OccurrenceExpression.objects.bulk_create(liens, batch_size=5000)
    Classement.objects.bulk_create(cls, batch_size=2000)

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
        occurrences=len(objets),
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
