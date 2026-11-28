"""Composition du Conseil (facteur confondant de H) : lecture de « où siégeaient » et fichier des membres."""

from donnees import composition_conseil as C


def test_seance_president_et_membres():
    texte = (
        "Jugé par le Conseil constitutionnel dans sa séance du 18&nbsp;janvier 2024, où siégeaient&nbsp;: "
        "M.&nbsp;Laurent FABIUS, Président, Mme Jacqueline GOURAULT, M. Alain JUPPÉ, Mmes Corinne LUQUIENS, "
        "Véronique MALBEC, MM. Jacques MÉZARD et François SÉNERS. Rendu public le 18 janvier 2024."
    )
    president, ff, membres = C.lire_seance(texte)
    assert (president, ff) == ("Laurent FABIUS", False)
    assert membres == [
        "Laurent FABIUS", "Jacqueline GOURAULT", "Alain JUPPÉ", "Corinne LUQUIENS", "Véronique MALBEC",
        "Jacques MÉZARD", "François SÉNERS",
    ]  # fmt: skip


def test_seance_sans_titre_et_faisant_fonction():
    sans_titre = "où siégeaient : Jean-Louis DEBRÉ, Président, M. Jacques BARROT et Mme Claire BAZY MALAURIE."
    assert C.lire_seance(sans_titre)[0] == "Jean-Louis DEBRÉ"
    ff = (
        "où siégeaient : M. Lionel JOSPIN, exerçant les fonctions de Président, Mme Claire BAZY MALAURIE "
        "et M. Michel PINAULT. Rendu public le 10 décembre 2018."
    )
    president, faisant_fonction, membres = C.lire_seance(ff)
    assert (president, faisant_fonction) == ("Lionel JOSPIN", True)
    assert membres == ["Lionel JOSPIN", "Claire BAZY MALAURIE", "Michel PINAULT"]
    assert C.lire_seance("Délibéré par le Conseil constitutionnel.") is None


def test_fichier_des_membres_et_noms_comparables():
    membres = C.membres_officiels()
    noms = {C.cle(m["nom"]) for m in membres}
    assert len(membres) == len(noms) == 33
    assert C.cle("François SÉNERS") in noms and C.cle("Valéry GISCARD d'ESTAING") in noms
    assert C.cle("Renaud DENOIX de SAINT MARC") in noms
    assert all(m["qualite"] in ("nomme", "de_droit") for m in membres)
    # page de chaque membre sur le site du Conseil (14/11/2026)
    assert all(m["page"].startswith("https://www.conseil-constitutionnel.fr/membres/") for m in membres)
    assert {m["nom"]: m["page"] for m in membres}["Laurent FABIUS"].endswith("/membres/laurent-fabius")
