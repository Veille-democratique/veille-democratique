"""Transformation des fiches HUDOC et HUDOC-EXEC en ArretCedh et ExecutionCedh (étape f, 17/12/2026).
Fiches tirées de l'essai réel du 17/12/2026 (GIE Kaufman et Broad, Regards Citoyens, J.M.B.)."""

import datetime as dt

import pytest

from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import cedh
from donnees.models import ArretCedh, ExecutionCedh
from donnees.transformation import Transformation

KAUFMAN = {
    "itemid": "001-253823",
    "docname": "AFFAIRE GIE KAUFMAN ET BROAD c. FRANCE",
    "appno": "23645/23",
    "judgementdate": "03/12/2026 00:00:00",
    "kpdate": "2026-12-03T00:00:00",
    "violation": "6;6-1",
    "nonviolation": "",
    "conclusion": "Violation de l'article 6 - Droit à un procès équitable (Article 6 - Procédure civile;"
    "Article 6-1 - Procès équitable);Dommage matériel - décision réservée (Article 41 - Dommage matériel)",
    "documentcollectionid2": "CASELAW;JUDGMENTS;CHAMBER;FRA;FRE",
    "languageisocode": "FRE",
    "ecli": "ECLI:CE:ECHR:2026:1203JUD002364523",
}
REGARDS = {
    **KAUFMAN,
    "itemid": "001-254048",
    "docname": "AFFAIRE REGARDS CITOYENS c. FRANCE",
    "appno": "1511/20",
    "judgementdate": "17/12/2026 00:00:00",
    "violation": "",
    "nonviolation": "10;10-1",
    "conclusion": "Non-violation de l'article 10 - Liberté d'expression",
}
JMB_FRE = {
    "execidentifier": "004-55364",
    "execappno": "9671/15",
    "execlanguage": "FRE",
    "execgroup": "MS",
    "execisclosed": "False",
    "execsupervision": "ENHA",
    "exectype": "L",
    "execfinaljudgmentdate": "2020-05-30T00:00:00",
    "execfinalresolutiondate": "0001-01-01T00:00:00",
    "execresolutionnumber": None,
    "execcmmeetingnumber": "1563;1531;1492;1451;1411;1383",
}


def test_arret_de_violation_ramene_a_l_article():
    a = cedh.lire_arret(KAUFMAN)
    assert a["categorie"] == "violation" and a["articles_violes"] == ["6"] and a["articles_non_violes"] == []
    assert a["date"] == dt.date(2026, 12, 3) and a["formation"] == "chambre" and a["langue"] == "FRE"
    assert a["numeros_requete"] == ["23645/23"] and not a["violation_conditionnelle"]


def test_non_violation_et_arret_mixte():
    assert cedh.lire_arret(REGARDS)["categorie"] == "non-violation"
    mixte = cedh.lire_arret({**KAUFMAN, "violation": "8;8-1", "nonviolation": "6;6-1;8-1"})
    assert mixte["categorie"] == "violation"  # D2
    assert mixte["articles_violes"] == ["8"] and mixte["articles_non_violes"] == ["6"]


def test_reglement_autre_et_formations():
    vide = {**KAUFMAN, "violation": "", "nonviolation": ""}
    assert cedh.lire_arret({**vide, "conclusion": "Radiation du rôle (Règlement amiable)"})["categorie"] == (
        "règlement ou radiation"
    )
    assert cedh.lire_arret({**vide, "conclusion": "Satisfaction équitable"})["categorie"] == "autre"
    gc = cedh.lire_arret({**KAUFMAN, "documentcollectionid2": "CASELAW;JUDGMENTS;GRANDCHAMBER;FRA"})
    comite = cedh.lire_arret({**KAUFMAN, "documentcollectionid2": "CASELAW;JUDGMENTS;COMMITTEE;FRA"})
    assert gc["formation"] == "grande chambre" and comite["formation"] == "comité"


def test_violation_conditionnelle():
    c = "Violation de l'article 3 - Interdiction de la torture (en cas de renvoi vers le pays d'origine)"
    assert cedh.lire_arret({**KAUFMAN, "violation": "3", "conclusion": c})["violation_conditionnelle"]


def _a(itemid, formation, date, requete="1/20"):
    return {"itemid": itemid, "formation": formation, "date": date, "numeros_requete": [requete]}


