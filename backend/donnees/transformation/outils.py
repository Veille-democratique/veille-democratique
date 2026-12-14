"""Constantes, rapport et fonctions de lecture du brut partagés par les étapes de la transformation."""

import datetime as dt
import logging
import re
from collections import Counter
from dataclasses import dataclass, field

from collecte.models import EnregistrementBrut

journal = logging.getLogger(__name__)


# début de la période du jalon 2 (axe C depuis 2010, décision du 08/11/2026)
DEBUT_JALON2 = dt.date(2010, 1, 1)


SOURCE_MEMBRES = "https://www.conseil-constitutionnel.fr/les-membres-depuis-1959"


TITRES_TRAITE = (
    "autorisant la ratification",
    "autorisant l'approbation",
    "autorisant l’approbation",
    "autorisant l’adhésion",
    "autorisant l'adhésion",
    "autorisant l'accession",
    "autorisant l’accession",
)


SANS_NUMERO_SITE_CC = (
    "Décision lue sur le site du Conseil (absente de CONSTIT), sans numéro de loi ; "
    "loi unique de même titre promulguée dans le mois"
)


SANS_NUMERO_CONSTIT = (
    "Numéro de la loi déférée absent de CONSTIT ; loi unique de même titre promulguée dans le mois"
)


FENETRE_VOTE_JOURS = (1, 10)  # écart admis entre engagement (ou dépôt) et vote d'une motion


MOIS = {
    m: i
    for i, m in enumerate(
        "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(), 1
    )
}


@dataclass
class Rapport:
    comptes: Counter = field(default_factory=Counter)
    alertes: list[str] = field(default_factory=list)

    def alerte(self, message: str):
        self.alertes.append(message)
        journal.warning(message)


def _normaliser_titre(titre: str) -> str:
    """Titre comparable : minuscules, sans « loi » initial ni « n° … du … » (titres du Sénat et de DOLE),
    tirets et espaces uniformisés."""
    t = re.sub(r"[\u2010-\u2015]", "-", titre.lower())
    t = re.sub(r"\s+", " ", t.replace("\u00a0", " ")).strip()
    return re.sub(r"^loi (organique )?(n° ?[\d-]+ du \d+(er)? \S+ \d{4} )?", "", t)


def _jour(valeur):
    return dt.date.fromisoformat(valeur[:10]) if valeur else None


def _trace(brut: EnregistrementBrut, identifiant: str, url: str = "") -> dict:
    return {
        "identifiant_source": identifiant,
        "url_source": url,
        "enregistrement_brut": brut,
        "date_verification": brut.derniere_collecte.date_collecte,
    }


def _url_ceta(legifrance: dict, decision: dict) -> str:
    """Adresse Légifrance d'une décision du Conseil d'État (fonds JADE), ou vide si JADE ne la publie pas."""
    cid = legifrance.get(
        (decision["numero"], decision["date_lecture"].isoformat() if decision["date_lecture"] else "")
    )
    return f"https://www.legifrance.gouv.fr/ceta/id/{cid}" if cid else ""


def _texte(valeur) -> str:
    """Champ texte AMO30 ; les valeurs absentes sont publiées comme {"@xsi:nil": "true"}."""
    return valeur.strip() if isinstance(valeur, str) else ""


def _siege(mandat: dict) -> int | None:
    p = (mandat.get("mandature") or {}).get("placeHemicycle")
    return int(p) if isinstance(p, str) and p.isdigit() else None


def _circonscription(mandat: dict) -> str:
    lieu = ((mandat.get("election") or {}).get("lieu")) or {}
    dep, num = _texte(lieu.get("departement")), _texte(lieu.get("numCirco"))
    if not dep:
        return ""
    return f"{dep} ({num}{'re' if num == '1' else 'e'})" if num else dep


def _mandat_a(sieges: list, jour: dt.date):
    """Mandat de député en cours à cette date (le plus récent s'il y en a plusieurs), ou None."""
    en_cours = [s for s in sieges if s[0] <= jour and (s[1] is None or s[1] >= jour)]
    return max(en_cours, key=lambda s: s[0]) if en_cours else None


def decouper_themes(texte: str) -> list[str]:
    """« Budget, Économie et finances, fiscalité, Société » → 3 thèmes : un morceau qui commence par une
    minuscule prolonge le thème précédent (« Économie et finances, fiscalité », « PME, commerce et
    artisanat »)."""
    themes: list[str] = []
    for morceau in (m.strip() for m in texte.split(",")):
        if not morceau:
            continue
        if themes and morceau[0].islower():
            themes[-1] = f"{themes[-1]}, {morceau}"
        else:
            themes.append(morceau)
    return themes


def _bruts(source: str, cle: str | None = None):
    qs = EnregistrementBrut.objects.filter(source=source, est_courant=True).select_related(
        "derniere_collecte"
    )
    if cle:
        qs = qs.filter(contenu__has_key=cle)
    return qs.iterator(chunk_size=2000)


def _par_uid_archive_recente(source: str, cle: str) -> dict[str, tuple[EnregistrementBrut, dict]]:
    """Dédoublonne les objets présents dans plusieurs archives AN : garde l'archive la plus récente."""
    meilleurs: dict[str, tuple[int, EnregistrementBrut, dict]] = {}
    for brut in _bruts(source, cle):
        archive = int(brut.identifiant_source.split("/")[0][1:]) if "/" in brut.identifiant_source else 0
        objet = brut.contenu[cle]
        uid = objet["uid"]
        if uid not in meilleurs or archive > meilleurs[uid][0]:
            meilleurs[uid] = (archive, brut, objet)
    return {uid: (b, o) for uid, (_, b, o) in meilleurs.items()}
