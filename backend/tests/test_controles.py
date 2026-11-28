import pytest

from donnees.controles import tous


@pytest.mark.django_db
def test_controles_sur_base_vide():
    rapport = tous()
    assert set(rapport) == {
        "lois_an_dole",
        "composition",
        "sessions",
        "motions",
        "engagements",
        "decisions",
        "corrections",
    }
    assert rapport["composition"]["taux_concordance"] is None