def test_statuts_d7():
    jour = dt.date(2026, 12, 17)
    arrets = [
        _a("ch-recent", "chambre", dt.date(2026, 12, 3), "1/20"),
        _a("ch-ancien", "chambre", dt.date(2026, 6, 1), "2/20"),
        _a("ch-renvoye", "chambre", dt.date(2025, 1, 1), "3/20"),
        _a("gc", "grande chambre", dt.date(2026, 3, 1), "3/20"),
        _a("comite", "comité", dt.date(2026, 12, 10), "4/20"),
        _a("ch-exec", "chambre", dt.date(2026, 11, 1), "5/20"),
    ]
    s = cedh.statuts(arrets, jour, definitifs={"ch-exec"})
    assert s["ch-recent"] == ("non définitif", None) and s["ch-ancien"] == ("définitif", None)
    assert s["ch-renvoye"] == ("renvoyé", "gc") and s["gc"] == ("définitif", None)
    assert s["comite"] == ("définitif", None) and s["ch-exec"] == ("définitif", None)


def test_execution_version_francaise():
    e = cedh.lire_execution([{**JMB_FRE, "execlanguage": "ENG", "execidentifier": "004-55363"}, JMB_FRE])
    assert e["identifiant_source"] == "004-55364" and e["surveillance"] == "soutenue" and not e["close"]
    assert e["date_definitive"] == dt.date(2020, 5, 30) and e["date_resolution_finale"] is None
    assert e["examens_comite"] == 6 and e["resolution_finale"] == "" and e["type_affaire"] == "L"
    assert cedh.lire_execution([]) is None


def _brut(source, identifiant, contenu):
    c = Collecte.objects.create(
        source=source, url="https://exemple.invalid/", nom_fichier="hudoc", statut="ok"
    )
    return EnregistrementBrut.objects.create(
        source=source,
        identifiant_source=identifiant,
        empreinte=identifiant,
        contenu=contenu,
        premiere_collecte=c,
        derniere_collecte=c,
    )


@pytest.mark.django_db
def test_etape_cree_les_arrets_et_l_execution():
    _brut(Source.CEDH_ARRETS, "flux", {"entrees": []})  # pas de colonnes : ignoré
    _brut(Source.CEDH_ARRETS, "001-253823", {"colonnes": {**KAUFMAN, "appno": "9671/15"}})
    _brut(Source.CEDH_ARRETS, "001-254048", {"colonnes": REGARDS})
    _brut(Source.CEDH_ARRETS, "001-9", {"absente": True})  # fiche introuvable : ignorée
    _brut(Source.CEDH_EXECUTION, "requete:9671/15", {"arret": "001-253823", "resultats": [JMB_FRE]})
    t = Transformation()
    t.arrets_cedh(aujourdhui=dt.date(2026, 12, 17))
    kaufman = ArretCedh.objects.get(identifiant_source="001-253823")
    assert kaufman.url_source == "https://hudoc.echr.coe.int/fre?i=001-253823"
    assert kaufman.statut == "définitif"  # date définitive donnée par HUDOC-EXEC
    assert ArretCedh.objects.get(identifiant_source="001-254048").statut == "non définitif"
    e = ExecutionCedh.objects.get()
    assert e.arret == kaufman and e.identifiant_source == "004-55364" and e.examens_comite == 6
    assert e.url_source == "https://hudoc.exec.coe.int/fre?i=004-55364"
    assert t.rapport.comptes["arrets_cedh"] == 2 and t.rapport.comptes["executions_cedh"] == 1


def test_tableaux_de_la_cour_versionnes():
    lignes = cedh.stats()
    annees = {x["annee"] for x in lignes}
    assert annees == set(range(2010, 2026))
    par = {(x["annee"], x["colonne"]): x["nombre"] for x in lignes}
    assert (par[(2025, "total")], par[(2025, "violation")], par[(2025, "non_violation")]) == (20, 10, 10)
    assert (par[(2010, "total")], par[(2010, "violation")]) == (42, 28)
    assert (2010, "2_3_conditionnelle") not in par and (2013, "2_3_conditionnelle") in par


def test_tableau_incoherent_refuse(tmp_path):
    f = tmp_path / "t.csv"
    f.write_text("annee;colonne;nombre;url_source\n2020;total;5;u\n2020;violation;3;u\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cedh.stats(f)


@pytest.mark.django_db
def test_etape_charge_les_tableaux():
    from donnees.models import StatCedhAnnuelle

    t = Transformation()
    t.arrets_cedh(aujourdhui=dt.date(2026, 12, 18))
    assert t.rapport.comptes["stats_cedh_annees"] == 16
    s = StatCedhAnnuelle.objects.get(annee=2024, colonne="total")
    assert s.nombre == 32 and s.url_source.endswith("stats-violation-2024-eng")
