"""Supprime les archives téléchargées anciennes : python manage.py purger_archives [--jours 30].

Étape 18 (décision du 04/11/2026). Les archives ne servent qu'à l'intégration : leur contenu est conservé et
versionné en base (EnregistrementBrut), et les sources les republient. Seuls les incréments DILA
s'accumulent ; les fichiers complets (AN, Sénat) sont remplacés quand ils changent.
**La dernière archive de chaque fichier complet est toujours gardée**, quel que soit son âge : depuis le
04/11/2026, une archive AN inchangée n'est plus retéléchargée et garde sa date (revue du 05/11/2026, M1).
Les fichiers temporaires « .partiel » laissés par un téléchargement interrompu sont supprimés après un jour.
"""

import time
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Supprime les archives brutes de plus de N jours (30 par défaut) et les téléchargements interrompus."
    )

    def add_arguments(self, parser):
        parser.add_argument("--jours", type=int, default=30)

    def handle(self, *args, jours=30, **options):
        from collecte.models import Collecte

        racine = Path(settings.DONNEES_BRUTES_DIR)
        gardes, vus = set(), set()
        for c in (
            Collecte.objects.filter(statut=Collecte.Statut.OK)
            .exclude(chemin_local="")
            .order_by("-date_collecte")
        ):
            cle = (c.source, c.legislature, c.nom_fichier)
            if not c.source.startswith(("CONSTIT", "DOLE")) and cle not in vus:
                vus.add(cle)
                gardes.add(str(Path(c.chemin_local).resolve()))
        maintenant = time.time()
        supprimes, octets = 0, 0
        for fichier in racine.rglob("*") if racine.is_dir() else []:
            if not fichier.is_file():
                continue
            age_jours = (maintenant - fichier.stat().st_mtime) / 86400
            limite = 1 if fichier.name.endswith(".partiel") else jours
            if age_jours > limite and str(fichier.resolve()) not in gardes:
                octets += fichier.stat().st_size
                fichier.unlink()
                supprimes += 1
        self.stdout.write(f"Archives supprimées : {supprimes} ({octets / 1e6:.1f} Mo), plus de {jours} jours")
