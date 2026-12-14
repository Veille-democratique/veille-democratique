"""Calcule les indicateurs et fige les résultats : python manage.py calculer_indicateurs."""

from django.core.management.base import BaseCommand

from indicateurs.calcul import calculer
from indicateurs.models import LotCalcul, ResultatIndicateur


class Command(BaseCommand):
    help = "Calcule les indicateurs I1, I2, I3 et enregistre un lot de résultats figés."

    def handle(self, *args, **options):
        lot = calculer()
        resultats = ResultatIndicateur.objects.filter(lot=lot, periode_type="legislature").select_related(
            "definition"
        )
        self.stdout.write(f"Lot {lot} : {ResultatIndicateur.objects.filter(lot=lot).count()} résultats")
        for r in resultats.order_by("definition__code", "periode", "ventilation"):
            self.stdout.write(f"{r.definition} {r.periode:>3}e {r.ventilation:28} {r.valeur}")
        # Après un calcul réussi seulement : 30 jours de lots avant le dernier (décision du 14/12/2026)
        if purges := LotCalcul.purger(30):
            self.stdout.write(f"{purges} lot(s) de plus de 30 jours avant le dernier supprimé(s)")
