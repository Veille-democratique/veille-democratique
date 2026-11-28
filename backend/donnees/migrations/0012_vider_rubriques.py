"""Rubriques des tables : vidées avant l'ajout de leur clé (migration suivante, 11/11/2026).

Les rubriques et les classements sont des faits reconstruits à chaque transformation : on les vide avant
d'ajouter la clé obligatoire."""

from django.db import migrations


def vider(apps, schema_editor):
    apps.get_model("donnees", "ClassementTable").objects.all().delete()
    apps.get_model("donnees", "CorrespondanceRubrique").objects.all().delete()
    RubriqueTable = apps.get_model("donnees", "RubriqueTable")
    RubriqueTable.objects.update(parent=None)
    RubriqueTable.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("donnees", "0011_version_regles_censure")]
    operations = [migrations.RunPython(vider, migrations.RunPython.noop)]
