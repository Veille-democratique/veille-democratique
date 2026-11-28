"""Import des fichiers du jalon 3 (docs/modele_donnees.md, § 7.3)."""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from listes.importation import ErreurImport, importer, marquer_propositions

DEPOT = Path(__file__).resolve().parents[4]


class Command(BaseCommand):
    help = "Importe les occurrences, le classement en vigueur et les volumes du jalon 3."

    def add_arguments(self, parser):
        parser.add_argument("dossier", help="Dossier des fichiers produits sur le poste")
        parser.add_argument("--classement", default="classement-v7.jsonl")
        # v9 : v7 plus le sens de la famille « surveillance de l'espace public » (26/11/2026) ;
        # v10 : v9 plus le sens de la liste « cadres de la guerre et de l'exception » (26/11/2026)
        parser.add_argument("--consignes", default="v10")
        parser.add_argument("--commit", default="")

    def handle(self, dossier, classement, consignes, commit, **_):
        d = Path(dossier)
        try:
            imp = importer(
                d / "occurrences.jsonl",
                d / classement,
                d / "mots.json",
                DEPOT / "docs/jalon3/registre.json",
                DEPOT / "docs/jalon3/corrections-relecture.csv",
                consignes,
                commit,
                # sources.json : envoyé depuis le 20/11/2026 ; un dossier plus ancien s'importe sans
                d / "sources.json" if (d / "sources.json").is_file() else None,
                # reception.json : taux de base de la réception en séance (jalon 5, 26/11/2026), facultatif
                d / "reception.json" if (d / "reception.json").is_file() else None,
            )
        except (ErreurImport, FileNotFoundError) as e:
            raise CommandError(str(e)) from e
        self.stdout.write(f"{imp.occurrences} occurrences importées (consignes {imp.consignes}).")
        n = marquer_propositions(
            DEPOT / "docs/jalon3/registre.json", DEPOT / "docs/jalon3/propositions-traitees.csv"
        )
        if n:
            self.stdout.write(f"{n} propositions de mots marquées traitées.")
        if imp.non_rattaches:
            detail = ", ".join(f"{s} : {n}" for s, n in sorted(imp.non_rattaches.items()))
            self.stdout.write(f"Attention, sigles sans groupe en base (occurrences sans lien) : {detail}.")
        if imp.corrections_orphelines:
            self.stdout.write(
                f"Attention, {len(imp.corrections_orphelines)} corrections de relecture sans occurrence "
                f"(séance révisée ?), dont {imp.corrections_orphelines[:3]} : à relire et à reporter."
            )
