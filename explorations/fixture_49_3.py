"""Extrait de la base locale le brut réel d'un petit jeu d'épisodes du 49.3 et des motions de censure, pour le
test de bout en bout de la transformation (audit de qualité du 13/12/2026, B1) :

  cd backend && .venv/bin/python manage.py shell -c "exec(open('../explorations/fixture_49_3.py').read())"

Écrit backend/tests/donnees/brut_49_3.json : liste de {source, identifiant_source, contenu}, contenus tels
que collectés (votes nominatifs déjà retirés à la collecte). Épisodes retenus :
- 49.3 du 02/12/2024 sur le PLFSS 2025 (budgétaire) : motion adoptée (scrutin n° 519, seuil de 288 lu dans le
  scrutin, sièges vacants) et motion non votée ;
- 49.3 du 27/09/2023 sur la loi de programmation des finances publiques (non budgétaire) : motion rattachée
  à son scrutin par la méthode séquentielle (pas de référence de vote dans le dossier) ;
- motion spontanée (49.2) du 04/10/2024, scrutin n° 1 de la 17e législature.
"""

import json
from pathlib import Path

from collecte.models import EnregistrementBrut, Source

DOSSIERS = ["DLR5L17N50975", "DLR5L17N50588", "DLR5L16N48685", "DLR5L16N46346", "DLR5L17N50557"]
SCRUTINS = ["VTANR5L17V519", "VTANR5L16V2610", "VTANR5L17V1"]


def courants(source, cle):
    return EnregistrementBrut.objects.filter(source=source, est_courant=True, contenu__has_key=cle)


lignes = []
for b in courants(Source.AN_ACTEURS, "organe"):
    o = b.contenu["organe"]
    if o.get("codeType") == "ASSEMBLEE" and o.get("legislature") in ("16", "17"):
        lignes.append(b)
dossiers = courants(Source.AN_DOSSIERS, "dossierParlementaire")
for uid in DOSSIERS:
    archives = [b for b in dossiers if b.contenu["dossierParlementaire"]["uid"] == uid]
    lignes.append(max(archives, key=lambda b: b.identifiant_source))
for uid in SCRUTINS:
    lignes.append(courants(Source.AN_SCRUTINS, "scrutin").get(identifiant_source__endswith=f"/{uid}"))
sortie = Path("tests/donnees/brut_49_3.json")
sortie.write_text(json.dumps(
    [{"source": b.source, "identifiant_source": b.identifiant_source, "contenu": b.contenu} for b in lignes],
    ensure_ascii=False, indent=1,
) + "\n", encoding="utf-8")
print(f"{len(lignes)} objets bruts, {sortie.stat().st_size // 1024} Ko : {sortie}")
