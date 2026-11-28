"""Rubriques des tables : identité par intitulés normalisés (`cle`), parent en cascade (11/11/2026)."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("donnees", "0012_vider_rubriques")]
    operations = [
        migrations.AddField(
            model_name="rubriquetable", name="cle", field=models.TextField(default=""), preserve_default=False
        ),
        migrations.AlterField(model_name="rubriquetable", name="cle", field=models.TextField(unique=True)),
        migrations.AlterField(
            model_name="rubriquetable",
            name="chemin",
            field=models.TextField(
                help_text="Intitulés affichés, du niveau 2 vers le bas, séparés par « › »"
            ),
        ),
        migrations.AlterField(
            model_name="rubriquetable",
            name="parent",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="enfants",
                to="donnees.rubriquetable",
            ),
        ),
    ]
