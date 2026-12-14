"""Contexte politique : gouvernements, composition de l'Assemblée et du Sénat, députés, sénateurs."""

import datetime as dt

from ninja import Router

from api.schemas import (
    DeputeSortie,
    GouvernementSortie,
    GroupeEffectif,
    GroupeSenatEffectif,
    SenateurSortie,
)
from donnees.contexte import nom_gouvernement
from donnees.models import (
    AppartenanceGroupe,
    AppartenanceGroupeSenat,
    Depute,
    Gouvernement,
    GroupePolitique,
    GroupeSenat,
    LibelleGroupeSenat,
)

router = Router()


@router.get("/gouvernements", response=list[GouvernementSortie], tags=["contexte"])
def gouvernements(request):
    """Gouvernements publiés par l'Assemblée (AMO30), avec leurs dates (repères de la phase C, 29/11/2026)."""
    return [
        {"uid": g.uid, "nom": nom_gouvernement(g.nom), "date_debut": g.date_debut, "date_fin": g.date_fin}
        for g in Gouvernement.objects.order_by("date_debut")
    ]


@router.get("/composition", response=list[GroupeEffectif], tags=["contexte"])
def composition(request, date: dt.date):
    """Effectif de chaque groupe politique à une date (mandats AMO30), sans commentaire.

    Groupes ordonnés selon leur placement réel dans l'hémicycle, de gauche à droite vu du fauteuil du
    président : moyenne des numéros de siège (placeHemicycle, AMO30) de leurs membres, décroissante.
    """
    membres: dict[int, dict[str, int | None]] = {}
    for groupe_id, acteur, place in (
        AppartenanceGroupe.objects.filter(date_debut__lte=date)
        .exclude(date_fin__lt=date)
        .values_list("groupe_id", "acteur", "place_hemicycle")
    ):
        membres.setdefault(groupe_id, {})[acteur] = place
    groupes = GroupePolitique.objects.in_bulk(list(membres))

    def place_moyenne(gid):
        places = [p for p in membres[gid].values() if p]
        return sum(places) / len(places) if places else None

    res = [
        {
            "uid": g.uid,
            "libelle": g.libelle,
            "abrege": g.libelle_abrege,
            "couleur": g.couleur,
            "effectif": len(membres[i]),
            "place_moyenne": place_moyenne(i),
        }
        for i, g in groupes.items()
    ]
    # L'AN numérote les sièges à partir de la droite de l'hémicycle : ordre décroissant = de gauche à droite.
    return sorted(res, key=lambda x: (x["place_moyenne"] is None, -(x["place_moyenne"] or 0), -x["effectif"]))


def _appartenances_senat(date: dt.date):
    return AppartenanceGroupeSenat.objects.filter(date_debut__lte=date).exclude(date_fin__lt=date)


@router.get("/senat/composition", response=list[GroupeSenatEffectif], tags=["contexte"])
def composition_senat(request, date: dt.date):
    """Effectif de chaque groupe politique du Sénat à une date (base des sénateurs, data.senat.fr), avec ses
    membres, apparentés et rattachés, sans commentaire. Nom du groupe à cette date. Ni couleur ni ordre dans
    l'hémicycle : le Sénat n'en publie pas ; tri par effectif décroissant, non-inscrits en dernier.
    Appartenances comptées pendant un mandat de sénateur seulement."""
    comptes: dict[int, dict[str, set]] = {}
    for groupe_id, senateur_id, qualite in _appartenances_senat(date).values_list(
        "groupe_id", "senateur_id", "qualite"
    ):
        comptes.setdefault(groupe_id, {}).setdefault(qualite, set()).add(senateur_id)
    noms = {
        x.groupe_id: x
        for x in LibelleGroupeSenat.objects.filter(groupe_id__in=comptes, date_debut__lte=date).exclude(
            date_fin__lt=date
        )
    }
    groupes = GroupeSenat.objects.in_bulk(list(comptes))
    res = []
    for gid, q in comptes.items():
        g, nom = groupes[gid], noms.get(gid)
        res.append(
            {
                "code": g.code,
                "abrege": (nom.abrege if nom else "") or g.abrege or g.code,
                "libelle": (nom.libelle if nom else "") or g.libelle,
                "effectif": len(set().union(*q.values())),
                "membres": len(q.get("membre", ())),
                "apparentes": len(q.get("apparente", ())),
                "rattaches": len(q.get("rattache", ())),
            }
        )
    return sorted(res, key=lambda x: (x["code"] in ("NI", "AUCUN"), -x["effectif"], x["abrege"]))


@router.get("/senateurs", response=list[SenateurSortie], tags=["contexte"])
def senateurs(request, date: dt.date, groupe: str | None = None):
    """Sénateurs d'un groupe (code du Sénat, ex. SOC) ou de tous les groupes à une date, triés par nom."""
    qs = _appartenances_senat(date).select_related("senateur", "groupe")
    if groupe:
        qs = qs.filter(groupe__code=groupe)
    res = {
        a.senateur.matricule: {
            "matricule": a.senateur.matricule,
            "civilite": a.senateur.civilite,
            "prenom": a.senateur.prenom,
            "nom": a.senateur.nom,
            "groupe": a.groupe.code,
            "qualite": a.qualite,
            "url": a.senateur.url_source,
            "_tri": a.senateur.nom_tri or a.senateur.nom,
        }
        for a in qs.order_by("date_debut")
    }
    return sorted(res.values(), key=lambda x: (x["_tri"].lower(), x["prenom"]))


@router.get("/deputes", response=list[DeputeSortie], tags=["contexte"])
def deputes(request, date: dt.date, groupe: str | None = None):
    """Députés d'un groupe ou non inscrits à une date (mandats AMO30) : groupe, siège, circonscription.

    `groupe` : uid de l'organe (ex. PO845413). Siège : publié par l'Assemblée pour une partie seulement des
    mandats (rare pour les législatures passées), sinon `null`. Tri par siège, puis par nom.
    """
    qs = (
        AppartenanceGroupe.objects.filter(date_debut__lte=date)
        .exclude(date_fin__lt=date)
        .select_related("groupe")
    )
    if groupe:
        qs = qs.filter(groupe__uid=groupe)
    appartenances = {a.acteur: a for a in qs.order_by("date_debut")}  # une ligne par député
    identites = Depute.objects.in_bulk(list(appartenances), field_name="uid")
    res: list[dict] = []
    for uid, a in appartenances.items():
        d = identites.get(uid)
        res.append(
            {
                "uid": uid,
                "civilite": d.civilite if d else "",
                "prenom": d.prenom if d else "",
                "nom": d.nom if d else uid,
                "groupe": a.groupe.uid,
                "qualite": a.qualite,
                "place_hemicycle": a.place_hemicycle,
                "circonscription": a.circonscription,
                "url": d.url_source if d else "",
                "_tri": str((d.nom_tri or d.nom) if d else uid),
            }
        )
    res.sort(key=lambda x: (x["place_hemicycle"] is None, x["place_hemicycle"] or 0, x["_tri"].lower()))
    return res
