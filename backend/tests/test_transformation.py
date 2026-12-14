"""Règles de transformation brut → faits (cas réels relevés dans docs/sources/)."""

import datetime as dt

import pytest

from donnees import an
from donnees.models import DecisionCC, Loi
from donnees.transformation import Transformation
from donnees.transformation.outils import _normaliser_titre

T = Transformation


@pytest.mark.parametrize(
    ("solution", "issue", "reserves", "annexe"),
    [
        ("Conformité", DecisionCC.Issue.CONFORMITE, False, ""),
        ("Non conformité partielle - réserve", DecisionCC.Issue.NC_PARTIELLE, True, ""),
        (
            "Non conformité partielle - réserve - déclassement organique",
            DecisionCC.Issue.NC_PARTIELLE,
            True,
            "",
        ),
        ("Non conformité totale", DecisionCC.Issue.NC_TOTALE, False, ""),
        # totale par défaut, partielle selon le dispositif (décision du porteur du 13/11/2026)
        ("Non conformité de date à date", DecisionCC.Issue.NC_TOTALE, False, ""),
        ("Irrecevabilité", DecisionCC.Issue.AUTRE, False, "irrecevabilité"),
        ("Incompétence pour statuer", DecisionCC.Issue.AUTRE, False, "incompétence pour statuer"),
    ],
)
def test_classer_solution(solution, issue, reserves, annexe):
    c = T.classer_solution(solution)
    assert (c["issue_principale"], c["reserves"], c["annexe"]) == (issue, reserves, annexe)


def test_classer_solution_modificateurs():
    c = T.classer_solution("Non conformité partielle - effet différé - réserve")
    assert c["effet_differe"] and c["reserves"] and not c["declassement_organique"]


@pytest.mark.parametrize(
    ("code", "titre", "nature"),
    [
        ("6", "autorisant la ratification de la convention…", Loi.Nature.TRAITE),
        ("1", "autorisant l’approbation de l’accord entre…", Loi.Nature.TRAITE),  # 18 cas en 15e-17e
        ("1", "relative à la croissance et la transformation des entreprises", Loi.Nature.ORDINAIRE),
        ("5", "organique relative…", Loi.Nature.ORGANIQUE),
        ("4", "de financement rectificative de la sécurité sociale pour 2023", Loi.Nature.FINANCEMENT_SS),
        ("21", "de finances rectificative pour 2017", Loi.Nature.FINANCES),
        ("7", "constitutionnelle…", Loi.Nature.CONSTITUTIONNELLE),
    ],
)
def test_nature_loi(code, titre, nature):
    assert T.nature_loi(code, titre) == nature


def test_dole():
    titre = "LOI n° 2021-695 du 1er juin 2021 tendant à prévenir les usages dangereux du protoxyde d'azote"
    assert T.date_titre_dole(titre) == dt.date(2021, 6, 1)
    assert T.nature_loi_dole("LOI organique n° 2020-365 du 30 mars 2020 d'urgence") == Loi.Nature.ORGANIQUE


def test_normaliser_titre_hadopi():
    # CONSTIT (2020-798 DC) cite « Loi modifiant la loi n° 2010‑838 » (tiret insécable U+2011)
    assert _normaliser_titre("Loi modifiant la loi n° 2010‑838 du 23 juillet 2010") == _normaliser_titre(
        "modifiant la loi n° 2010-838 du 23 juillet 2010"
    )


def test_engagement_49_3_et_declaration_50_1():
    eng = {"codeActe": "AN21-DGVT", "typeDeclaration": {"fam_code": "Art.49.3"}}
    decl_50_1 = {"codeActe": "AN21-DGVT", "typeDeclaration": {"fam_code": "Art.50.1"}}
    assert an.est_engagement_493(eng) and not an.est_engagement_493(decl_50_1)
    assert an.numero_texte("DECLANR5L16B0950-N0") == an.numero_texte("DECLANR5L16B0950") == "DECLANR5L16B0950"


def test_liens_sources_an_et_legifrance():
    from donnees import an

    assert (
        an.url_dossier("17", "DLR5L17N52422")
        == "https://www.assemblee-nationale.fr/dyn/17/dossiers/DLR5L17N52422"
    )
    assert an.url_scrutin(15, "1") == "https://www.assemblee-nationale.fr/dyn/15/scrutins/1"
    assert an.url_legifrance("JORFTEXT000043168354") == (
        "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000043168354"
    )


