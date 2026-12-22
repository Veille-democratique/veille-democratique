"""Chaîne des listes de mots lancée chaque semaine sur le poste (deploiement/poste/jalon3-hebdo.sh) : scripts
d'explorations/ qui produisent les occurrences importées en production (A1, audit de qualité du 14/12/2026).

Les expressions viennent du registre public (docs/jalon3/registre.json), comme dans les scripts : si une
expression citée ici sort du registre, le test le dira."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

EXPLORATIONS = Path(__file__).resolve().parents[2] / "explorations"


def _script(nom):
    if str(EXPLORATIONS) not in sys.path:
        sys.path.insert(0, str(EXPLORATIONS))  # cr_an_html et cr_senat importent cr_listes
    spec = importlib.util.spec_from_file_location(nom, EXPLORATIONS / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def cr_listes():
    return _script("cr_listes")


def test_une_occurrence_par_debut(cr_listes):
    """« dictature des juges » (I7) commence comme « dictature » (I8b) : une seule occurrence, la plus longue
    expression en tête, avec les deux listes et l'expression de chacune."""
    s = "Nous refusons la dictature des juges et la dictature."
    occ = cr_listes.occurrences(s)
    assert sorted(occ) == [s.index("dictature des"), s.rindex("dictature")]
    premiere = occ[s.index("dictature des")]
    assert s[s.index("dictature des") : premiere["fin"]] == "dictature des juges"
    assert premiere["expressions"][0] == "dictature des juges"
    assert premiere["listes"][0].startswith("I7") and any(x.startswith("I8b") for x in premiere["listes"])
    assert {k[:3]: e for k, (_, e) in premiere["par_liste"].items()} == {
        "I7 ": "dictature des juges",
        "I8b": "dictature",
    }
    derniere = occ[s.rindex("dictature")]
    assert [x[:3] for x in derniere["listes"]] == ["I8b"]


def test_une_expression_dans_deux_listes(cr_listes):
    """« khmers verts » : liste I8a et famille « militants écologistes », une seule occurrence."""
    [(debut, occ)] = cr_listes.occurrences("Ces Khmers verts veulent tout interdire.").items()
    assert debut == 4 and occ["expressions"] == ["khmers verts"]
    assert len(occ["listes"]) == 2 and any("écologistes" in x for x in occ["listes"])


def test_meme_regle_partout():
    """Assemblée en XML, Assemblée en pages HTML et Sénat : une seule fonction (trois copies avant le
    21/12/2026)."""
    listes, html, senat = _script("cr_listes"), _script("cr_an_html"), _script("cr_senat")
    s = "la dictature des juges et les khmers verts"
    assert html.occurrences(s) == listes.occurrences(s)
    assert [(liste, expr) for liste, expr, _ in senat.MOTIFS] == [
        (liste, expr) for liste, expr, _ in listes.MOTIFS
    ]


NS = "http://schemas.assemblee-nationale.fr/referentiel"


def _paragraphe(texte, acteur="", nom="", qualite="", grammaire="PAROLE_GENERIQUE"):
    return (
        f'<paragraphe id_acteur="{acteur}" code_grammaire="{grammaire}"><orateurs><orateur><nom>{nom}</nom>'
        f"<qualite>{qualite}</qualite></orateur></orateurs><texte>{texte}</texte></paragraphe>"
    )


def _seance(base, leg, uid, date, paragraphes):
    dossier = base / f"cr{leg}" / "x" / "xml" / "compteRendu"
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / f"{uid}.xml").write_text(
        f'<compteRendu xmlns="{NS}"><uid>{uid}</uid><metadonnees><dateSeance>{date}150000000</dateSeance>'
        f"</metadonnees><contenu>{''.join(paragraphes)}</contenu></compteRendu>",
        encoding="utf-8",
    )


def _json(chemin, contenu):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(contenu), encoding="utf-8")


