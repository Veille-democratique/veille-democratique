"""Lecture des sources externes du contrôle de véracité (verifications/verifier_externe.py, 07/11/2026)."""

import importlib.util
from pathlib import Path

_chemin = Path(__file__).resolve().parents[2] / "verifications" / "verifier_externe.py"
_spec = importlib.util.spec_from_file_location("verifier_externe", _chemin)
ve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ve)

WIKITEXTE = """| colspan=9 | '''[[XVIIe législature de la Cinquième République française|17e]]'''
|-
| rowspan=2 | [[Michel Barnier|Barnier]]
| [[Budget|Projet de loi de financement de la sécurité sociale pour {{date|2025}}]]
|
| align="right" | {{date|compact=oui|2|12|2024}}
| align="right" | {{date|compact=oui|2|12|2024-}} <br> {{date|compact=oui|2|12|2024-}}
| align="right" | {{date|compact=oui|4|12|2024-}}
|-
|Projet de loi de finances pour 2025<br>(CMP)
|
|3 fév. 2025
|3 fév.
|5 fév
|-
|Projet de loi de financement de la sécurité sociale ({{1e|partie}})
|
| align="right" |{{Date|8 décembre 2026}}<ref>{{Lien web |titre=Le 49.3 en 2026 |date=2026-12-08}}</ref>
| align="right" |
| align="right" |
|-
| colspan=9 bgcolor=#DDDDDD align=center | fin
"""


def test_wikipedia_deux_formats_de_date_et_annee_dans_le_titre():
    """Dates {{date|…}}, {{Date|…}} suivie d'un appel de note (révision du 09/12/2026) ou en texte selon
    les contributeurs ; « pour {{date|2025}} » n'est pas une date."""
    assert ve.compter_wikipedia(WIKITEXTE)[17] == {"engagements": 3, "motions_493": 3}


def test_fiche_statistique_an():
    texte = """Session 2025-2026     XVII législature
Motion de censure                                12                     23
Gouvernement sur un texte (art. 49                3                      8
"""
    assert ve.compter_fiche_an(texte) == {
        "motions": 23,
        "engagements": 8,
        "session": "2025-2026",
        "arret": "2026-09-30",
    }
    assert ve.compter_fiche_an("Gouvernement sur un texte (art. 49   -   -")["engagements"] == 0
