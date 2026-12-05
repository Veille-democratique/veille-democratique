# ruff: noqa: E501
import pytest

from indicateurs import article44


def test_registre_coherent():
    vus = set()
    for r in article44.REGISTRE:
        assert r["alinea"] in (2, 3) and r["legislature"] in article44.LEGISLATURES
        assert all(u.startswith(f"CRSANR5L{r['legislature']}S") for u in r["seances"])
        assert r["dossier"].startswith(f"DLR5L{r['legislature']}N")
        assert r["date"] <= article44.CORPUS_JUSQUAU
        cle = (r["date"], r["dossier"])  # un recours par texte et par jour (réponse du porteur du 04/12/2026)
        assert cle not in vus
        vus.add(cle)


def test_comptes_par_legislature():
    c = {x["legislature"]: x for x in article44.comptes()}
    assert (c[15]["alinea_3"], c[16]["alinea_2"] + c[16]["alinea_3"], c[17]["alinea_2"]) == (1, 0, 5)


@pytest.mark.django_db
def test_api_article44(client):
    r = client.get("/api/article-44").json()
    assert r["recours"][0]["date"] >= r["recours"][-1]["date"]
    assert r["recours"][-1]["comptes_rendus"][0].endswith("/15/comptes-rendus/seance/CRSANR5L15S2021O1N309")
    assert len(r["comptes"]) == 3


def test_reperer_candidats(tmp_path):
    import zipfile

    from indicateurs.management.commands.reperer_article44 import candidats

    def cr(uid, jour, texte):
        return (
            f"<compteRendu><uid>{uid}</uid><dateSeance>{jour}000000</dateSeance><p>{texte}</p></compteRendu>"
        )

    z = tmp_path / "cr.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(
            "xml/compteRendu/CRSANR5L17S2027O1N090.xml",
            cr(
                "A",
                "20261203",
                "M. le ministre. En application de l’article 44, alinéa 2, de la Constitution, je m’oppose à l’examen.",
            ),
        )
        f.writestr(
            "xml/compteRendu/CRSANR5L17S2027O1N091.xml", cr("B", "20261203", "Un orateur parle du budget.")
        )
        f.writestr(
            "xml/compteRendu/CRSANR5L17S2026O1N100.xml",
            cr("C", "20260101", "En application de l’article 44, alinéa 3."),
        )
    res = list(candidats([z], "2026-11-30"))
    assert [c["uid"] for c in res] == ["CRSANR5L17S2027O1N090"]
