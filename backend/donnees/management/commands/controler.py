"""Contrôles de cohérence des faits : python manage.py controler [--json]."""

import json

from django.core.management.base import BaseCommand

from donnees.controles import tous


class Command(BaseCommand):
    help = "Contrôles de cohérence (AN/DOLE, composition, sessions, motions, décisions, corrections)."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", help="Sortie JSON complète")

    def handle(self, *args, json_=False, **options):
        rapport = tous()
        if options.get("json"):
            self.stdout.write(json.dumps(rapport, ensure_ascii=False, indent=1, default=str))
            return
        for section, contenu in rapport.items():
            self.stdout.write(self.style.MIGRATE_HEADING(section))
            for cle, valeur in contenu.items():
                apercu = valeur if not isinstance(valeur, list) else f"{len(valeur)} : {valeur[:8]}"
                self.stdout.write(f"  {cle}: {apercu}")