def test_verifier_liens_classe_les_reponses(monkeypatch):
    from donnees.management.commands import verifier_liens as v

    class Reponse:
        def __init__(self, code, texte=""):
            self.status_code, self.text = code, texte

    class Session:
        def head(self, url, **kw):
            return Reponse({"https://ok.fr/": 200, "https://www.legifrance.gouv.fr/x": 403}.get(url, 404))

        def get(self, url, **kw):
            if "#" in url:
                return Reponse(200, '<h3 id="article_49">')
            return self.head(url)

    s = Session()
    assert v.verifier("https://ok.fr/", s)[0] == "ok"
    assert v.verifier("https://absent.fr/", s)[0] == "casse"
    assert v.verifier("https://www.legifrance.gouv.fr/x", s)[0] == "non_verifiable"
    assert v.verifier("https://cc.fr/c#article_49", s)[0] == "ok"
    assert v.verifier("https://cc.fr/c#article_99", s)[0] == "casse"


def test_verifier_liens_erreur_passagere_retentee(monkeypatch):
    """Revue n° 2, M2 : 503 puis 200 → valide ; 503 deux fois → cassé ; Légifrance en 429 → non vérifiable."""
    from django.core.management import call_command

    from donnees.management.commands import verifier_liens as v

    reponses = {
        "https://a.fr/": [503, 200],
        "https://b.fr/": [503, 503],
        "https://www.legifrance.gouv.fr/y": [429],
    }

    class Reponse:
        def __init__(self, code):
            self.status_code, self.text = code, ""

    class Session:
        headers = {}

        def head(self, url, **kw):
            codes = reponses[url]
            return Reponse(codes.pop(0) if len(codes) > 1 else codes[0])

        get = head

    monkeypatch.setattr(v.requests, "Session", Session)
    monkeypatch.setattr(v, "DELAI_NOUVEL_ESSAI", 0)
    monkeypatch.setattr(v, "liens_du_site", lambda: {u: "test" for u in reponses})
    import io
    import json

    sortie = io.StringIO()
    with pytest.raises(SystemExit):
        call_command("verifier_liens", "--json", stdout=sortie)
    r = json.loads(sortie.getvalue())
    assert [x["url"] for x in r["ok"]] == ["https://a.fr/"]
    assert [x["url"] for x in r["casse"]] == ["https://b.fr/"] and "deux essais" in r["casse"][0]["detail"]
    assert [x["url"] for x in r["non_verifiable"]] == ["https://www.legifrance.gouv.fr/y"]


def test_liens_des_fichiers_garde_les_parentheses(tmp_path):
    from donnees.management.commands import verifier_liens as v

    f = tmp_path / "credits.ts"
    f.write_text(
        "source: 'https://commons.wikimedia.org/wiki/File:Conseil_constitutionnel,_Paris_(2011).jpg',"
    )
    assert list(v.liens_des_fichiers([f])) == [
        "https://commons.wikimedia.org/wiki/File:Conseil_constitutionnel,_Paris_(2011).jpg"
    ]


def test_decouper_themes_du_senat():
    """Trois thèmes du Sénat contiennent une virgule (docs/sources/senat_themes.md)."""
    from donnees.transformation.outils import decouper_themes

    assert decouper_themes("Budget, Économie et finances, fiscalité, Société") == [
        "Budget",
        "Économie et finances, fiscalité",
        "Société",
    ]
    assert decouper_themes("PME, commerce et artisanat, Recherche, sciences et techniques") == [
        "PME, commerce et artisanat",
        "Recherche, sciences et techniques",
    ]
    assert decouper_themes("") == []


def test_csv_du_senat(tmp_path):
    from collecte.extraction import objets_csv_senat

    chemin = tmp_path / "promulguees.csv"
    chemin.write_bytes(
        "Titre;Numéro de la loi;URL du dossier;Thèmes\n"
        '"loi RIPOST";"2026-798";"http://www.senat.fr/d.html";"Police et sécurité, Société"\n'
        '"sans numéro";"";"";"Justice"\n'.encode("latin-1")
    )
    [(numero, contenu)] = list(objets_csv_senat(chemin))
    assert numero == "2026-798" and contenu["Thèmes"] == "Police et sécurité, Société"


