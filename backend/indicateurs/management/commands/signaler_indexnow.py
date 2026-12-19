# ruff: noqa: E501
"""Signale aux moteurs IndexNow les pages nouvelles ou changées : python manage.py signaler_indexnow."""

import requests
from django.core.management.base import BaseCommand

from indicateurs import indexnow


class Command(BaseCommand):
    help = "Signale à IndexNow les adresses nouvelles du plan du site et, si les chiffres ont changé, les pages de chiffres."

    def handle(self, *args, **options):
        # Jamais d'échec de la tâche de nuit pour IndexNow : un incident est écrit au journal, l'envoi est refait
        # la nuit suivante
        try:
            self.stdout.write(f"IndexNow : {indexnow.signaler()}")
        except (requests.RequestException, OSError) as erreur:
            self.stdout.write(
                f"IndexNow : envoi impossible ({type(erreur).__name__} : {erreur}), refait la nuit suivante"
            )
