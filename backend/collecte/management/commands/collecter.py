"""Lance une collecte : python manage.py collecter [--source AN_SCRUTINS]."""

from django.core.management.base import BaseCommand

from collecte.models import Source
from collecte.service import collecter


class Command(BaseCommand):
    help = "Télécharge les sources, contrôle leur intégrité et enregistre le brut versionné."

    def add_arguments(self, parser):
        parser.add_argument("--source", choices=Source.values, help="Une seule source (par défaut : toutes)")

    def handle(self, *args, source=None, **options):
        for c in collecter(source):
            self.stdout.write(f"{c.statut:15} {c.source:12} {c.nom_fichier:60} {c.message}")
