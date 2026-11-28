"""Génère le MCD complet (docs/mcd/mcd.dot, .svg, .png) à partir des modèles Django (demande du 28/11/2026).

Le schéma est tiré du code, jamais écrit à la main : il ne peut pas dériver du modèle. Le test test_mcd_a_jour
vérifie que docs/mcd/mcd.dot est identique à ce que produit cette commande.

    python manage.py generer_mcd              # écrit mcd.dot, puis mcd.svg et mcd.png (Graphviz requis)
    python manage.py generer_mcd --dot-seul   # écrit seulement mcd.dot
"""

import shutil
import subprocess
from html import escape
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import models

DOSSIER = Path(__file__).resolve().parents[4] / "docs" / "mcd"

# Application → (titre du cadre, couleur de l'en-tête des tables, couleur du fond du cadre)
CADRES = {
    "collecte": ("PROVENANCE : fichiers collectés et brut versionné", "#5b7fb5", "#eef3fb"),
    "donnees": ("FAITS : Parlement et Conseil constitutionnel", "#1f3a93", "#f1f3f9"),
    "indicateurs": ("INDICATEURS : définitions et résultats figés", "#1b6e3c", "#eef7f1"),
    "listes": ("LISTES DE MOTS : débats en séance", "#8a5a00", "#fdf6e8"),
}
TRACABILITE = ("identifiant_source", "url_source", "enregistrement_brut", "date_verification")


def _uniques_composees(modele) -> list[tuple[str, ...]]:
    groupes = [tuple(u) for u in modele._meta.unique_together]
    groupes += [
        tuple(c.fields)
        for c in modele._meta.constraints
        if isinstance(c, models.UniqueConstraint) and c.fields
    ]
    return groupes


def _ligne(champ) -> str:
    marques = []
    if champ.primary_key:
        marques.append("PK")
    if champ.is_relation:
        marques.append("FK")
    texte = f"{' '.join(marques)} {champ.name}".strip()
    if champ.is_relation:
        texte += f" → {champ.related_model.__name__}"
    if champ.unique and not champ.primary_key:
        texte += " (U)"
    if champ.null:
        texte += " ?"
    return texte


def _table(modele, couleur: str) -> str:
    champs = [f for f in modele._meta.concrete_fields]
    trace = all(any(f.name == t for f in champs) for t in TRACABILITE)
    lignes = [_ligne(f) for f in champs if not (trace and f.name in TRACABILITE)]
    for groupe in _uniques_composees(modele):
        lignes.append(f"U ({', '.join(groupe)})")
    if trace:
        lignes.append("+ traçabilité de la source")
    cellules = "".join(f'<TR><TD ALIGN="LEFT">{escape(ligne)}</TD></TR>' for ligne in lignes)
    nom = modele.__name__
    return (
        f'  {nom} [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3" '
        f'BGCOLOR="white"><TR><TD BGCOLOR="{couleur}"><FONT COLOR="white"><B>{nom}</B></FONT></TD></TR>'
        f"{cellules}</TABLE>>];"
    )


def generer_dot() -> str:
    sortie = [
        "// MCD complet de Veille démocratique, GÉNÉRÉ depuis les modèles Django : "
        "ne pas modifier à la main.",
        "// Régénérer après toute modification du modèle : python manage.py generer_mcd (dans backend/).",
        "digraph MCD {",
        '  graph [rankdir=LR, fontname="Helvetica", fontsize=12, nodesep=0.3, ranksep=1.1, labelloc=t,',
        '         label="Veille démocratique : modèle de données (généré depuis le code)\\n'
        "PK clé primaire · FK clé étrangère (→ table visée) · U unique · ? facultatif · "
        "+ traçabilité de la source : identifiant_source, url_source, "
        'enregistrement_brut (FK), date_verification"];',
        '  node  [shape=plaintext, fontname="Helvetica", fontsize=10];',
        '  edge  [fontname="Helvetica", fontsize=8, color="#666666", fontcolor="#444444", '
        "dir=both, arrowtail=none];",
    ]
    liens = []
    for app, (titre, couleur, fond) in CADRES.items():
        sortie += [
            f"  subgraph cluster_{app} {{",
            f'    label="{titre}"; style="rounded,filled"; '
            f'fillcolor="{fond}"; color="{couleur}"; fontsize=12;',
        ]
        for modele in sorted(apps.get_app_config(app).get_models(), key=lambda m: m.__name__):
            sortie.append("  " + _table(modele, couleur))
            for champ in modele._meta.concrete_fields:
                if not champ.is_relation or champ.name == "enregistrement_brut":
                    continue
                pointe = "tee" if champ.one_to_one else "crow"
                liens.append(
                    f"  {champ.related_model.__name__} -> {modele.__name__} "
                    f'[label="{champ.name}", arrowhead={pointe}{", style=dashed" if champ.null else ""}];'
                )
        sortie.append("  }")
    sortie += sorted(liens)
    sortie.append("}")
    return "\n".join(sortie) + "\n"


class Command(BaseCommand):
    help = "Génère le MCD complet (docs/mcd/mcd.dot, .svg, .png) à partir des modèles Django."

    def add_arguments(self, parser):
        parser.add_argument("--dot-seul", action="store_true", help="n'écrit que mcd.dot")

    def handle(self, *args, dot_seul=False, **options):
        source = DOSSIER / "mcd.dot"
        source.write_text(generer_dot(), encoding="utf-8")
        self.stdout.write(f"{source} écrit")
        if dot_seul:
            return
        if not shutil.which("dot"):
            raise CommandError("Graphviz (dot) est absent : mcd.svg et mcd.png ne sont pas produits")
        subprocess.run(["dot", "-Tsvg", str(source), "-o", str(DOSSIER / "mcd.svg")], check=True)
        subprocess.run(["dot", "-Tpng", "-Gdpi=100", str(source), "-o", str(DOSSIER / "mcd.png")], check=True)
        self.stdout.write("mcd.svg et mcd.png écrits")
