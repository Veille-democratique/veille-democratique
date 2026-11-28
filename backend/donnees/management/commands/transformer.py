"""Reconstruit les faits à partir du brut courant : python manage.py transformer."""

from django.core.management.base import BaseCommand

from donnees.transformation import transformer


class Command(BaseCommand):
    help = "Transforme le brut courant en faits (reconstruction complète, transactionnelle)."

    def handle(self, *args, **options):
        rapport = transformer()
        for cle, valeur in sorted(rapport.comptes.items()):
            self.stdout.write(f"{cle:45} {valeur}")
        for alerte in rapport.alertes:
            self.stdout.write(self.style.WARNING(f"ALERTE {alerte}"))