def test_extraction_d_une_seance(tmp_path, cr_listes):
    """Extraction des comptes rendus XML : orateur (député d'après son mandat de groupe à la date, membre du
    Gouvernement d'après sa qualité, autre orateur), interruption, identifiant, extrait et position ; séance
    datée hors de sa législature écartée."""
    base = tmp_path / "an"
    _json(
        base / "amo30/json/organe/PO1.json",
        {"organe": {"uid": "PO1", "codeType": "GP", "libelleAbrev": "ABC"}},
    )
    mandat = {"typeOrgane": "GP", "dateDebut": "2024-07-18", "organes": {"organeRef": "PO1"}}
    _json(base / "amo30/json/acteur/PA1.json", {"acteur": {"uid": "PA1", "mandats": {"mandat": mandat}}})
    _seance(base, "17", "CRS1", "20250115", [
        _paragraphe("La séance est ouverte."),
        _paragraphe("Assez de cette dictature des juges !", acteur="PA1", nom="M. Dupont"),
        _paragraphe("Les khmers verts !", acteur="PA1", nom="M. Dupont", grammaire="INTERRUPTION_1_10"),
        _paragraphe("Je récuse le mot dictature.", nom="Mme Martin", qualite="ministre de la justice"),
        _paragraphe("La dictature, non.", acteur="PA9", nom="M. Durand"),
    ])  # fmt: skip
    # séance de la 15e législature rangée dans l'archive de la 17e : écartée
    _seance(base, "17", "CRS0", "20210201", [_paragraphe("dictature", acteur="PA1")])
    sortie = tmp_path / "occurrences.jsonl"
    cr_listes.extraire(str(base), str(sortie))
    lignes = [json.loads(x) for x in sortie.read_text(encoding="utf-8").splitlines()]
    debut = {1: len("Assez de cette "), 2: 4, 3: len("Je récuse le mot "), 4: 3}
    assert [(x["id"], x["categorie"], x["groupe"], x["interruption"]) for x in lignes] == [
        (f"CRS1-1-{debut[1]}", "député", "ABC", False),
        (f"CRS1-2-{debut[2]}", "député", "ABC", True),
        (f"CRS1-3-{debut[3]}", "Gouvernement", None, False),
        (f"CRS1-4-{debut[4]}", "autre orateur", None, False),
    ]
    juges = lignes[0]
    assert (
        juges["forme"] == "dictature des juges" and juges["acteur"] == "PA1" and juges["jour"] == "2025-01-15"
    )
    a, b = juges["position"]
    assert juges["extrait"][a:b] == "dictature des juges"
    assert lignes[2]["acteur"] == "" and lignes[2]["qualite"] == "ministre de la justice"


def test_decoupage_d_une_page_html(tmp_path):
    """Pages HTML de l'Assemblée (2010 à juin 2017) : paragraphes lus dans la zone du compte rendu, à partir
    du titre de présidence ; orateur en gras avec sa fiche, qualité en italique, orateur suivant gardé ;
    signature du service : fin du compte rendu."""
    html = _script("cr_an_html")
    page = tmp_path / "1.html"
    page.write_text(
        "<html><head><title>Assemblée nationale ~ Première séance du mardi 12 janvier 2016</title></head>"
        "<body>"
        '<p class="sommaire">Sommaire : dictature des juges</p>'
        "<!-- RSPEAK_START -->"
        '<h5 class="presidence">Présidence de M. Claude Bartolone</h5>'
        '<a name="P1"></a><p><b><a href="/tribun/fiches_id/1234.asp">M. Jean Dupont</a></b>. '
        "Voilà la dictature des juges.</p>"
        "<p>Et encore une fois.</p>"
        '<a name="P2"></a><p><b>Mme Anne Martin</b>, <i>garde des sceaux</i>. Je ne le crois pas.</p>'
        "<p>Le Directeur du service du compte rendu de la séance</p>"
        "<p>Après la signature.</p>"
        "<!-- RSPEAK_STOP --></body></html>",
        encoding="utf-8",
    )
    jour, pars = html.seance(page)
    assert jour == "2016-01-12"
    assert [(p["gras"], p["fiche"], p["qualite"], p["texte"], p["ancre"]) for p in pars] == [
        ("M. Jean Dupont", "1234", "", "Voilà la dictature des juges.", "P1"),
        ("M. Jean Dupont", "1234", "", "Et encore une fois.", "P1"),
        ("Mme Anne Martin", "", "garde des sceaux", "Je ne le crois pas.", "P2"),
    ]
    assert html.membre_gouvernement(pars[2]["qualite"])


def test_scripts_sans_erreur_de_logique():
    """Garde-fou de la CI sur les scripts de la chaîne (règles F et B de ruff : noms inconnus, imports
    inutiles, pièges courants), en attendant une étape dédiée dans le flux de la CI."""
    ruff = Path(sys.executable).with_name("ruff")
    assert ruff.exists(), "ruff doit être installé à côté de Python (dépendance de développement et de la CI)"
    scripts = sorted(str(f) for f in EXPLORATIONS.glob("cr_*.py"))
    r = subprocess.run(
        [
            str(ruff),
            "check",
            "--no-cache",
            "--isolated",
            "--select",
            "F,B",
            "--target-version",
            "py314",
            *scripts,
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout
