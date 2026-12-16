"""Vérifie la dernière collecte : python manage.py verifier_collecte [--heures 6].

Dernière étape de la tâche observatoire-collecter (étape 18) : code de sortie 1 si aucun fichier n'a été
collecté dans la fenêtre, ou si un fichier est en échec (téléchargement, MD5 discordant, intégration
impossible). systemd marque alors la tâche en échec, ce qui envoie un courriel (observatoire-alerte@).
Les autres fichiers, la transformation et le calcul ont été traités normalement avant cette vérification.

Signale aussi par courriel les rubriques nouvelles des tables du Conseil (donnees/signalements.py, jalon 2) :
un courriel « A LIRE », sans échec de la tâche ; un envoi impossible fait échouer la tâche (courriel d'échec).

Signale aussi, de la même façon, un fichier de l'Assemblée republié d'habitude chaque nuit et figé depuis
plus de 3 jours (collecte/fraicheur.py, 16/12/2026).

Compare enfin les volumes des faits à ceux de la nuit précédente (donnees/volumes.py, audit de qualité du
13/12/2026, X5) : une baisse nette fait aussi échouer la tâche. --sans-volumes : collecte seule (relance à la
main au milieu de la journée).
"""

import datetime as dt

from django.core.management.base import BaseCommand
from django.utils import timezone

from collecte import fraicheur
from collecte.models import Collecte
from donnees import signalements, volumes
from listes.models import CompteurPropositions
from listes.propositions import purger_propositions


class Command(BaseCommand):
    help = "Code de sortie 1 si la collecte récente est absente ou comporte un fichier en échec."

    def add_arguments(self, parser):
        parser.add_argument("--heures", type=int, default=6, help="fenêtre de la collecte à vérifier")
        parser.add_argument(
            "--sans-volumes", action="store_true", help="ne pas comparer les volumes des faits"
        )

    def handle(self, *args, heures=6, sans_volumes=False, **options):
        fenetre = Collecte.objects.filter(date_collecte__gte=timezone.now() - dt.timedelta(hours=heures))
        if not fenetre.exists():
            self.stderr.write(f"ÉCHEC : aucun fichier collecté depuis {heures} h")
            raise SystemExit(1)
        # Seule la DERNIÈRE collecte de chaque fichier compte : un échec rattrapé depuis
        # (ex. relance à la main) ne doit pas déclencher d'alerte (correctif du 04/11/2026).
        dernieres = {}
        for c in fenetre.order_by("date_collecte"):
            dernieres[(c.source, c.legislature, c.nom_fichier)] = c
        recentes = sorted(dernieres.values(), key=lambda c: (c.source, c.legislature or 0, c.nom_fichier))
        echecs = [c for c in recentes if c.statut != Collecte.Statut.OK]
        signalements.signaler(timezone.now() - dt.timedelta(hours=heures), sortie=self.stdout.write)
        fraicheur.signaler(sortie=self.stdout.write)
        for c in recentes:
            self.stdout.write(
                f"{c.statut:15} {c.source:12} {c.legislature or '':>3} {c.nom_fichier:55} {c.message[:120]}"
            )
        # Empreintes du formulaire des jours passés : effacées chaque nuit, pas seulement au premier envoi
        # (la page des données personnelles promet « jusqu'au lendemain » ; audit du 13/12/2026, O2)
        CompteurPropositions.objects.filter(jour__lt=timezone.localdate()).delete()
        if n := purger_propositions():
            self.stdout.write(f"{n} proposition(s) de mot traitée(s) de plus de 12 mois supprimée(s)")
        # volumes mesurés même si un fichier est en échec : la transformation et le calcul ont tourné
        chutes = [] if sans_volumes else volumes.verifier(sortie=self.stdout.write)
        if echecs:
            self.stderr.write(f"ÉCHEC : {len(echecs)} fichier(s) en échec sur {len(recentes)}")
        else:
            self.stdout.write(f"Collecte vérifiée : {len(recentes)} fichiers, aucun échec")
        if chutes:
            self.stderr.write(f"ÉCHEC : {len(chutes)} baisse(s) nette(s) des volumes (détail ci-dessus)")
        if echecs or chutes:
            raise SystemExit(1)
