"""Reprise des propositions traitées en statut (migration listes 0009, 07/12/2026)."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.mark.django_db(transaction=True)
def test_reprise_du_booleen_traitee():
    executor = MigrationExecutor(connection)
    executor.migrate([("listes", "0008_propositions_traitees")])
    ancien = executor.loader.project_state([("listes", "0008_propositions_traitees")]).apps
    P = ancien.get_model("listes", "PropositionMot")
    P.objects.create(expression="a", liste="l", traitee=False)
    P.objects.create(expression="b", liste="l", traitee=True, decision="inscrite au registre")
    P.objects.create(expression="c", liste="l", traitee=True, decision="déjà au registre")
    P.objects.create(expression="d", liste="l", traitee=True, decision="écartée (administration)")
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())
    from listes.models import PropositionMot

    assert dict(PropositionMot.objects.values_list("expression", "statut")) == {
        "a": "propose", "b": "ajoute", "c": "ajoute", "d": "refuse",
    }  # fmt: skip
    PropositionMot.objects.all().delete()
