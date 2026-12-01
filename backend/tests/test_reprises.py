# ruff: noqa: E501
"""Dispositions censurées puis adoptées de nouveau (phase D, fiche 4 de docs/synthese/sources.md) : décisions DC
qui invoquent l'autorité d'une décision antérieure du Conseil constitutionnel. Phrases tirées du fonds CONSTIT."""

import pytest

from donnees import reprises as r


def test_reprise_jugee():
    t = (
        "Considérant que les requérants soutiennent que l'article 3 reprend une disposition censurée. "
        "Considérant qu'une telle disposition méconnaît l'autorité qui s'attache, en vertu de l'article 62 de la "
        "Constitution, à la décision du Conseil constitutionnel du 20 juillet 1988 ; qu'il suit de là que l'article 3 "
        "de la loi doit être déclaré non conforme à la Constitution."
    )
    x = r.lire(t)
    assert x["statut"] == "jugee" and x["decisions_citees"] == ["20 juillet 1988"]
    assert x["phrase"].startswith("Considérant qu'une telle disposition")


@pytest.mark.parametrize(
    ("texte", "citees"),
    [
        ("Considérant que les sénateurs soutiennent qu'en adoptant ces dispositions, le législateur a méconnu l'autorité qui s'attache à la décision du Conseil constitutionnel du 29 décembre 2013 susvisée ; que, selon eux, ces dispositions sont entachées d'incompétence.", ["29 décembre 2013"]),
        ("Selon les députés requérants, en adoptant les dispositions du paragraphe I de l'article 7, le législateur a méconnu l'autorité qui s'attache aux décisions du Conseil constitutionnel du 29 décembre 2012 et du 29 décembre 2013 mentionnées ci-dessus.", ["29 décembre 2012", "29 décembre 2013"]),
        ("Considérant que l'autorité de chose jugée attachée à la décision du Conseil constitutionnel du 22 octobre 1982 est limitée à la déclaration d'inconstitutionnalité visant certaines dispositions.", ["22 octobre 1982"]),
    ],
)  # fmt: skip
def test_reprise_invoquee(texte, citees):
    x = r.lire(texte)
    assert x["statut"] == "invoquee" and x["decisions_citees"] == citees


@pytest.mark.parametrize(
    "texte",
    [
        # chose jugée des juridictions, règle générale, portée de la saisine : pas une reprise
        "Considérant que la privation de liberté violerait l'autorité de la chose jugée et le principe non bis in idem.",
        "Considérant que l'autorité qui s'attache aux décisions du Conseil constitutionnel en vertu de l'article 62 de la Constitution ne limite pas la compétence des juridictions.",
        "la procédure ne peut être à nouveau mise en oeuvre, sauf à méconnaître l'autorité qui s'attache à la décision du Conseil constitutionnel conformément à l'article 62.",
    ],
)  # fmt: skip
def test_autres_sens_ecartes(texte):
    assert r.lire(texte) is None


def test_decision():
    xml = "<TEXTE><NUMERO>2013-685</NUMERO><DATE_DEC>2013-12-29</DATE_DEC><TITRE>Loi de finances  pour 2014</TITRE></TEXTE>"
    assert r.decision(xml) == {
        "numero": "2013-685",
        "date": "2013-12-29",
        "titre": "Loi de finances pour 2014",
    }


def test_api_reprises(client, db):
    from collecte.models import Collecte, EnregistrementBrut, Source

    c = Collecte.objects.create(source=Source.CONSTIT, url="https://x", nom_fichier="x", statut="ok")

    def brut(ident, nature, phrase):
        xml = f"<TEXTE><NATURE>{nature}</NATURE><NUMERO>{ident}</NUMERO><DATE_DEC>1989-07-08</DATE_DEC><TITRE>Loi</TITRE><CONTENU><p>{phrase}</p></CONTENU></TEXTE>"
        EnregistrementBrut.objects.create(
            source=Source.CONSTIT, identifiant_source=f"CONSTEXT{ident}", empreinte="0" * 64, contenu={"xml": xml},
            premiere_collecte=c, derniere_collecte=c,
        )  # fmt: skip

    jugee = "Considérant qu'une telle disposition méconnaît l'autorité qui s'attache, en vertu de l'article 62 de la Constitution, à la décision du Conseil constitutionnel du 20 juillet 1988 ;"
    brut("89-258", "DC", jugee)
    brut("2020-1", "QPC", jugee)  # QPC : hors liste
    brut("90-1", "DC", "Considérant que l'autorité de la chose jugée des juridictions est respectée.")
    r = client.get("/api/conseil-constitutionnel/reprises").json()
    assert [(x["numero"], x["statut"]) for x in r] == [("89-258", "jugee")]
    assert r[0]["url"].endswith("CONSTEXT89-258")
    assert client.get("/api/conseil-constitutionnel/reprises", {"statut": "invoquee"}).json() == []


def test_couper():
    assert r.couper("court") == "court"
    longue = "mot " * 300
    assert r.couper(longue).endswith("mot […]") and len(r.couper(longue)) <= 910
