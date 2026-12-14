"""Lot de calcul (audit du 13/12/2026, A2 ; décision du porteur du 14/12/2026).

Une ligne par exécution du calcul, avec ses collectes, au lieu de relier ces collectes à chaque résultat
(164 000 liens par nuit). Les lots existants sont repris sans perte : date du premier résultat, collectes
reliées à ses résultats. Réversible : le retour arrière recrée les liens par résultat depuis le lot.
"""

import uuid

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

LOTS = """
INSERT INTO indicateurs_lotcalcul (id, date_calcul)
SELECT lot, MIN(date_calcul) FROM indicateurs_resultatindicateur GROUP BY lot;
INSERT INTO indicateurs_lotcalcul_collectes (lotcalcul_id, collecte_id)
SELECT DISTINCT r.lot, l.collecte_id
FROM indicateurs_resultatindicateur r
JOIN indicateurs_resultatindicateur_collectes l ON l.resultatindicateur_id = r.id;
"""
LIENS_PAR_RESULTAT = """
INSERT INTO indicateurs_resultatindicateur_collectes (resultatindicateur_id, collecte_id)
SELECT r.id, c.collecte_id
FROM indicateurs_resultatindicateur r
JOIN indicateurs_lotcalcul_collectes c ON c.lotcalcul_id = r.lot;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("collecte", "0018_libelles_sources"),
        ("indicateurs", "0008_index_dernier_lot"),
    ]

    operations = [
        migrations.CreateModel(
            name="LotCalcul",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("date_calcul", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                (
                    "collectes",
                    models.ManyToManyField(
                        help_text="Collectes utilisées", related_name="+", to="collecte.collecte"
                    ),
                ),
            ],
        ),
        migrations.RunSQL(LOTS, reverse_sql=LIENS_PAR_RESULTAT),
        migrations.AlterField(
            model_name="resultatindicateur",
            name="lot",
            field=models.ForeignKey(
                db_column="lot",
                help_text="Exécution du calcul (résultats figés ensemble, collectes utilisées)",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="resultats",
                to="indicateurs.lotcalcul",
            ),
        ),
        migrations.RemoveField(model_name="resultatindicateur", name="collectes"),
    ]
