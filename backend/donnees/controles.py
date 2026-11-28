"""Contrôles de cohérence des faits (feuille de route, étape 7).

Chaque contrôle rend un résumé chiffré et la liste des écarts, destinés à la supervision et,
pour l'essentiel, à la page de méthodologie (transparence sur la qualité des sources).
"""

from collections import Counter, defaultdict

from .models import (
    AppartenanceGroupe,
    Correction,
    DecisionCC,
    Engagement493,
    Legislature,
    Loi,
    ModeRattachement,
    MotionCensure,
    Scrutin,
    ScrutinGroupe,
)


def lois_an_dole() -> dict:
    """Lois présentes dans une seule des deux sources, sur la période couverte par les archives AN
    (depuis le début de la 15e législature) ; DOLE ne couvre pas les lois de traités."""
    debut = Legislature.objects.filter(numero=15).values_list("date_debut", flat=True).first()
    periode = Loi.objects.filter(date_promulgation__gte=debut) if debut else Loi.objects.none()
    hors_traites = periode.exclude(nature=Loi.Nature.TRAITE)
    seul_an = list(
        hors_traites.filter(presente_an=True, presente_dole=False).values_list("numero", flat=True)
    )
    seul_dole = list(periode.filter(presente_an=False).values_list("numero", flat=True))
    return {"seulement_AN_hors_traites": sorted(seul_an), "seulement_DOLE": sorted(seul_dole)}


def composition_amo_scrutins() -> dict:
    """Effectifs des groupes : AMO30 (mandats datés) comparés aux effectifs publiés dans les scrutins."""
    intervalles = defaultdict(list)
    for groupe_id, acteur, debut, fin in AppartenanceGroupe.objects.values_list(
        "groupe_id", "acteur", "date_debut", "date_fin"
    ):
        intervalles[groupe_id].append((acteur, debut, fin))
    effectifs_cache: dict = {}
    ok = ko = 0
    ecarts = Counter()
    for sg in (
        ScrutinGroupe.objects.select_related("scrutin", "groupe")
        .only("nombre_membres", "groupe__uid", "groupe_id", "scrutin__date")
        .iterator(chunk_size=5000)
    ):
        cle = (sg.groupe_id, sg.scrutin.date)
        if cle not in effectifs_cache:
            jour = sg.scrutin.date
            effectifs_cache[cle] = len(
                {a for a, d, f in intervalles[sg.groupe_id] if d <= jour and (f is None or f >= jour)}
            )
        if effectifs_cache[cle] == sg.nombre_membres:
            ok += 1
        else:
            ko += 1
            ecarts[sg.groupe.uid] += 1
    total = ok + ko
    return {
        "concordants": ok,
        "discordants": ko,
        "taux_concordance": round(100 * ok / total, 1) if total else None,
        "groupes_les_plus_discordants": ecarts.most_common(6),
    }


def sessions() -> dict:
    """Règle de session par la date comparée au code sessionRef de l'AN (O, E, I)."""
    croise = Counter()
    for code, type_session in Scrutin.objects.values_list("session_ref_source", "session__type"):
        croise[(code[9:10] if len(code) > 9 else "?", type_session)] += 1
    desaccords = {
        f"{c}/{t}": n
        for (c, t), n in croise.items()
        if (c, t) not in {("O", "ordinaire"), ("E", "extraordinaire")}
    }
    return {"croisement": {f"{c}/{t}": n for (c, t), n in sorted(croise.items())}, "hors_O_E": desaccords}


def motions() -> dict:
    moc = Scrutin.objects.filter(type_vote="MOC")
    return {
        "scrutins_MOC": moc.count(),
        "scrutins_MOC_non_rattaches": list(moc.filter(motion__isnull=True).values_list("uid", flat=True)),
        "motions_non_votees": list(
            MotionCensure.objects.exclude(statut=MotionCensure.Statut.VOTEE).values_list(
                "identifiant", "date_depot"
            )
        ),
        "rattachements_scrutin": dict(
            Counter(MotionCensure.objects.values_list("mode_rattachement_scrutin", flat=True))
        ),
        "rattachements_engagement": dict(
            Counter(
                MotionCensure.objects.exclude(
                    mode_rattachement_engagement=ModeRattachement.SANS_OBJET
                ).values_list("mode_rattachement_engagement", flat=True)
            )
        ),
    }


def engagements() -> dict:
    return {
        "sans_dossier_du_texte": list(
            Engagement493.objects.filter(dossier_texte__isnull=True).values_list("uid", "date")
        )
    }


def decisions() -> dict:
    lois_dc = DecisionCC.objects.filter(nature_qualifiee__in=["DC03", "DC04"])
    return {
        "annexes": list(lois_dc.exclude(annexe="").values_list("numero", "annexe")),
        "sans_loi_promulguee": list(
            lois_dc.filter(annexe="", loi__isnull=True).values_list("numero", "date")
        ),
    }


def corrections() -> dict:
    return {
        "nombre": Correction.objects.count(),
        "par_entite": dict(Counter(Correction.objects.values_list("entite", flat=True))),
    }


def tous() -> dict:
    return {
        "lois_an_dole": lois_an_dole(),
        "composition": composition_amo_scrutins(),
        "sessions": sessions(),
        "motions": motions(),
        "engagements": engagements(),
        "decisions": decisions(),
        "corrections": corrections(),
    }
