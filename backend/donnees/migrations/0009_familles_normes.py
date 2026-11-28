"""Familles de normes de C1 (docs/jalon2/jalon2-definitions.md, § 2 ; familles de H : décision du porteur du 08/11/2026)."""

from django.db import migrations

FAMILLES = [
    (1, "Libertés personnelles et publiques", True),
    (2, "Garanties pénales et procédurales", True),
    (3, "Égalité", True),
    (4, "Droits économiques", False),
    (5, "Droits sociaux et environnement", True),
    (6, "Organisation des pouvoirs", False),
    (7, "Norme non identifiée", False),
]


def creer(apps, schema_editor):
    FamilleNorme = apps.get_model("donnees", "FamilleNorme")
    for numero, libelle, dans_h in FAMILLES:
        FamilleNorme.objects.update_or_create(numero=numero, defaults={"libelle": libelle, "dans_h": dans_h})


class Migration(migrations.Migration):
    dependencies = [("donnees", "0008_jalon2_modele")]
    operations = [migrations.RunPython(creer, migrations.RunPython.noop)]
