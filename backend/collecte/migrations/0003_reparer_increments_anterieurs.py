"""Répare les incréments DILA antérieurs au stock appliqués à tort (correctif du 04/11/2026, PR #61).

Logique **figée dans la migration** (revue du 05/11/2026, suggestion 4) : une migration ne doit pas dépendre du
code de l'application, qui peut évoluer ; une installation neuve rejoue toutes les migrations. Copie de
collecte/reparation.py au 07/11/2026 (horodatage complet, revue n° 2, I2). Sur une base neuve, sans collecte,
elle ne fait rien.
"""

import hashlib
import json

from django.db import migrations


def _empreinte(contenu: dict) -> str:
    canonique = json.dumps(contenu, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonique.encode("utf-8")).hexdigest()


def _horodatage(nom: str) -> str:
    return nom.removesuffix(".tar.gz").split("_")[-1]


def _reparer(Collecte, EnregistrementBrut) -> list[str]:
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
            if _horodatage(c.nom_fichier) < _horodatage(stock.nom_fichier)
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
                    empreinte=_empreinte(precedent.contenu),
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


def reparer(apps, schema_editor):
    for ligne in _reparer(apps.get_model("collecte", "Collecte"), apps.get_model("collecte", "EnregistrementBrut")):
        print(f"\n  {ligne}", end="")


class Migration(migrations.Migration):
    dependencies = [("collecte", "0002_retour_version_anterieure")]
    operations = [migrations.RunPython(reparer, migrations.RunPython.noop)]
