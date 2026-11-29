"""Contexte d'un 49.3 ou d'une motion à sa date (phase C du plan du 29/11/2026, réponse du porteur : des
faits seuls, sans « soutiens » calculés).

- Gouvernement en place : organe AMO30 de type GOUVERNEMENT dont la période contient la date.
- Groupes qui ne se sont pas déclarés d'opposition : position publiée par l'AN pour chaque groupe
  (positionPolitique : « Majoritaire » ou « Minoritaire », article 19 du règlement de l'Assemblée), et leurs
  sièges à la date. Rien n'est calculé quand l'AN ne publie aucune position pour les groupes en place
  (17e législature) : le champ reste vide, jamais déduit.
"""

import datetime as dt
from bisect import bisect_right
from collections import defaultdict

from .models import AppartenanceGroupe, Gouvernement, GroupePolitique

HORS_OPPOSITION = {"Majoritaire", "Minoritaire"}


def nom_gouvernement(nom: str) -> str:
    """« LECORNU II » → « Lecornu II », « PHILIPPE 2 » → « Philippe II » (forme d'usage du nom publié)."""
    romains = {"1": "I", "2": "II", "3": "III", "4": "IV"}
    mots = []
    for m in nom.split():
        if m in romains:
            mots.append(romains[m])
        elif set(m) <= set("IVX"):
            mots.append(m)
        else:
            mots.append("-".join(p.capitalize() for p in m.split("-")))
    return " ".join(mots)


class Contexte:
    """Charge une fois les gouvernements et les appartenances, puis répond date par date."""

    def __init__(self):
        self.gouvernements = list(Gouvernement.objects.order_by("date_debut"))
        self._debuts = [g.date_debut for g in self.gouvernements]
        self.groupes = {g.pk: g for g in GroupePolitique.objects.all()}
        self.appartenances = defaultdict(list)  # groupe -> [(début, fin, acteur)]
        for gid, debut, fin, acteur in AppartenanceGroupe.objects.values_list(
            "groupe_id", "date_debut", "date_fin", "acteur"
        ):
            self.appartenances[gid].append((debut, fin, acteur))
        self._cache: dict[dt.date, dict] = {}

    def gouvernement(self, jour: dt.date) -> Gouvernement | None:
        i = bisect_right(self._debuts, jour) - 1
        if i < 0:
            return None
        g = self.gouvernements[i]
        return g if g.date_fin is None or g.date_fin >= jour else None

    def _effectif(self, gid: int, jour: dt.date) -> int:
        return len({a for d, f, a in self.appartenances[gid] if d <= jour and (f is None or f >= jour)})

    def a_la_date(self, jour: dt.date) -> dict:
        if jour not in self._cache:
            self._cache[jour] = self._calculer(jour)
        return self._cache[jour]

    def _calculer(self, jour: dt.date) -> dict:
        g = self.gouvernement(jour)
        en_place = {gid: n for gid in self.appartenances if (n := self._effectif(gid, jour))}
        # rien si l'AN ne publie la position d'aucun des groupes en place (17e législature)
        positions = {gid: self.groupes[gid].position for gid in en_place}
        publie = any(positions.values())
        hors = sorted(
            (gid for gid, p in positions.items() if p in HORS_OPPOSITION),
            key=lambda gid: -en_place[gid],
        )
        return {
            "gouvernement": nom_gouvernement(g.nom) if g else None,
            "gouvernement_uid": g.uid if g else None,
            "sieges_hors_opposition": sum(en_place[gid] for gid in hors) if publie else None,
            "groupes_hors_opposition": [self.groupes[gid].libelle_abrege for gid in hors] if publie else [],
        }
