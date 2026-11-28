"""Réparation des incréments DILA antérieurs au stock, appliqués à tort (correctif du 04/11/2026).

Jusqu'au 04/11/2026, seule la première collecte d'un fonds écartait les incréments antérieurs au stock ;
les collectes suivantes les appliquaient (ex. DOLE_20250711, antérieur au stock du 13/07/2025, intégré le
04/11/2026 : 9 textes ramenés à une version plus ancienne). Pour chaque objet devenu courant par un tel
incrément, on rétablit le contenu qu'il remplaçait, sous la forme d'une NOUVELLE version (l'historique reste
linéaire et complet : version correcte → version ancienne appliquée à tort → version correcte rétablie).
La collecte fautive est annotée « écarté » ; le code ne l'appliquera plus.
"""

from .enregistrement import empreinte


def horodatage(nom: str) -> str:
    """« DOLE_20250711-212007.tar.gz » → « 20250711-212007 » (date et heure, comme horodatage_dila)."""
    return nom.removesuffix(".tar.gz").split("_")[-1]


def reparer_increments_anterieurs(Collecte, EnregistrementBrut) -> list[str]:
    """Modèles passés en argument (utilisable depuis une migration). Renvoie le compte rendu."""
    compte_rendu = []
    for source in ("CONSTIT", "DOLE"):
        stocks = Collecte.objects.filter(
            source=source, statut="ok", nom_fichier__startswith="Freemium_", message__startswith="intégré"
        ).order_by("date_collecte")
        stock = stocks.last()
        if stock is None:
            continue
        fautives = [
            c
            for c in Collecte.objects.filter(
                source=source,
                statut="ok",
                message__startswith="intégré",
                date_collecte__gt=stock.date_collecte,
            )
            .exclude(nom_fichier__startswith="Freemium_")
            .order_by("date_collecte")
            if horodatage(c.nom_fichier) < horodatage(stock.nom_fichier)
        ]
        for c in fautives:
            retablis = 0
            for e in EnregistrementBrut.objects.filter(premiere_collecte=c, est_courant=True):
                precedent = e.remplace
                e.est_courant = False
                e.save(update_fields=["est_courant"])
                if precedent is None:  # objet absent du stock : retiré des données courantes
                    continue
                EnregistrementBrut.objects.create(
                    source=e.source,
                    identifiant_source=e.identifiant_source,
                    empreinte=empreinte(precedent.contenu),
                    contenu=precedent.contenu,
                    premiere_collecte=precedent.premiere_collecte,
                    derniere_collecte=precedent.derniere_collecte,
                    remplace=e,
                    est_courant=True,
                )
                retablis += 1
            c.message = (
                f"écarté le 04/11/2026 : incrément antérieur au stock {stock.nom_fichier} ; "
                f"{retablis} version(s) rétablie(s) ; avant : {c.message}"
            )[:2000]
            c.save(update_fields=["message"])
            compte_rendu.append(f"{source} {c.nom_fichier} : {retablis} version(s) rétablie(s)")
    return compte_rendu