@pytest.mark.django_db
def test_themes_casse_differente_et_lien_https():
    """Revue n° 4 (M4, M5) : un libellé proche d'un thème existant ne fait pas échouer la transformation."""
    import datetime as dt

    from django.utils import timezone

    from collecte.models import Collecte, EnregistrementBrut, Source
    from donnees.models import Loi, LoiTheme, Theme
    from donnees.transformation import Transformation

    c = Collecte.objects.create(source=Source.SENAT_PROMULGUEES, url="u", nom_fichier="p.csv", statut="ok")
    t = {"enregistrement_brut": None, "date_verification": timezone.now(), "identifiant_source": "x"}
    for numero, themes in (("2024-1", "Société, Justice"), ("2024-2", "société")):
        b = EnregistrementBrut.objects.create(
            source=Source.SENAT_PROMULGUEES,
            identifiant_source=numero,
            empreinte=numero,
            premiere_collecte=c,
            derniere_collecte=c,
            contenu={"Thèmes": themes, "URL du dossier": "http://www.senat.fr/d.html"},
        )
        t["enregistrement_brut"] = b
        Loi.objects.create(
            numero=numero, date_promulgation=dt.date(2024, 1, 1), titre="t", nature="ordinaire", **t
        )
    tr = Transformation()
    tr.themes()
    assert sorted(Theme.objects.values_list("slug", flat=True)) == ["justice", "societe"]
    assert LoiTheme.objects.filter(theme__slug="societe").count() == 2
    assert set(LoiTheme.objects.values_list("url_source", flat=True)) == {"https://www.senat.fr/d.html"}


@pytest.mark.django_db
def test_transformation_annulee_si_une_etape_echoue(monkeypatch):
    """Une étape qui échoue annule toute la reconstruction : les faits de la veille restent en base."""
    from donnees.models import Correction
    from donnees.transformation import transformer

    Correction.objects.create(
        entite="Loi",
        identifiant="2024-1",
        champ="titre",
        valeur_source="a",
        valeur_retenue="b",
        justification="Automatique : essai",
    )

    def panne(self):
        raise RuntimeError("panne simulée")

    monkeypatch.setattr(Transformation, "legislatures", panne)
    with pytest.raises(RuntimeError, match="panne simulée"):
        transformer()
    assert Correction.objects.filter(justification="Automatique : essai").exists()


def test_registre_des_etapes_complet():
    """Audit A1 (13/12/2026) : chaque étape de ETAPES existe, et les faits déclarés par les étapes sont
    exactement ceux que la transformation supprime avant de les recréer (FAITS_RECONSTRUITS)."""
    from donnees.transformation import ETAPES, FAITS_RECONSTRUITS

    assert all(callable(getattr(Transformation, nom, None)) for nom, _ in ETAPES)
    declares = [m for _, faits in ETAPES for m in faits]
    assert len(declares) == len(set(declares))
    assert set(declares) == set(FAITS_RECONSTRUITS)


def test_chaque_etape_ne_cree_que_les_faits_declares():
    """Lecture du code des étapes (et des méthodes qu'elles appellent) : un fait créé par une étape sans
    figurer dans sa déclaration, ni dans celle d'une étape antérieure, fait échouer le test."""
    import ast
    import inspect
    import textwrap

    from donnees.transformation import ETAPES, FAITS_RECONSTRUITS

    noms = {m.__name__ for m in FAITS_RECONSTRUITS}

    def crees(methode, vus):
        if methode in vus:
            return set()
        vus.add(methode)
        trouves = set()
        arbre = ast.parse(textwrap.dedent(inspect.getsource(getattr(Transformation, methode))))
        for n in ast.walk(arbre):
            if not isinstance(n, ast.Call):
                continue
            f = n.func
            if isinstance(f, ast.Name) and f.id in noms:
                trouves.add(f.id)
            elif isinstance(f, ast.Attribute):
                if f.attr in ("bulk_create", "create", "get_or_create", "update_or_create"):
                    if isinstance(f.value, ast.Attribute) and isinstance(f.value.value, ast.Name):
                        if f.value.value.id in noms:
                            trouves.add(f.value.value.id)
                elif (
                    isinstance(f.value, ast.Name) and f.value.id == "self" and hasattr(Transformation, f.attr)
                ):
                    if inspect.isfunction(getattr(Transformation, f.attr)):
                        trouves |= crees(f.attr, vus)
        return trouves

    deja = set()
    for nom, faits in ETAPES:
        deja |= {m.__name__ for m in faits}
        assert crees(nom, set()) <= deja, nom
