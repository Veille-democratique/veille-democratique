"""Transformation du brut courant en faits (feuille de route, étape 5).

Principe : les faits sont une fonction du brut courant. Chaque exécution reconstruit l'ensemble
des faits dans une transaction (suppression puis recréation), ce qui garantit qu'aucun fait ne
survit à une correction de la source. Les corrections automatiques sont réenregistrées à chaque
exécution ; les corrections saisies à la main (préfixe de justification « Manuelle ») sont conservées.

Les règles appliquées sont celles validées lors des inspections (docs/sources/*.md).
"""

import datetime as dt
import logging
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils.text import slugify

from collecte import legifrance as api_legifrance
from collecte import site_cc as site_cc_collecte
from collecte.models import EnregistrementBrut, Source

from . import (
    actes,
    an,
    c5,
    composition_conseil,
    correspondance,
    decisions_historiques,
    dissolutions,
    historique49,
    lois_anciennes,
    nominations_conseil,
    ordonnances,
    qpc,
    regimes,
    revisions,
    site_cc,
    tables_cc,
    titres_jo,
)
from . import legifrance as historique
from .censures import MOTIFS_MODELE, REGLES_VERSION, censures, normaliser
from .models import (
    ActeRegimeException,
    ActeStructurant,
    AppartenanceGroupe,
    AppartenanceGroupeSenat,
    ArticleLoiOrdonnances,
    Censure,
    ClassementCensure,
    ClassementTable,
    Correction,
    CorrespondanceRubrique,
    DecisionCC,
    DecisionHistoriqueCC,
    DecisionReferendumCC,
    DecretDissolution,
    DecretRevision,
    Depute,
    DispositionCensuree,
    DossierLegislatif,
    Engagement493,
    EngagementHistorique,
    EtapeRevision,
    FamilleNorme,
    Gouvernement,
    GroupementDissous,
    GroupePolitique,
    GroupeSenat,
    Legislature,
    LibelleGroupeSenat,
    Loi,
    LoiCiteeQPC,
    LoiTheme,
    MembreConseil,
    ModeRattachement,
    ModificationActe,
    MotionCensure,
    MotionHistorique,
    NominationConseil,
    Ordonnance,
    PresenceDecision,
    RecoursDissolution,
    RubriqueTable,
    SaisineDC,
    Scrutin,
    ScrutinGroupe,
    Senateur,
    Session,
    TexteRevision,
    Theme,
    TitreJournalOfficiel,
    VoteCommissionNomination,
)
from .normes import norme_principale
from .sessions import annee_parlementaire, bornes_session_ordinaire, type_session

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


# Faits supprimés puis recréés à chaque transformation, dans cet ordre (dépendances d'abord)
FAITS_RECONSTRUITS = (
    # historique du 49.3 et des motions depuis 1958 (phase E, fiche 5, 30/11/2026)
    MotionHistorique,
    EngagementHistorique,
    # décisions DC avant la 12e législature (phase E, fiche 7, 01/12/2026)
    DecisionHistoriqueCC,
    Gouvernement,  # contexte des 49.3 et des motions (phase C, 29/11/2026)
    VoteCommissionNomination,  # votes des commissions sur ces nominations (05/12/2026)
    NominationConseil,  # nominations au Conseil constitutionnel (étude du 05/12/2026)
    # ordonnances de l'article 38 (phase D, fiche 2, 29/11/2026)
    Ordonnance,
    # régimes d'exception (phase D, fiche 3, 30/11/2026)
    ActeRegimeException,
    # registre des actes structurants (étude du 05/12/2026)
    ModificationActe,
    ActeStructurant,
    TitreJournalOfficiel,  # titres du Journal officiel (06/12/2026)
    # révisions de la Constitution et référendums (étude du 11/12/2026)
    EtapeRevision,
    TexteRevision,
    DecretRevision,
    DecisionReferendumCC,
    ArticleLoiOrdonnances,
    # dissolutions administratives (phase D, 29/11/2026)
    RecoursDissolution,
    GroupementDissous,
    DecretDissolution,
    # jalon 2 : faits dérivés des décisions et des lois, reconstruits avec elles
    LoiCiteeQPC,
    SaisineDC,
    ClassementCensure,
    CorrespondanceRubrique,
    DispositionCensuree,
    Censure,
    ClassementTable,
    PresenceDecision,
    RubriqueTable,
    LoiTheme,
    Theme,
    MotionCensure,
    Engagement493,
    DecisionCC,
    ScrutinGroupe,
    Scrutin,
    Loi,
    DossierLegislatif,
    AppartenanceGroupe,
    Depute,
    GroupePolitique,
    # composition du Sénat (23/11/2026)
    AppartenanceGroupeSenat,
    LibelleGroupeSenat,
    Senateur,
    GroupeSenat,
)


class Transformation:
    def __init__(self):
        self.rapport = Rapport()
        self.sessions: dict[tuple[str, str], Session] = {}
        self.regles_censures: dict[tuple[int, int], tuple] = {}  # (décision, rang) -> norme des règles
        # décision -> (rang, raisonnement) des censures au fond
        self.segments_fond: dict[int, list[tuple[int, str]]] = defaultdict(list)
        self.api_legifrance = None  # réponses gardées de l'API Légifrance, lues hors ligne à la demande
        self.codes_legifrance: dict = {}
        self.senat: dict[str, tuple] = {}  # numéro -> (brut, date de promulgation)
        self.seances: dict = {}  # ECLI → séance lue dans « où siégeaient » (composition du Conseil)
        self.loi_def_dc: list[tuple] = []  # (brut, décision XML, numéro, date, LOI_DEF) : DC depuis 1959
        self.senat_par_date: dict[str, list[str]] = defaultdict(list)

    @property
    def debut_15e(self) -> dt.date:
        lg = self.legs.get(15)
        return lg.date_debut if lg else dt.date.max

    # ---------- référentiels ----------

    def legislatures(self):
        for brut in _bruts(Source.AN_ACTEURS, "organe"):
            o = brut.contenu["organe"]
            if o.get("codeType") == "ASSEMBLEE" and o.get("legislature"):
                vd = o.get("viMoDe") or {}
                Legislature.objects.update_or_create(
                    numero=int(o["legislature"]),
                    defaults={"date_debut": _jour(vd.get("dateDebut")), "date_fin": _jour(vd.get("dateFin"))},
                )
        self.legs = {lg.numero: lg for lg in Legislature.objects.all()}
        self.rapport.comptes["legislatures"] = len(self.legs)

    def legislature_a_la_date(self, jour: dt.date) -> Legislature | None:
        """Législature en cours à cette date ; entre deux législatures : la législature sortante."""
        candidates = [lg for lg in self.legs.values() if lg.date_debut <= jour]
        return max(candidates, key=lambda lg: lg.date_debut) if candidates else None

    def session(self, jour: dt.date) -> Session:
        cle = (annee_parlementaire(jour), type_session(jour))
        if cle not in self.sessions:
            debut, fin = bornes_session_ordinaire(cle[0])
            bornes = {"date_debut": debut, "date_fin": fin} if cle[1] == "ordinaire" else {}
            self.sessions[cle], _ = Session.objects.update_or_create(
                annee_parlementaire=cle[0], type=cle[1], defaults=bornes
            )
        return self.sessions[cle]

    def gouvernements(self):
        """Gouvernements publiés par l'AN (AMO30), avec leurs dates (phase C, 29/11/2026)."""
        objets = []
        for brut in _bruts(Source.AN_ACTEURS, "organe"):
            o = brut.contenu["organe"]
            vd = o.get("viMoDe") or {}
            if o.get("codeType") != "GOUVERNEMENT" or not vd.get("dateDebut"):
                continue
            objets.append(
                Gouvernement(
                    uid=o["uid"],
                    nom=o.get("libelleAbrege") or o.get("libelle") or "",
                    date_debut=_jour(vd["dateDebut"]),
                    date_fin=_jour(vd.get("dateFin")),
                    **_trace(brut, o["uid"]),
                )
            )
        Gouvernement.objects.bulk_create(objets)
        self.rapport.comptes["gouvernements"] = len(objets)

    # ---------- groupes et composition (AMO30) ----------

    def groupes(self):
        objets = []
        for brut in _bruts(Source.AN_ACTEURS, "organe"):
            o = brut.contenu["organe"]
            if o.get("codeType") != "GP":
                continue
            vd = o.get("viMoDe") or {}
            objets.append(
                GroupePolitique(
                    uid=o["uid"],
                    libelle=o.get("libelle") or "",
                    libelle_abrege=o.get("libelleAbrev") or "",
                    couleur=(o.get("couleurAssociee") or "")[:7],
                    date_debut=_jour(vd.get("dateDebut")),
                    date_fin=_jour(vd.get("dateFin")),
                    legislature=self.legs.get(int(o["legislature"])) if o.get("legislature") else None,
                    position=o.get("positionPolitique") or "",
                    **_trace(brut, o["uid"]),
                )
            )
        GroupePolitique.objects.bulk_create(objets)
        self.grp = {g.uid: g for g in GroupePolitique.objects.all()}
        self.rapport.comptes["groupes"] = len(objets)

        qualites = {"Membre": "membre", "Membre apparenté": "apparente", "Député non-inscrit": "non_inscrit"}
        apps, deputes = [], []
        for brut in _bruts(Source.AN_ACTEURS, "acteur"):
            a = brut.contenu["acteur"]
            uid = a["uid"]["#text"] if isinstance(a["uid"], dict) else a["uid"]
            mandats = an.liste((a.get("mandats") or {}).get("mandat"))
            # Mandats de député : siège (placeHemicycle, publié pour une partie seulement des mandats) et
            # circonscription (election.lieu)
            sieges = [
                (_jour(m["dateDebut"]), _jour(m.get("dateFin")), _siege(m), _circonscription(m))
                for m in mandats
                if m.get("typeOrgane") == "ASSEMBLEE" and m.get("dateDebut")
            ]
            if sieges:
                ident = ((a.get("etatCivil") or {}).get("ident")) or {}
                deputes.append(
                    Depute(
                        uid=uid,
                        civilite=_texte(ident.get("civ")),
                        prenom=_texte(ident.get("prenom")),
                        nom=_texte(ident.get("nom")),
                        nom_tri=_texte(ident.get("alpha")),
                        **_trace(brut, uid, f"https://www.assemblee-nationale.fr/dyn/deputes/{uid}"),
                    )
                )
            for m in mandats:
                mandat = _mandat_a(sieges, _jour(m["dateDebut"])) if m.get("dateDebut") else None
                qualite = (m.get("infosQualite") or {}).get("codeQualite")
                ref = (m.get("organes") or {}).get("organeRef")
                groupe = self.grp.get(ref) if isinstance(ref, str) else None
                if (
                    m.get("typeOrgane") != "GP"
                    or qualite not in qualites
                    or not groupe
                    or not m.get("dateDebut")
                ):
                    continue  # la présidence d'un groupe double l'appartenance : non comptée
                apps.append(
                    AppartenanceGroupe(
                        acteur=uid,
                        groupe=groupe,
                        qualite=qualites[qualite],
                        date_debut=_jour(m["dateDebut"]),
                        date_fin=_jour(m.get("dateFin")),
                        place_hemicycle=mandat[2]
                        if (mandat := _mandat_a(sieges, _jour(m["dateDebut"])))
                        else None,
                        circonscription=mandat[3] if mandat else "",
                        **_trace(brut, m.get("uid") or uid),
                    )
                )
        AppartenanceGroupe.objects.bulk_create(apps, batch_size=2000)
        Depute.objects.bulk_create(deputes, batch_size=2000)
        self.rapport.comptes["appartenances"] = len(apps)
        self.rapport.comptes["deputes"] = len(deputes)

    # ---------- composition du Sénat (base des sénateurs) ----------

    # Appartenance sans date de début publiée (anciennes, encore actives en 2017-2020 : P. Adnot, Y. Collin…)
    DEBUT_NON_PUBLIE = dt.date(1900, 1, 1)

    def composition_senat(self):
        groupes, libelles = [], []
        for brut in _bruts(Source.SENAT_SENATEURS, "code"):
            g = brut.contenu
            groupes.append(
                GroupeSenat(
                    code=g["code"], abrege=g["abrege"], libelle=g["libelle"], **_trace(brut, g["code"])
                )
            )
        GroupeSenat.objects.bulk_create(groupes)
        grp = {g.code: g for g in GroupeSenat.objects.all()}
        for brut in _bruts(Source.SENAT_SENATEURS, "code"):
            for x in brut.contenu["libelles"]:
                if x["debut"]:
                    libelles.append(
                        LibelleGroupeSenat(
                            groupe=grp[brut.contenu["code"]],
                            date_debut=_jour(x["debut"]),
                            date_fin=_jour(x["fin"]),
                            abrege=x["abrege"][:40],
                            libelle=x["libelle"][:255],
                            **_trace(brut, brut.contenu["code"]),
                        )
                    )
        LibelleGroupeSenat.objects.bulk_create(libelles, batch_size=2000)
        qualites = {"N": "membre", "A": "apparente", "R": "rattache"}
        senateurs, apps, ecartees = [], [], 0
        for brut in _bruts(Source.SENAT_SENATEURS, "matricule"):
            s = brut.contenu
            sen = Senateur(
                matricule=s["matricule"],
                civilite=s["civilite"],
                prenom=s["prenom"],
                nom=s["nom"],
                nom_tri=s["nom_tri"],
                # adresse de la fiche publiée par le Sénat dans ses listes (vide si elles étaient illisibles)
                **_trace(brut, s["matricule"], s.get("url", "")),
            )
            senateurs.append(sen)
            mandats = [(_jour(m["debut"]), _jour(m["fin"])) for m in s.get("mandats", []) if m["debut"]]
            for a in s["appartenances"]:
                if a["groupe"] not in grp or a["type"] not in qualites:
                    ecartees += 1
                    continue
                debut, fin = _jour(a["debut"]) or self.DEBUT_NON_PUBLIE, _jour(a["fin"])
                # Appartenance coupée aux dates de chaque mandat qu'elle recouvre (une ligne par mandat) : une
                # appartenance peut survivre au mandat dans la base (ministre remplacé, démission)
                for m_debut, m_fin in mandats:
                    d = max(debut, m_debut)
                    f = min(x for x in (fin, m_fin) if x) if (fin or m_fin) else None
                    if f is not None and f < d:
                        continue
                    apps.append(
                        AppartenanceGroupeSenat(
                            senateur=sen,
                            groupe=grp[a["groupe"]],
                            qualite=qualites[a["type"]],
                            date_debut=d,
                            date_fin=f,
                            **_trace(brut, a["id"]),
                        )
                    )
        Senateur.objects.bulk_create(senateurs, batch_size=2000)
        AppartenanceGroupeSenat.objects.bulk_create(apps, batch_size=2000)
        self.rapport.comptes["senateurs"] = len(senateurs)
        self.rapport.comptes["appartenances_senat"] = len(apps)
        if ecartees:
            self.rapport.alerte(
                f"{ecartees} appartenances au Sénat de groupe ou de qualité inconnus : écartées"
            )

    # ---------- dossiers et lois ----------

    def dossiers(self):
        self.dossiers_json = {}
        objets = []
        for uid, (brut, dp) in _par_uid_archive_recente(Source.AN_DOSSIERS, "dossierParlementaire").items():
            leg = self.legs.get(int(dp["legislature"]))
            if leg is None:
                self.rapport.comptes["dossiers_ignores_legislature_inconnue"] += 1
                continue
            proc = dp.get("procedureParlementaire") or {}
            liste_actes = an.actes(dp.get("actesLegislatifs"))
            acceleree = [
                _jour(a.get("dateActe"))
                for a in liste_actes
                if (a.get("codeActe") or "").endswith("-PROCACC") and a.get("dateActe")
            ]
            revision = proc.get("code") == revisions.PROCEDURE_REVISION
            objets.append(
                DossierLegislatif(
                    uid=uid,
                    date_procedure_acceleree=min(acceleree) if acceleree else None,
                    titre=(dp.get("titreDossier") or {}).get("titre") or "",
                    procedure_code=proc.get("code") or "",
                    procedure_libelle=proc.get("libelle") or "",
                    nature_texte=revisions.nature_texte(liste_actes) if revision else "",
                    legislature=leg,
                    **_trace(brut, uid, an.url_dossier(dp["legislature"], uid)),
                )
            )
            self.dossiers_json[uid] = (brut, dp)
        DossierLegislatif.objects.bulk_create(objets, batch_size=2000)
        self.dos = {d.uid: d for d in DossierLegislatif.objects.all()}
        self.rapport.comptes["dossiers"] = len(objets)
        self.etapes_revision()
        self.textes_revision()

    def etapes_revision(self):
        """Étapes des dossiers de révision de la Constitution (procédure 7 ; étude du 11/12/2026)."""
        lignes = []
        for uid, (brut, dp) in self.dossiers_json.items():
            if (dp.get("procedureParlementaire") or {}).get("code") != revisions.PROCEDURE_REVISION:
                continue
            for ordre, e in enumerate(revisions.etapes(an.actes(dp.get("actesLegislatifs"))), 1):
                lignes.append(
                    EtapeRevision(
                        dossier=self.dos[uid],
                        ordre=ordre,
                        code=e["code"],
                        chambre=e["chambre"],
                        date=e["date"],
                        type=e["type"],
                        issue=e["issue"],
                        scrutin=e["scrutin"],
                        texte=e["texte"],
                        url_legifrance=e["url_legifrance"],
                        **_trace(brut, f"{uid}#{ordre}", an.url_dossier(dp["legislature"], uid)),
                    )  # fmt: skip
                )
        EtapeRevision.objects.bulk_create(lignes, batch_size=2000)
        self.rapport.comptes["etapes_revision"] = len(lignes)

    def textes_revision(self):
        """Articles de la Constitution modifiés par le premier texte de chaque dossier de révision, lus dans
        les pages gardées par la collecte TEXTES_REVISION (donnees/revisions.py, PR 2 du 11/12/2026)."""
        objets = {}  # un texte par dossier (le premier dépôt pourrait changer d'identifiant)
        for brut in _bruts(Source.TEXTES_REVISION, "texte"):
            dossier = self.dos.get(brut.contenu["dossier"])
            if dossier is None:
                continue
            disp = revisions.dispositif(brut.contenu["texte"])
            lu = revisions.articles_modifies(disp)
            objets[dossier.uid] = TexteRevision(
                dossier=dossier,
                articles=lu["articles"],
                autres=lu["autres"],
                dispositif_lu=bool(disp),
                **_trace(brut, brut.identifiant_source, brut.contenu["url"]),
            )
        TexteRevision.objects.bulk_create(objets.values())
        self.rapport.comptes["textes_revision"] = len(objets)
        self.rapport.comptes["textes_revision_sans_dispositif"] = sum(
            not o.dispositif_lu for o in objets.values()
        )

    @staticmethod
    def nature_loi(procedure_code: str, titre: str) -> str:
        titre = titre.lower()
        if procedure_code == "6" or titre.startswith(TITRES_TRAITE):
            return Loi.Nature.TRAITE
        return {
            "5": Loi.Nature.ORGANIQUE,
            "7": Loi.Nature.CONSTITUTIONNELLE,
            "3": Loi.Nature.FINANCES,
            "21": Loi.Nature.FINANCES,
            "33": Loi.Nature.FINANCES,
            "4": Loi.Nature.FINANCEMENT_SS,
        }.get(procedure_code, Loi.Nature.ORDINAIRE)

    @staticmethod
    def nature_loi_dole(titre: str) -> str:
        t = titre.lower()
        if t.startswith("loi organique"):
            return Loi.Nature.ORGANIQUE
        if t.startswith("loi constitutionnelle"):
            return Loi.Nature.CONSTITUTIONNELLE
        # « LOI n° 2012-1171 du 22 octobre 2012 autorisant la ratification … » : 32 lois de traités venues de
        # DOLE seulement (avant la 15e) étaient classées ordinaires (14/11/2026, calcul de C3a)
        if re.sub(r"^loi n° ?[\d-]+ du \d+(?:er)? \S+ \d{4} ", "", t).startswith(TITRES_TRAITE):
            return Loi.Nature.TRAITE
        if "de financement de la sécurité sociale" in t or "de financement rectificative" in t:
            return Loi.Nature.FINANCEMENT_SS
        if re.search(r"\bde finances\b|loi de finances|relative aux résultats de la gestion", t):
            return Loi.Nature.FINANCES
        return Loi.Nature.ORDINAIRE

    @staticmethod
    def date_titre_dole(titre: str) -> dt.date | None:
        m = re.search(r"du (\d{1,2})(?:er)? (\w+) (\d{4})", titre)
        if not m or m.group(2).lower() not in MOIS:
            return None
        return dt.date(int(m.group(3)), MOIS[m.group(2).lower()], int(m.group(1)))

    def lois(self):
        lois: dict[str, Loi] = {}
        for uid, (brut, dp) in self.dossiers_json.items():
            proc = (dp.get("procedureParlementaire") or {}).get("code") or ""
            for a in an.actes(dp.get("actesLegislatifs")):
                if a.get("codeActe") != "PROM-PUB" or not a.get("codeLoi"):
                    continue
                jo = a.get("infoJO") or {}
                lois[a["codeLoi"].strip()] = Loi(
                    numero=a["codeLoi"].strip(),
                    date_promulgation=_jour(a.get("dateActe")),
                    titre=a.get("titreLoi") or "",
                    nature=self.nature_loi(proc, a.get("titreLoi") or ""),
                    dossier=self.dos.get(uid),
                    nor=(jo.get("referenceNOR") or "")[:20],
                    url_legifrance=jo.get("urlLegifrance") or "",
                    presente_an=True,
                    **_trace(brut, a["uid"], jo.get("urlLegifrance") or ""),
                )
        corrections = []
        for brut in _bruts(Source.DOLE, "xml"):
            racine = ET.fromstring(brut.contenu["xml"])
            titre = (racine.findtext(".//TITRE") or "").strip()
            m = re.match(r"LOI\s+(?:organique\s+|constitutionnelle\s+)?n°\s*(\d{4}-\d+)", titre, re.I)
            if racine.findtext(".//TYPE") not in ("LOI_PUBLIEE", "") or not m:
                continue
            numero, date_dole = m.group(1), self.date_titre_dole(titre)
            jorf = (racine.findtext(".//ID_TEXTE_1") or "").strip()
            url_jo = an.url_legifrance(jorf) if re.fullmatch(r"JORFTEXT\d{12}", jorf) else ""
            if numero in lois:
                loi = lois[numero]
                loi.presente_dole = True
                if url_jo:  # format actuel de Légifrance (l'AN fournit l'ancien format « WAspad »)
                    loi.url_legifrance = loi.url_source = url_jo
                if date_dole and (loi.date_promulgation is None or loi.date_promulgation.year < 1958):
                    corrections.append(
                        (
                            "Loi",
                            numero,
                            "date_promulgation",
                            str(loi.date_promulgation),
                            str(date_dole),
                            "Date aberrante dans l'AN ; date lue dans le titre DOLE",
                            f"DOLE {brut.identifiant_source} : « {titre[:120]} »",
                        )
                    )
                    loi.date_promulgation = date_dole
            elif date_dole:
                lois[numero] = Loi(
                    numero=numero,
                    date_promulgation=date_dole,
                    titre=titre,
                    nature=self.nature_loi_dole(titre),
                    presente_dole=True,
                    url_legifrance=url_jo,
                    **_trace(brut, brut.identifiant_source, url_jo),
                )
        # Liste des lois promulguées du Sénat (depuis 1977) : rattachement des QPC par la date de la loi citée
        for brut in _bruts(Source.SENAT_PROMULGUEES):
            numero = brut.identifiant_source
            date = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", brut.contenu.get("Date de promulgation") or "")
            if not numero or not date:
                continue
            j, m, a = date.groups()
            self.senat[numero] = (brut, dt.date(int(a), int(m), int(j)))
            self.senat_par_date[f"{a}-{m}-{j}"].append(numero)
            if numero in lois:
                lois[numero].presente_senat = True
        Loi.objects.bulk_create(lois.values(), batch_size=2000)
        self.lois_par_numero = {lo.numero: lo for lo in Loi.objects.all()}
        self.lois_anciennes = lois_anciennes.par_date()
        self.rapport.comptes["lois"] = len(lois)
        self.rapport.comptes["lois_absentes_AN"] = sum(1 for lo in lois.values() if not lo.presente_an)
        for c in corrections:
            self._correction(*c)

    # ---------- scrutins ----------

    def scrutins(self):
        objets, groupes_scrutin = [], []
        for uid, (brut, s) in _par_uid_archive_recente(Source.AN_SCRUTINS, "scrutin").items():
            if not uid.startswith("VTAN"):  # VTCG… = Congrès, hors statistiques de l'Assemblée
                self.rapport.comptes["scrutins_congres_exclus"] += 1
                continue
            jour = _jour(s["dateScrutin"])
            synthese = s.get("syntheseVote") or {}
            decompte = synthese.get("decompte") or {}
            seuil = synthese.get("nbrSuffragesRequis")
            objets.append(
                Scrutin(
                    uid=uid,
                    numero=int(s["numero"]),
                    legislature=self.legs[int(s["legislature"])],
                    date=jour,
                    session=self.session(jour),
                    session_ref_source=s.get("sessionRef") or "",
                    type_vote=(s.get("typeVote") or {}).get("codeTypeVote") or "",
                    titre=s.get("titre") or "",
                    sort=(s.get("sort") or {}).get("code") or "",
                    pour=int(decompte.get("pour") or 0),
                    contre=int(decompte.get("contre") or 0),
                    abstentions=int(decompte.get("abstentions") or 0),
                    seuil=int(seuil) if seuil else None,
                    **_trace(brut, uid, an.url_scrutin(s["legislature"], s["numero"])),
                )
            )
            groupes = ((s.get("ventilationVotes") or {}).get("organe") or {}).get("groupes") or {}
            for g in an.liste(groupes.get("groupe")):
                groupe = self.grp.get(g.get("organeRef"))
                if groupe is None:
                    self.rapport.comptes["scrutin_groupes_inconnus"] += 1
                    continue
                dv = (g.get("vote") or {}).get("decompteVoix") or {}
                groupes_scrutin.append((uid, groupe, int(g.get("nombreMembresGroupe") or 0), dv))
        Scrutin.objects.bulk_create(objets, batch_size=2000)
        self.scr = {s.uid: s for s in Scrutin.objects.all()}
        ScrutinGroupe.objects.bulk_create(
            [
                ScrutinGroupe(
                    scrutin=self.scr[u],
                    groupe=g,
                    nombre_membres=n,
                    pour=int(dv.get("pour") or 0),
                    contre=int(dv.get("contre") or 0),
                    abstentions=int(dv.get("abstentions") or 0),
                )
                for u, g, n, dv in groupes_scrutin
            ],
            batch_size=5000,
            ignore_conflicts=True,
        )
        self.rapport.comptes["scrutins"] = len(objets)

    # ---------- engagements 49.3 et motions de censure ----------

    def engagements_et_motions(self):
        # Dossier du texte : dossier (hors procédure 13) qui contient un acte « …-DGVT » de même n° de texte.
        hote = {}
        for uid, (_, dp) in self.dossiers_json.items():
            if (dp.get("procedureParlementaire") or {}).get("code") == an.PROCEDURE_ENGAGEMENT:
                continue
            for a in an.actes(dp.get("actesLegislatifs")):
                if (a.get("codeActe") or "").endswith("-DGVT") and a.get("texteAssocie"):
                    hote[an.numero_texte(a["texteAssocie"])] = (uid, a["codeActe"].split("-")[0])

        motions_brutes = []  # (motion json, dossier uid, engagement ou None, structurel ?)
        engagements = []
        for uid, (brut, dp) in self.dossiers_json.items():
            if (dp.get("procedureParlementaire") or {}).get("code") != an.PROCEDURE_ENGAGEMENT:
                continue
            tous = an.actes(dp.get("actesLegislatifs"))
            eng_actes = [a for a in tous if an.est_engagement_493(a)]
            imbriquees = {}
            for a in eng_actes:
                jour = _jour(a["dateActe"])
                texte_uid, lecture = hote.get(an.numero_texte(a.get("texteAssocie")), (None, ""))
                dossier_texte = self.dos.get(texte_uid) if texte_uid else None
                if dossier_texte is None:
                    self.rapport.alerte(f"Engagement {a['uid']} : dossier du texte introuvable")
                e = Engagement493(
                    uid=a["uid"],
                    date=jour,
                    declaration=a.get("texteAssocie") or "",
                    dossier_engagement=self.dos[uid],
                    dossier_texte=dossier_texte,
                    lecture=lecture,
                    budgetaire=bool(
                        dossier_texte and dossier_texte.procedure_code in an.PROCEDURES_BUDGETAIRES
                    ),
                    session=self.session(jour),
                    # Source : page du dossier d'engagement sur le site de l'Assemblée
                    **_trace(brut, a["uid"], an.url_dossier(dp["legislature"], uid)),
                )
                engagements.append(e)
                for m in an.actes(a.get("actesLegislatifs")):
                    if m.get("codeActe") == an.ACTE_MOTION:
                        imbriquees[m["uid"]] = e
            for m in tous:
                if m.get("codeActe") != an.ACTE_MOTION:
                    continue
                if m["uid"] in imbriquees:
                    motions_brutes.append((brut, m, uid, imbriquees[m["uid"]], ModeRattachement.STRUCTUREL))
                elif eng_actes:  # 15e : motion non imbriquée dans un dossier d'engagement
                    e = next(x for x in engagements if x.uid == eng_actes[0]["uid"])
                    motions_brutes.append((brut, m, uid, e, ModeRattachement.DOSSIER_DATE))
                else:
                    motions_brutes.append((brut, m, uid, None, ModeRattachement.SANS_OBJET))
        Engagement493.objects.bulk_create(engagements)
        self.rapport.comptes["engagements_49_3"] = len(engagements)

        motions = []
        for brut, m, dossier_uid, eng, mode in motions_brutes:
            vote = an.vote_de_motion(m)
            ref = (vote.get("voteRefs") or {}).get("voteRef")
            scrutin = self.scr.get(ref) if ref else None
            motions.append(
                MotionCensure(
                    identifiant=m.get("texteAssocie") or "",
                    dossier=self.dos[dossier_uid],
                    date_depot=_jour(m.get("dateActe")),
                    alinea=3 if eng else 2,
                    statut=MotionCensure.Statut.RETIREE
                    if m.get("dateRetrait")
                    else MotionCensure.Statut.NON_VOTEE,
                    engagement=eng,
                    mode_rattachement_engagement=mode,
                    scrutin=scrutin,
                    mode_rattachement_scrutin=ModeRattachement.VOTE_REF
                    if scrutin
                    else ModeRattachement.SANS_OBJET,
                    **_trace(brut, m["uid"], self.dos[dossier_uid].url_source),
                )
            )
        self._rattacher_scrutins(motions)
        MotionCensure.objects.bulk_create(motions)
        self.rapport.comptes["motions"] = len(motions)
        self.rapport.comptes["motions_votees"] = sum(m.statut == "votee" for m in motions)

    def _rattacher_scrutins(self, motions: list[MotionCensure]):
        """Scrutins MOC sans référence dans le dossier : rattachement séquentiel (méthode publiée).

        Scrutins parcourus dans l'ordre de leur numéro ; chacun est rattaché à la motion non encore
        rattachée, de même alinéa, déposée le plus tôt dans la fenêtre FENETRE_VOTE_JOURS avant le vote
        (pour l'alinéa 3, la date de référence est celle de l'engagement).
        """
        pris = {m.scrutin.uid for m in motions if m.scrutin}
        libres = sorted(
            (s for s in self.scr.values() if s.type_vote == "MOC" and s.uid not in pris),
            key=lambda s: (s.legislature_id, s.numero),
        )
        en_attente = sorted(
            (m for m in motions if m.scrutin is None and m.statut != "retiree"),
            key=lambda m: (m.engagement.date if m.engagement else m.date_depot, m.identifiant),
        )
        for s in libres:
            alinea = 3 if "alinéa 3" in s.titre else 2 if "alinéa 2" in s.titre else None
            for m in en_attente:
                reference = m.engagement.date if m.engagement else m.date_depot
                ecart = (s.date - reference).days
                if m.alinea == alinea and FENETRE_VOTE_JOURS[0] <= ecart <= FENETRE_VOTE_JOURS[1]:
                    m.scrutin, m.mode_rattachement_scrutin = s, ModeRattachement.SEQUENTIEL
                    en_attente.remove(m)
                    break
            else:
                self.rapport.alerte(f"Scrutin de motion {s.uid} ({s.date}) non rattaché à une motion")
        for m in motions:
            if m.scrutin:
                m.statut = MotionCensure.Statut.VOTEE

    # ---------- décisions du Conseil constitutionnel ----------

    def themes(self):
        """Thèmes attribués par le Sénat, rattachés par le numéro de la loi (docs/sources/senat_themes.md)."""
        lois = {lo.numero: lo for lo in Loi.objects.all()}
        themes: dict[str, Theme] = {}
        liens = []
        for brut in _bruts(Source.SENAT_PROMULGUEES):
            loi = lois.get(brut.identifiant_source)
            if loi is None:
                continue
            # Lien du dossier en https (le Sénat le publie en http, redirigé ; revue n° 4, M4)
            url = re.sub(r"^http://", "https://", brut.contenu.get("URL du dossier", ""))
            for libelle in decouper_themes(brut.contenu.get("Thèmes", "")):
                # Thème repéré par son slug : un libellé qui ne diffère que par la casse ou un accent ne doit
                # pas faire échouer toute la transformation sur la contrainte d'unicité (revue n° 4, M5)
                slug = slugify(libelle)
                if slug not in themes:
                    themes[slug] = Theme.objects.create(libelle=libelle, slug=slug)
                liens.append(
                    LoiTheme(loi=loi, theme=themes[slug], **_trace(brut, brut.identifiant_source, url))
                )
        LoiTheme.objects.bulk_create(liens, ignore_conflicts=True, batch_size=2000)
        self.rapport.comptes["themes"] = len(themes)
        self.rapport.comptes["lois_avec_theme"] = len({lien.loi_id for lien in liens})

    @staticmethod
    def classer_solution(solution: str) -> dict:
        parties = [p.strip().lower() for p in solution.split(" - ")]
        principale = parties[0]
        issue = {
            "conformité": DecisionCC.Issue.CONFORMITE,
            "non conformité partielle": DecisionCC.Issue.NC_PARTIELLE,
            "non conformité totale": DecisionCC.Issue.NC_TOTALE,
            # totale ou partielle selon le dispositif, lu plus loin (décision du porteur du 13/11/2026)
            "non conformité de date à date": DecisionCC.Issue.NC_TOTALE,
        }.get(principale, DecisionCC.Issue.AUTRE)
        return {
            "issue_principale": issue,
            "reserves": "réserve" in parties[1:],
            "declassement_organique": "déclassement organique" in parties[1:],
            "effet_differe": "effet différé" in parties[1:],
            "annexe": principale if issue == DecisionCC.Issue.AUTRE else "",
        }

    def _sans_doublons(self, objets: list, textes: dict) -> list:
        """Une décision publiée deux fois dans CONSTIT sous deux identifiants (même nature, numéro et date ;
        2022-5813 AN QPC, ECLI écrits différemment, constaté le 12/11/2026) n'est comptée qu'une fois : le
        plus ancien identifiant est gardé."""
        gardes: dict[tuple, DecisionCC] = {}
        for d in sorted(objets, key=lambda d: d.identifiant_source):
            cle = (d.nature, d.numero, d.date)
            if cle in gardes:
                self.rapport.comptes["decisions_doublons_constit"] += 1
                if d.ecli != gardes[cle].ecli:
                    textes.pop(d.ecli, None)
            else:
                gardes[cle] = d
        return [d for d in objets if gardes[(d.nature, d.numero, d.date)] is d]

    def _decision(self, brut, r, objets: list, textes: dict):
        """Une décision CONSTIT (ou une page du site du Conseil mise aux balises de CONSTIT) : ajoutée à
        `objets`, son texte à `textes` pour le repérage des censures."""
        nature = (r.findtext(".//NATURE") or "").strip()
        jour = _jour((r.findtext(".//DATE_DEC") or "").strip())
        if nature in DecisionReferendumCC.Nature.values and jour and r.tag != "DECISION_SITE_CC":
            self._decision_referendum(brut, r, nature, jour)
            return
        # QPC depuis le jalon 2 (11/11/2026) : seulement depuis 2010, période du jalon 2
        if not (nature == "DC" or (nature == "QPC" and jour and jour >= DEBUT_JALON2)):
            return
        numero = (r.findtext(".//NUMERO") or "").strip()
        if nature == "DC" and r.tag != "DECISION_SITE_CC" and jour:
            # C3a, C3b : lois déférées depuis 1959, y compris hors des législatures connues (14/11/2026)
            for loi_def in r.iter("LOI_DEF"):
                self.loi_def_dc.append((brut, r, numero, jour, loi_def))
        leg = self.legislature_a_la_date(jour) if jour else None
        if leg is None:
            if nature == "DC" and jour and decisions_historiques.legislature(jour):
                self._decision_historique(brut, r, numero, jour)
                return
            self.rapport.comptes["decisions_hors_legislatures_connues"] += 1
            return
        classement = self.classer_solution((r.findtext(".//SOLUTION") or "").strip())
        if re.search(r"-\d+-\d+$", numero):
            classement["annexe"] = classement["annexe"] or "récusation"
        loi = (
            self._loi_deferee(r.find(".//LOI_DEF"), numero, (r.findtext(".//TITRE") or "").strip())
            if r.tag != "DECISION_SITE_CC"
            else self._loi_par_titre(r.findtext("TITRE") or "", jour, numero, SANS_NUMERO_SITE_CC)
            if nature == "DC"
            else None
        )
        if (
            loi is None
            and nature == "DC"
            and r.tag != "DECISION_SITE_CC"
            and classement["issue_principale"] != DecisionCC.Issue.NC_TOTALE
            and not (r.find(".//LOI_DEF") is not None and (r.find(".//LOI_DEF").get("num") or "").strip())
        ):
            # CONSTIT sans numéro de loi (2016-743, 2016-744 : LOI_DEF vide) : même lecture par le titre
            # que pour les décisions du site du Conseil (14/11/2026, calcul de C1)
            loi = self._loi_par_titre(
                (r.findtext(".//TITRE") or "").strip(), jour, numero, SANS_NUMERO_CONSTIT
            )
        objets.append(
            DecisionCC(
                ecli=(r.findtext(".//ECLI") or "").strip(),
                numero=numero,
                nature=nature,
                nature_qualifiee=(r.findtext(".//NATURE_QUALIFIEE") or "").strip() if nature == "DC" else "",
                date=jour,
                titre=(r.findtext(".//TITRE") or "").strip(),
                solution_brute=(r.findtext(".//SOLUTION") or "").strip(),
                loi=loi,
                url_cc=(r.findtext(".//URL_CC") or "").strip(),
                legislature=leg,
                **classement,
                **_trace(brut, (r.findtext(".//ID") or "").strip(), (r.findtext(".//URL_CC") or "").strip()),
            )
        )
        if jour >= DEBUT_JALON2:
            # composition du Conseil : toutes les décisions DC et QPC, traités et règlements compris
            contenu = r.find(".//CONTENU")
            if contenu is not None:
                brut_texte = (
                    contenu.text or ""
                    if r.tag == "DECISION_SITE_CC"
                    else ET.tostring(contenu, encoding="unicode")
                )
                self.seances[objets[-1].ecli] = composition_conseil.lire_seance(normaliser(brut_texte))
        if jour >= DEBUT_JALON2 and (nature == "QPC" or objets[-1].nature_qualifiee in ("DC03", "DC04")):
            contenu = r.find(".//CONTENU")
            texte = (
                # « &nbsp; » en clair dans 45 textes : remplacé comme dans c5_articles.py (sans effet
                # sur le repérage des censures, vérifié le 11/11/2026) ; page du site : HTML gardé en texte
                normaliser(
                    contenu.text or ""
                    if r.tag == "DECISION_SITE_CC"
                    else ET.tostring(contenu, encoding="unicode")
                ).replace("&nbsp;", " ")
                if contenu is not None
                else ""
            )
            textes[objets[-1].ecli] = (brut, texte)
            if nature == "QPC":
                saisie = qpc.date_saisine(texte)
                objets[-1].date_saisine = dt.date.fromisoformat(saisie) if saisie else None
                objets[-1].changement_circonstances = qpc.changement_circonstances(texte)
                if objets[-1].solution_brute.lower().startswith("non conformité de date à date") and (
                    qpc.date_a_date_partielle(texte)
                ):
                    objets[-1].issue_principale = DecisionCC.Issue.NC_PARTIELLE

    def _decision_historique(self, brut, r, numero: str, jour: dt.date):
        """Décision DC antérieure à la 12e législature : table à part, pour la série longue des censures
        (phase E, fiche 7)."""
        solution = (r.findtext(".//SOLUTION") or "").strip()
        classement = self.classer_solution(solution)
        loi_def = r.find(".//LOI_DEF")
        loi_numero = (loi_def.get("num") or "").strip() if loi_def is not None else ""
        loi_date = _jour((loi_def.get("date") or "").strip()) if loi_def is not None and loi_numero else None
        url = (r.findtext(".//URL_CC") or "").strip()
        self.decisions_historiques.append(
            DecisionHistoriqueCC(
                ecli=(r.findtext(".//ECLI") or "").strip(),
                numero=numero,
                nature_qualifiee=(r.findtext(".//NATURE_QUALIFIEE") or "").strip(),
                date=jour,
                legislature=decisions_historiques.legislature(jour),
                titre=(r.findtext(".//TITRE") or "").strip(),
                solution_brute=solution,
                issue_principale=classement["issue_principale"],
                reserves=classement["reserves"],
                declassement_organique=classement["declassement_organique"],
                annexe=classement["annexe"],
                loi_numero=loi_numero,
                loi_date=loi_date,
                url_cc=url,
                **_trace(brut, (r.findtext(".//ID") or "").strip(), url),
            )
        )

    def _decision_referendum(self, brut, r, nature: str, jour: dt.date):
        """Décision REF ou RIP (étude du 11/12/2026) : table à part, une par nature et numéro."""
        numero = (r.findtext(".//NUMERO") or "").strip()[:30]
        titre = (r.findtext(".//TITRE") or "").strip()
        self.decisions_referendum.setdefault((nature, numero), DecisionReferendumCC(
            ecli=(r.findtext(".//ECLI") or "").strip()[:60], numero=numero, nature=nature, date=jour,
            titre=titre, solution=(r.findtext(".//SOLUTION") or "").strip()[:200],
            type=revisions.type_decision(nature, titre), url_cc=(r.findtext(".//URL_CC") or "").strip()[:300],
            **_trace(brut, (r.findtext(".//ID") or "").strip(), (r.findtext(".//URL_CC") or "").strip()),
        ))  # fmt: skip

    def decisions(self):
        objets, textes = [], {}
        self.decisions_referendum: dict[tuple, DecisionReferendumCC] = {}
        self.decisions_historiques: list[DecisionHistoriqueCC] = []
        for brut in _bruts(Source.CONSTIT, "xml"):
            self._decision(brut, ET.fromstring(brut.contenu["xml"]), objets, textes)
        # Décisions de la liste du Conseil absentes de CONSTIT, lues sur son site (décision du porteur du
        # 12/11/2026) : seulement tant que CONSTIT ne les publie pas
        constit = site_cc_collecte.numeros_connus((d.numero, d.nature) for d in objets)
        for brut in _bruts(Source.CC_DECISIONS, "html"):
            page = site_cc.lire(brut.contenu["html"])
            if page is None:
                self.rapport.alerte(f"Page du Conseil illisible : {brut.identifiant_source}")
                continue
            if site_cc_collecte.numeros_connus([(page.numero, page.nature)]) & constit:
                self.rapport.comptes["decisions_site_cc_publiees_depuis_par_constit"] += 1
                continue
            avant = len(objets)
            self._decision(brut, site_cc.vers_constit(page, brut.identifiant_source), objets, textes)
            self.rapport.comptes["decisions_site_cc"] += len(objets) - avant
        objets = self._sans_doublons(objets, textes)
        DecisionCC.objects.bulk_create(objets)
        DecisionReferendumCC.objects.bulk_create(self.decisions_referendum.values())
        self.rapport.comptes["decisions_referendum"] = len(self.decisions_referendum)
        # 33 décisions anciennes publiées deux fois : la DILA les a reprises (CONSTEXT00004741… à
        # CONSTEXT00005237…), avec la réserve ajoutée à la solution (30 cas, jamais retirée) ; issue
        # principale inchangée, sauf 77-82 DC (rejet, puis irrecevabilité : « autre » dans les deux cas). La
        # reprise, de plus grand identifiant, est gardée (fiche 7, 01/12/2026) ; depuis 2002 : _sans_doublons.
        gardes: dict[tuple, DecisionHistoriqueCC] = {}
        for d in sorted(self.decisions_historiques, key=lambda d: d.identifiant_source, reverse=True):
            gardes.setdefault((d.numero, d.date), d)
        reprises = len(self.decisions_historiques) - len(gardes)
        self.rapport.comptes["decisions_dc_avant_12e_reprises"] = reprises
        historiques = list(gardes.values())
        DecisionHistoriqueCC.objects.bulk_create(historiques)
        self.rapport.comptes["decisions_dc_avant_12e_legislature"] = len(historiques)
        self.rapport.comptes["decisions_dc"] = sum(1 for d in objets if d.nature == DecisionCC.Nature.DC)
        self.rapport.comptes["decisions_qpc"] = sum(1 for d in objets if d.nature == DecisionCC.Nature.QPC)
        self.censures(textes)
        self.lois_citees_qpc(textes)
        self.saisines_dc()
        self.presences()

    def presences(self):
        """Composition du Conseil (facteur confondant de H) : membres qui ont siégé, lus dans « où
        siégeaient » de chaque décision DC et QPC depuis 2010 ; dates officielles du fichier versionné
        (décision du porteur du 14/11/2026). Un nom inconnu du fichier : alerte."""
        membres = {}
        for m in composition_conseil.membres_officiels():
            jour = {
                k: dt.date.fromisoformat(m[k]) if m[k] else None
                for k in ("date_debut_officielle", "date_fin_officielle")
            }
            membre, _ = MembreConseil.objects.update_or_create(
                nom=m["nom"],
                defaults={
                    "qualite": m["qualite"],
                    "autorite_nomination": m["autorite_nomination"],
                    # page du membre sur le site du Conseil (relevée dans la liste officielle), sinon la liste
                    "source_officielle": m.get("page") or SOURCE_MEMBRES,
                    **jour,
                },
            )
            membres[composition_conseil.cle(m["nom"])] = membre
        MembreConseil.objects.exclude(pk__in=[m.pk for m in membres.values()]).delete()
        par_ecli = {d.ecli: d for d in DecisionCC.objects.filter(date__gte=DEBUT_JALON2)}
        liens, inconnus = [], set()
        for ecli, d in par_ecli.items():
            seance = self.seances.get(ecli)
            if seance is None:
                self.rapport.comptes["decisions_sans_ou_siegeaient"] += 1
                continue
            president, faisant_fonction, noms = seance
            vus = set()
            for nom in noms:
                membre = membres.get(composition_conseil.cle(nom))
                if membre is None:
                    inconnus.add(nom)
                    continue
                if membre.pk in vus:
                    continue
                vus.add(membre.pk)
                role = ""
                if president and composition_conseil.cle(president) == composition_conseil.cle(nom):
                    role = (
                        PresenceDecision.Role.FAISANT_FONCTION
                        if faisant_fonction
                        else PresenceDecision.Role.PRESIDENT
                    )
                liens.append(PresenceDecision(decision=d, membre=membre, role=role))
        PresenceDecision.objects.bulk_create(liens, batch_size=2000)
        self.rapport.comptes["presences"] = len(liens)
        for nom in sorted(inconnus):
            self.rapport.alerte(f"Membre du Conseil absent de membres_conseil.csv : « {nom} »")

    def lois_citees_qpc(self, textes):
        """Lois que désignent les QPC depuis 2010, avec ou sans censure (C3a, décision du porteur du
        14/11/2026) : citées dans la phrase de saisine ou au début des motifs (numéro ou date), sinon
        seulement visées. Seules les lois déjà connues sont retenues : aucune n'est créée ici."""
        par_ecli = {d.ecli: d for d in DecisionCC.objects.filter(ecli__in=textes, nature="QPC")}
        liens = []
        for ecli, (brut, texte) in textes.items():
            d = par_ecli.get(ecli)
            if d is None:
                continue
            vues = set()
            for ref in sorted(qpc.lois_des_passages(texte, self.senat_par_date)):
                loi = self.lois_par_numero.get(ref)
                if loi is None:
                    self.rapport.comptes["qpc_citations_non_identifiees"] += 1
                    continue
                mode = (
                    LoiCiteeQPC.Mode.DECISION_NUMERO
                    if qpc.cite_numero(texte, ref)
                    else LoiCiteeQPC.Mode.DECISION_DATE
                )
                vues.add(loi.pk)
                liens.append(LoiCiteeQPC(decision=d, loi=loi, mode=mode, **_trace(brut, ecli, d.url_cc)))
            for ref in sorted(set().union(*qpc.visees(texte).values())):
                loi = self.lois_par_numero.get(ref)
                if loi is not None and loi.pk not in vues:
                    vues.add(loi.pk)
                    liens.append(
                        LoiCiteeQPC(
                            decision=d, loi=loi, mode=LoiCiteeQPC.Mode.VISA, **_trace(brut, ecli, d.url_cc)
                        )
                    )
        LoiCiteeQPC.objects.bulk_create(liens, batch_size=2000)
        for mode, n in Counter(lien.mode for lien in liens).items():
            self.rapport.comptes[f"qpc_lois_{mode}"] = n

    def saisines_dc(self):
        """Lois déférées (C3a, C3b) : décisions DC de la période (loi rattachée), élément LOI_DEF de toutes
        les décisions DC de CONSTIT depuis 1959, et colonne « Décision du CC » de la liste du Sénat. La date
        ne sert qu'aux lois connues sans numéro (lois anciennes citées en QPC), comme dans c3b_lois.py."""
        saisines: dict[tuple, SaisineDC] = {}

        def ajouter(loi, origine, decision, jour, solution, trace):
            cle = (loi.pk, origine, decision)
            if cle not in saisines:
                saisines[cle] = SaisineDC(
                    loi=loi,
                    origine=origine,
                    decision=decision,
                    date_decision=jour,
                    solution=solution[:255],
                    **trace,
                )

        for d in DecisionCC.objects.filter(nature="DC", loi__isnull=False).select_related("loi"):
            trace = {
                "identifiant_source": d.identifiant_source,
                "url_source": d.url_source,
                "enregistrement_brut_id": d.enregistrement_brut_id,
                "date_verification": d.date_verification,
            }
            ajouter(d.loi, SaisineDC.Origine.CONSTIT, d.numero, d.date, d.solution_brute, trace)
        sans_numero = defaultdict(list)
        for lo in Loi.objects.filter(numero__isnull=True):
            sans_numero[lo.date_promulgation].append(lo)
        for brut, r, numero, jour, loi_def in self.loi_def_dc:
            num = (loi_def.get("num") or "").strip()
            if num:
                loi = self.lois_par_numero.get(num)
                if loi is not None:  # correction publiée par _loi_deferee pour les décisions de la période
                    loi = self._organique_homonyme(loi, (r.findtext(".//TITRE") or "").strip()) or loi
            else:
                candidates = sans_numero.get(_jour(loi_def.get("date")), [])
                loi = candidates[0] if len(candidates) == 1 else None
            if loi is not None:
                url = (r.findtext(".//URL_CC") or "").strip()
                trace = _trace(brut, (r.findtext(".//ID") or "").strip(), url)
                ajouter(
                    loi,
                    SaisineDC.Origine.CONSTIT,
                    numero,
                    jour,
                    (r.findtext(".//SOLUTION") or "").strip(),
                    trace,
                )
        for numero, (brut, _date) in self.senat.items():
            cc = (brut.contenu.get("Décision du CC") or "").strip()
            loi = self.lois_par_numero.get(numero)
            if cc and loi is not None:
                m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", brut.contenu.get("Date de la décision") or "")
                jour = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
                url = re.sub(r"^http://", "https://", brut.contenu.get("URL du dossier", ""))
                ajouter(loi, SaisineDC.Origine.SENAT, "", jour, cc, _trace(brut, numero, url))
        SaisineDC.objects.bulk_create(saisines.values(), batch_size=2000)
        for origine in SaisineDC.Origine:
            self.rapport.comptes[f"lois_deferees_{origine.value}"] = len(
                {s.loi_id for s in saisines.values() if s.origine == origine}
            )

    def censures(self, textes):
        """Conclusions de censure des décisions DC (lois) et QPC depuis 2010 (donnees/censures.py)."""
        par_ecli = {d.ecli: d for d in DecisionCC.objects.filter(ecli__in=textes)}
        objets, articles_lus = [], []
        for ecli, (brut, texte) in textes.items():
            d = par_ecli[ecli]
            disp = c5.censures_dispositif(texte) if d.nature == DecisionCC.Nature.DC else set()
            for rang, c in enumerate(censures(texte), 1):
                motif, version = c.motif, REGLES_VERSION
                cites = retenus = ()
                if d.nature == DecisionCC.Nature.DC and (
                    motif.startswith("cavalier") or "entonnoir" in motif
                ):
                    # C5 : articles de la loi déférée ; motif relu dans le dernier énoncé (un paragraphe
                    # peut écarter un cavalier puis censurer pour l'entonnoir, c5_articles.py)
                    motif, cites, retenus = c5.articles(texte, c.segment, motif, disp)
                    version = f"{REGLES_VERSION}+c5:{c5.REGLES_VERSION}"
                censure = Censure(
                    decision=d,
                    rang=rang,
                    motif=MOTIFS_MODELE[motif],
                    par_consequence=c.par_consequence,
                    extrait=c.segment[-900:],
                    regles_version=version,
                    **_trace(brut, d.identifiant_source, d.url_cc),
                )
                objets.append(censure)
                articles_lus += [(censure, a, a in retenus) for a in cites]
                if motif == "fond":
                    self.segments_fond[d.id].append((rang, c.segment))
                    # C1 : norme lue par les règles, sur le raisonnement entier (départage, provisoire) ;
                    # une censure par voie de conséquence reprend celle de la censure précédente
                    # (axe_c_censures.censures)
                    precedente = self.regles_censures.get((d.id, rang - 1))
                    self.regles_censures[(d.id, rang)] = (
                        precedente if c.par_consequence and precedente else norme_principale(c.segment)
                    )
        Censure.objects.bulk_create(objets, batch_size=2000)
        dispositions = [
            DispositionCensuree(
                censure=censure,
                article=a,
                au_dispositif=retenu,
                loi_origine=censure.decision.loi,
                mode_rattachement=(
                    DispositionCensuree.Rattachement.DEFEREE
                    if censure.decision.loi
                    else DispositionCensuree.Rattachement.NON_RATTACHE
                ),
            )
            for censure, a, retenu in articles_lus
        ]
        par_decision = defaultdict(list)
        for c in objets:
            par_decision[c.decision_id].append(c)
        for ecli, (brut, texte) in textes.items():
            d = par_ecli[ecli]
            if d.nature == DecisionCC.Nature.QPC:
                dispositions += self.dispositions_qpc(d, brut, texte, par_decision[d.id])
        DispositionCensuree.objects.bulk_create(dispositions, batch_size=2000)
        for motif, n in Counter(c.motif for c in objets).items():
            self.rapport.comptes[f"censures_{motif}"] = n
        self.rapport.comptes["c5_articles_distincts"] = len(
            {(c.decision_id, a) for c, a, retenu in articles_lus if retenu}
        )

    def dispositions_qpc(self, d, brut, texte, censures_decision) -> list:
        """Articles du dispositif d'une QPC, rangés sous la censure au fond qui les cite (décision du
        porteur du 12/11/2026), et loi d'origine citée par la décision (donnees/qpc.py). Une ligne par article
        et par loi citée : une décision qui cite plusieurs lois (« dans sa rédaction résultant des lois … »)
        les rattache toutes, sauf si elle associe chaque article à sa loi (« l'article X, dans sa rédaction
        issue de la loi … », 14/11/2026), dans le dispositif d'abord, sinon dans la saisine. Sans article
        lu, une ligne « dispositif non lu » garde la loi
        (au_dispositif faux). Sans loi citée : non rattachée (historique Légifrance, à venir)."""
        fond = [c for c in censures_decision if c.motif == Censure.Motif.FOND]
        if not fond:
            return []
        par_rang = {c.rang: c for c in fond}
        segments = self.segments_fond.get(d.id, [])
        lois = []
        for ref in sorted(qpc.lois_citees(texte, self.senat_par_date)):
            loi = self._loi_citee(ref, d, brut, texte)
            if loi is None:
                self.rapport.comptes["qpc_lois_citees_non_identifiees"] += 1
                continue
            mode = (
                DispositionCensuree.Rattachement.DECISION_NUMERO
                if qpc.cite_numero(texte, ref)
                else DispositionCensuree.Rattachement.DECISION_DATE
            )
            lois.append((loi, mode))
        articles = qpc.articles_dispositif(texte)
        par_article = qpc.lois_par_article(texte, self.senat_par_date) if len(lois) > 1 else {}
        du_dispositif = qpc.lois_du_dispositif(texte, self.senat_par_date) if articles else {}
        if not articles:
            self.rapport.comptes["qpc_dispositif_non_lu"] += 1
        ordonnance = not lois and qpc.ordonnance_citee(texte)
        res = []
        for article in articles or [None]:
            rang = qpc.rang_censure(article, segments) if article else fond[0].rang
            commun = {
                "censure": par_rang.get(rang, fond[0]),
                "article": article.libelle if article else "dispositif non lu",
                "mots": " | ".join(article.mots) if article else "",
                "au_dispositif": article is not None,
            }
            # le dispositif donne la loi de la rédaction censurée : prioritaire (2017-691, 14/11/2026)
            propres = self._lois_du_dispositif(article, du_dispositif, d, brut, texte)
            if propres:
                for loi, mode in propres:
                    res.append(DispositionCensuree(**commun, loi_origine=loi, mode_rattachement=mode))
                continue
            probable = self.historique(article, d) if not lois and article and article.code else None
            if probable:
                res.append(DispositionCensuree(**commun, **probable))
                continue
            propres = lois
            if article and lois:
                # la décision associe cet article à sa loi : les autres lois citées vont avec d'autres
                # articles (2017-694 : 2014-896 a modifié l'article 362, non le 365-1 censuré, 14/11/2026)
                refs = par_article.get(qpc.cle_article(article.numero))
                if refs:
                    propres = [(lo, m) for lo, m in lois if lo.numero in refs] or lois
            for loi, mode in propres or [(None, DispositionCensuree.Rattachement.NON_RATTACHE)]:
                res.append(
                    DispositionCensuree(
                        **commun, loi_origine=loi, mode_rattachement=mode, ordonnance=ordonnance
                    )
                )
        self.rapport.comptes["qpc_censurees"] += 1
        self.rapport.comptes["qpc_loi_citee" if lois else "qpc_sans_loi_citee"] += 1
        return res

    def _lois_du_dispositif(self, article, du_dispositif, d, brut, texte) -> list:
        """Lois que le dispositif associe à l'article censuré, identifiées comme les lois citées."""
        if article is None:
            return []
        res = []
        for ref in sorted(du_dispositif.get(qpc.cle_article(article.numero), ())):
            loi = self._loi_citee(ref, d, brut, texte)
            if loi is not None:
                mode = (
                    DispositionCensuree.Rattachement.DECISION_DATE
                    if ref.startswith("loi du")
                    else DispositionCensuree.Rattachement.DECISION_NUMERO
                )
                res.append((loi, mode))
        return res

    def historique(self, article: qpc.ArticleCensure, d) -> dict | None:
        """Rattachement « probable » d'un article de code par l'historique de ses versions (réponses de l'API
        Légifrance gardées par la collecte ; donnees/legifrance.py, règle du porteur du 09/11/2026). Champs de
        la DispositionCensuree, ou None : réponse pas encore collectée, ou texte qui n'est ni une loi ni une
        ordonnance."""
        if self.api_legifrance is None:
            self.api_legifrance = api_legifrance.Api(hors_ligne=True)
            self.codes_legifrance = historique.codes(self.api_legifrance)
        compte = self.rapport.comptes
        trouve = historique.trouver_code(self.codes_legifrance, article.code)
        if not trouve:
            compte["historique_code_non_trouve"] += 1
            return None
        r = historique.remonter(
            self.api_legifrance,
            trouve[0],
            article.numero,
            list(article.mots),
            d.date.isoformat(),
            d.date_saisine.isoformat() if d.date_saisine else None,
        )
        if r["etape"] != "résolu":
            compte["historique_hors_ligne" if r["etape"] == "hors ligne" else "historique_non_resolu"] += 1
            return None
        brut = EnregistrementBrut.objects.get(
            source=Source.LEGIFRANCE,
            est_courant=True,
            identifiant_source=api_legifrance.identifiant_question(
                "/consult/getArticle", {"id": r["version_retenue"]}
            ),
        )
        champs = {
            "mode_rattachement": DispositionCensuree.Rattachement.HISTORIQUE_LEGIFRANCE,
            "brut_legifrance": brut,
        }
        if r["categorie"] == "ordonnance":
            ratif = next((t for t in r["textes"] if t["nature"] in ("LOI", "LOI_ORGANIQUE")), None)
            compte["historique_ordonnance"] += 1
            return {
                **champs,
                "ordonnance": True,
                "loi_ratification": self._loi_legifrance(ratif, d, brut) if ratif else None,
            }
        texte = next(t for t in r["textes"] if t["titre"] == r["texte"])
        loi = self._loi_legifrance(texte, d, brut)
        if loi is None:
            compte["historique_loi_non_identifiee"] += 1
            return None
        compte["historique_loi"] += 1
        return {**champs, "loi_origine": loi}

    def _loi_legifrance(self, texte: dict, d, brut) -> Loi | None:
        """Loi désignée par un lien de Légifrance (« LOI n° 2010-729 du 30 juin 2010 », JORFTEXT) : connue,
        sinon créée comme une loi citée par une QPC (Sénat, ou titre et date de Légifrance)."""
        titre, cid = texte["titre"], texte.get("cid") or None
        m = re.search(r"(?:n° ?|^loi(?: organique)? )(\d{2,4})[-–](\d+)", titre, re.IGNORECASE)
        ref = qpc.num(m.group(1), m.group(2)) if m else None
        if ref and (ref in self.lois_par_numero or ref in self.senat):
            return self._loi_citee(ref, d, brut, "")
        if cid:
            loi = Loi.objects.filter(cid_legifrance=cid).first()
            if loi:
                return loi
        if not (ref or cid):
            return None
        jour = texte.get("date") or ""
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", jour) or jour.startswith("2999"):
            return None
        url = f"{an.LEGIFRANCE_JORF}{cid}" if cid else ""
        return self._nouvelle_loi(
            ref, dt.date.fromisoformat(jour), titre, False, _trace(brut, cid or ref, url), d, cid=cid
        )

    def _loi_citee(self, ref: str, d, brut, texte) -> Loi | None:
        """Loi citée par une QPC : déjà connue (AN, DOLE), sinon créée depuis la liste du Sénat, sinon
        depuis les visas de la décision (numéro et date). Une loi citée par sa seule date, ambiguë, n'est pas
        identifiée."""
        if ref.startswith("loi du"):
            return self._loi_ancienne(ref.removeprefix("loi du "), d, brut, texte)
        if ref in self.lois_par_numero:
            return self.lois_par_numero[ref]
        if ref in self.senat:
            source, date = self.senat[ref]
            titre = source.contenu.get("Titre", "")
            trace = _trace(source, ref, source.contenu.get("URL du dossier", ""))
            presente_senat = True
        else:
            dates = [jour for jour, nums in qpc.visees(texte).items() if ref in nums]
            if len(dates) != 1:
                return None
            date, titre, presente_senat = dt.date.fromisoformat(dates[0]), "", False
            trace = _trace(brut, d.identifiant_source, d.url_cc)
        return self._nouvelle_loi(ref, date, titre, presente_senat, trace, d)

    def _loi_ancienne(self, jour: str, d, brut, texte) -> Loi | None:
        """Loi d'avant 1959 citée par sa seule date (« loi du 29 juillet 1881 ») : fichier versionné
        referentiels/lois_anciennes.csv (décision du porteur du 14/11/2026). Identifiée par son identifiant
        Légifrance, sinon par sa date ; sourcée par la décision qui la cite. Après 1959, une date seule reste
        ambiguë et la loi n'est pas identifiée."""
        if jour >= "1959":
            return None
        lignes = self.lois_anciennes.get(jour, [])
        if len(lignes) > 1:
            # plusieurs lois le même jour : celle dont le titre suit la date dans la décision
            suite = lois_anciennes.cle(texte)
            lignes = [x for x in lignes if lois_anciennes.cle(lois_anciennes.objet(x["titre"])) in suite]
        if len(lignes) != 1:
            self.rapport.alerte(f"QPC {d.numero} : loi du {jour} citée, absente de lois_anciennes.csv")
            return None
        ligne, date = lignes[0], dt.date.fromisoformat(jour)
        cid = ligne["cid_legifrance"] or None
        loi = (
            Loi.objects.filter(cid_legifrance=cid).first()
            if cid
            else Loi.objects.filter(cle_date=date).first()
        )
        if loi:
            return loi
        url = f"{an.LEGIFRANCE_JORF}{cid}" if cid else d.url_cc
        trace = _trace(brut, cid or d.identifiant_source, url)
        return self._nouvelle_loi(
            None, date, ligne["titre"], False, trace, d, cid=cid, cle_date=None if cid else date
        )

    def _nouvelle_loi(
        self, ref, date, titre, presente_senat, trace, d, cid=None, cle_date=None
    ) -> Loi | None:
        if date >= self.debut_15e:
            # AN et DOLE couvrent toutes les lois depuis la 15e : une absence serait une erreur de lecture,
            # et la loi changerait le dénominateur de I3
            self.rapport.alerte(f"QPC {d.numero} : loi {ref or cid} citée, absente de l'AN et de DOLE")
            return None
        loi = Loi.objects.create(
            numero=ref,
            cid_legifrance=cid,
            cle_date=cle_date,
            date_promulgation=date,
            titre=titre,
            nature=self.nature_loi_dole(titre),
            presente_senat=presente_senat,
            hors_periode=date < DEBUT_JALON2,
            **trace,
        )
        if ref:
            self.lois_par_numero[ref] = loi
        self.rapport.comptes["lois_ajoutees_par_les_qpc"] += 1
        return loi

    def tables_cc(self):
        """Tables analytiques du Conseil (donnees/tables_cc.py) : rubriques par chemin d'intitulés, et
        passages des décisions DC et QPC rangés sous chacune. Extraits reproduits sans altération (décision
        du porteur du 11/11/2026)."""
        decisions = {(d.nature, d.numero): d for d in DecisionCC.objects.all()}
        rubriques: dict[str, RubriqueTable] = {}

        def rubrique(intitules: list[str], numero: str) -> RubriqueTable:
            """Rubrique et ses parents, en mémoire ; tables lues de la plus ancienne à la plus récente : la
            dernière donne l'intitulé affiché et le numéro."""
            cle = tables_cc.cle_rubrique(intitules)
            if cle not in rubriques:
                parent = rubrique(intitules[:-1], numero.rsplit(".", 1)[0]) if len(intitules) > 1 else None
                rubriques[cle] = RubriqueTable(cle=cle, parent=parent)
            rubriques[cle].chemin, rubriques[cle].numero_annee = " › ".join(intitules), numero
            return rubriques[cle]

        objets, hors_decisions = [], 0
        for brut in sorted(_bruts(Source.CC_TABLES, "texte"), key=lambda b: b.contenu["annee"]):
            for numero, nature, reference, num, chemin, extrait in tables_cc.entrees(brut.contenu["texte"]):
                d = decisions.get((nature, numero))
                if d is None:
                    hors_decisions += 1  # autres natures (élections…) ou décisions hors période
                    continue
                objets.append(
                    ClassementTable(
                        decision=d,
                        paragraphes=tables_cc.paragraphes(reference),
                        rubrique=rubrique(tables_cc.niveaux(chemin), num),
                        annee_table=brut.contenu["annee"],
                        extrait=extrait,
                        brut=brut,
                    )
                )
        # parents enregistrés avant leurs enfants
        for r in sorted(rubriques.values(), key=lambda r: r.cle.count(" › ")):
            r.parent = r.parent  # rattache l'identifiant du parent, enregistré au tour précédent
            r.save()
        for o in objets:
            o.rubrique = o.rubrique
        ClassementTable.objects.bulk_create(objets, batch_size=2000)
        self.rapport.comptes["tables_cc_passages"] = len(objets)
        self.rapport.comptes["tables_cc_passages_hors_decisions"] = hors_decisions
        self.rapport.comptes["tables_cc_rubriques"] = len(rubriques)

    def classements_c1(self):
        """C1 : famille de chaque censure au fond (donnees/correspondance.py, règles du 08/11/2026).

        - censure retrouvée dans les tables du Conseil : famille de ses rubriques (table de correspondance) ;
        - censure « par voie de conséquence » non retrouvée : classement de la censure dont elle découle ;
        - sinon (décision pas encore couverte par les tables, ou passage non repris) : classement provisoire
          par les règles de lecture.
        La table de correspondance versionnée fait foi ; sa copie en base est rechargée ici."""
        regles = correspondance.charger(correspondance.FICHIER)
        familles = {f.numero: f for f in FamilleNorme.objects.all()}
        aujourd_hui = dt.date.today()
        copies = []
        for r in RubriqueTable.objects.all():
            fam, precision = correspondance.famille(r.chemin, regles)
            if fam and fam in "123456":
                ecrite = precision == len(tables_cc.niveaux(r.chemin))
                copies.append(
                    CorrespondanceRubrique(
                        rubrique=r,
                        famille=familles[int(fam)],
                        origine=CorrespondanceRubrique.Origine.ECRITE
                        if ecrite
                        else CorrespondanceRubrique.Origine.DEDUITE,
                        version=correspondance.REGLES_VERSION,
                        date=aujourd_hui,
                    )
                )
        CorrespondanceRubrique.objects.bulk_create(copies, batch_size=2000)
        entrees = defaultdict(list)
        for ct in ClassementTable.objects.select_related("rubrique").order_by("annee_table", "id"):
            entrees[ct.decision_id].append(
                ("", "", "", ct.rubrique.numero_annee, ct.rubrique.chemin, ct.extrait)
            )
        censures_fond = list(
            Censure.objects.filter(motif=Censure.Motif.FOND)
            .order_by("decision_id", "rang")
            .select_related("decision")
        )
        classements, secondaires, precedente = [], [], {}
        for c in censures_fond:
            principale_regle, secondaires_regle = self.regles_censures[(c.decision_id, c.rang)]
            r0 = str(principale_regle)
            res = correspondance.classer(c.extrait, r0, entrees.get(c.decision_id, []), regles)
            if res is not None:
                p, fams, cas, _ = res
                departage = (
                    ClassementCensure.Departage.PAR_DEFAUT
                    if "par défaut" in cas
                    else ClassementCensure.Departage.REGLES
                    if "règles" in cas
                    else ClassementCensure.Departage.AUCUN
                )
                cl = (
                    int(p),
                    sorted(int(f) for f in fams if f != p),
                    ClassementCensure.Origine.TABLES,
                    departage,
                )
            elif c.par_consequence and precedente.get(c.decision_id):
                cl = precedente[c.decision_id]
            else:
                cl = (
                    principale_regle,
                    list(secondaires_regle),
                    ClassementCensure.Origine.PROVISOIRE,
                    "aucun",
                )
            precedente[c.decision_id] = cl
            p, sec, origine, departage = cl
            classements.append(
                ClassementCensure(
                    censure=c,
                    famille_principale=familles[p],
                    origine=origine,
                    departage=departage,
                    norme_lue=f"règles de lecture : famille {principale_regle}",
                    regles_version=correspondance.REGLES_VERSION,  # règles de lecture : sur la censure
                )
            )
            secondaires.append(sec)
        ClassementCensure.objects.bulk_create(classements, batch_size=2000)
        lien = ClassementCensure.familles_secondaires.through
        lien.objects.bulk_create(
            [
                lien(classementcensure_id=cl.id, famillenorme_id=f)
                for cl, sec in zip(classements, secondaires, strict=True)
                for f in sec
                if f != cl.famille_principale_id
            ],
            batch_size=2000,
        )
        for origine in ClassementCensure.Origine:
            self.rapport.comptes[f"c1_{origine.value}"] = sum(
                1 for cl in classements if cl.origine == origine
            )
        self.rapport.comptes["c1_rubriques_deduites"] = sum(
            1 for x in copies if x.origine == CorrespondanceRubrique.Origine.DEDUITE
        )

    def _loi_par_titre(
        self, titre: str, jour: dt.date, numero_decision: str, justification: str
    ) -> Loi | None:
        """Loi déférée d'une décision DC sans numéro de loi (site du Conseil, ou CONSTIT au champ vide) :
        loi unique de même titre promulguée dans les 31 jours qui suivent la décision (correction tracée et
        publiée)."""
        if not titre.lower().startswith("loi"):
            return None
        cle = _normaliser_titre(titre)
        candidates = [
            lo
            for lo in self.lois_par_numero.values()
            if lo.date_promulgation
            and 0 <= (lo.date_promulgation - jour).days <= 31
            and _normaliser_titre(lo.titre) == cle
        ]
        if len(candidates) != 1:
            self.rapport.alerte(
                f"Décision {numero_decision} : loi déférée « {titre[:80]} » introuvable par son titre "
                f"({len(candidates)} candidates)"
            )
            return None
        loi = candidates[0]
        self._correction(
            "DecisionCC",
            numero_decision,
            "loi",
            "",
            loi.numero,
            justification,
            f"Loi {loi.numero} du {loi.date_promulgation} : « {loi.titre[:100]} »",
        )
        return loi

    def _organique_homonyme(self, loi: Loi, titre_decision: str) -> Loi | None:
        """Décision sur une loi organique dont CONSTIT donne le numéro de la loi ordinaire promulguée le
        même jour, de même titre (2010-619 DC, 2011-626 DC ; constaté le 14/11/2026) : la loi organique."""
        if loi.nature == Loi.Nature.ORGANIQUE or not titre_decision.lower().startswith("loi organique"):
            return None
        titre = _normaliser_titre(loi.titre)
        candidates = [
            lo
            for lo in self.lois_par_numero.values()
            if lo.nature == Loi.Nature.ORGANIQUE
            and lo.date_promulgation == loi.date_promulgation
            and _normaliser_titre(lo.titre) == titre
        ]
        return candidates[0] if len(candidates) == 1 else None

    def _loi_deferee(self, loi_def, numero_decision: str, titre_decision: str = "") -> Loi | None:
        loi = self._loi_deferee_par_numero(loi_def, numero_decision)
        organique = self._organique_homonyme(loi, titre_decision) if loi is not None else None
        if organique is None:
            return loi
        self._correction(
            "DecisionCC",
            numero_decision,
            "loi",
            loi.numero,
            organique.numero,
            "Décision sur une loi organique, numéro de la loi ordinaire de même titre et de même date",
            f"Titre de la décision : « {titre_decision[:100]} » ; loi {organique.numero} : "
            f"« {organique.titre[:100]} »",
        )
        return organique

    def _loi_deferee_par_numero(self, loi_def, numero_decision: str) -> Loi | None:
        if loi_def is None or not (loi_def.get("num") or "").strip():
            return None
        brut_num = loi_def.get("num")
        num = brut_num.strip()
        if num != brut_num:
            self._correction(
                "DecisionCC",
                numero_decision,
                "loi",
                brut_num,
                num,
                "Espaces superflus dans le numéro de loi (CONSTIT)",
                "",
            )
        if num in self.lois_par_numero:
            return self.lois_par_numero[num]
        # Numéro introuvable : loi promulguée le même jour, de titre proche (contrôle publié)
        jour = _jour(loi_def.get("date"))
        titre = _normaliser_titre(loi_def.text or "")[:40]
        candidates = [
            lo
            for lo in self.lois_par_numero.values()
            if lo.date_promulgation == jour and titre and titre in _normaliser_titre(lo.titre)
        ]
        if len(candidates) == 1:
            loi = candidates[0]
            self._correction(
                "DecisionCC",
                numero_decision,
                "loi",
                num,
                loi.numero,
                "Numéro de loi introuvable ; loi unique promulguée le même jour, de même titre",
                f"Loi {loi.numero} du {jour} : « {loi.titre[:100]} »",
            )
            return loi
        self.rapport.alerte(f"Décision {numero_decision} : loi déférée {num} introuvable")
        return None

    # ---------- corrections ----------

    def _correction(self, entite, identifiant, champ, valeur_source, valeur_retenue, justification, preuve):
        Correction.objects.create(
            entite=entite,
            identifiant=identifiant,
            champ=champ,
            valeur_source=valeur_source,
            valeur_retenue=valeur_retenue,
            justification=f"Automatique — {justification}",
            preuve=preuve,
        )
        self.rapport.comptes["corrections_automatiques"] += 1

    # ---------- exécution ----------

    def detacher_groupes(self) -> list:
        """Clés vers les groupes hors des faits reconstruits (occurrences du jalon 3, importées à part) :
        uid du groupe relevés, puis clé remise à vide pour que les groupes puissent être recréés."""
        liens = []
        for rel in GroupePolitique._meta.related_objects:
            if rel.related_model in FAITS_RECONSTRUITS:
                continue
            champ = rel.field.name
            uids = dict(
                rel.related_model.objects.filter(**{f"{champ}__isnull": False}).values_list(
                    "pk", f"{champ}__uid"
                )
            )
            rel.related_model.objects.filter(pk__in=uids).update(**{champ: None})
            liens.append((rel.related_model, champ, uids))
        return liens

    def rattacher_groupes(self, liens: list):
        """Relie de nouveau par uid (identifiant de l'organe à l'AN, stable d'une collecte à l'autre)."""
        for modele, champ, uids in liens:
            objets = list(modele.objects.filter(pk__in=uids))
            perdus = 0
            for o in objets:
                setattr(o, champ, self.grp.get(uids[o.pk]))
                perdus += getattr(o, champ) is None
            modele.objects.bulk_update(objets, [champ], batch_size=2000)
            cle = f"{modele._meta.label_lower}.{champ}"
            self.rapport.comptes[f"groupes_rattaches_{cle}"] = len(objets) - perdus
            if perdus:
                self.rapport.alerte(f"{perdus} {cle} dont le groupe a disparu de la collecte : lien retiré")

    def dissolutions(self):
        """Décrets de dissolution depuis 1990 (fonds JORF), groupements nommés dans leurs articles, et
        décisions
        du Conseil d'État qui les jugent (donnees/dissolutions.py ; docs/synthese/sources.md, fiche 1)."""
        textes, articles = {}, defaultdict(list)
        for brut in _bruts(Source.JORF, "xml"):
            if brut.identifiant_source.startswith("JORFARTI"):
                a = dissolutions.lire_article(brut.contenu["xml"])
                articles[a["cid"]].append(a)
            else:
                textes[brut.identifiant_source] = brut
        lus = []
        for cid, brut in textes.items():
            d = dissolutions.lire_decret(brut.contenu["xml"])
            if not d["fondement"] or d["date_texte"] is None or d["date_texte"] < dissolutions.DEBUT:
                continue
            groupes = [
                g
                for a in sorted(articles[cid], key=lambda a: a["num"])
                for g in dissolutions.groupements(a["texte"])
            ]
            textes_articles = " ".join(a["texte"] for a in articles[cid])
            motifs = (
                dissolutions.alineas(f"{d['visas']} {textes_articles}") if d["fondement"] == "csi" else []
            )
            decret = DecretDissolution.objects.create(
                nor=d["nor"], date=d["date_texte"], date_publication=d["date_publication"], titre=d["titre"],
                fondement=d["fondement"], noms_lus=bool(groupes), alineas=",".join(motifs),
                **_trace(brut, cid, f"https://www.legifrance.gouv.fr/jorf/id/{cid}"),
            )  # fmt: skip
            GroupementDissous.objects.bulk_create(
                [
                    GroupementDissous(decret=decret, ordre=i, **g)
                    for i, g in enumerate(groupes or [{"nom": "", "nature": ""}])
                ]
            )
            lus.append({"cid": cid, "date_texte": d["date_texte"], "groupements": groupes, "objet": decret,
                        "fondement": d["fondement"]})  # fmt: skip
        par_cid = {d["cid"]: d["objet"] for d in lus}
        # adresse Légifrance de chaque décision (fonds JADE), par numéro de dossier et date
        legifrance = {}
        for brut in _bruts(Source.JADE, "xml"):
            x = brut.contenu["xml"]
            numero, date = re.search(r"<NUMERO>([^<]*)", x), re.search(r"<DATE_DEC>([^<]*)", x)
            if numero and date:
                legifrance[(numero.group(1).strip(), date.group(1).strip())] = brut.identifiant_source
        sans_decret = 0
        for brut in _bruts(Source.CE_DECISIONS, "xml"):
            r = dissolutions.lire_decision(brut.contenu["xml"])
            if r is None:
                continue
            # recours retenus : sur l'article L. 212-1 ; les décrets de supporters (code du sport)
            # n'y entrent pas
            cids, mode = dissolutions.rattacher(r, [d for d in lus if d["fondement"] != "sport"])
            if not cids:
                sans_decret += 1  # décret antérieur à 1990 ou hors série : décision non retenue
                continue
            recours = RecoursDissolution.objects.create(
                numero=r["numero"], date_lecture=r["date_lecture"], formation=r["formation"],
                refere=r["refere"], type_recours=r["type_recours"], solution=r["solution"],
                ecli=r["ecli"], rattachement=mode,
                **_trace(brut, brut.identifiant_source, _url_ceta(legifrance, r)),
            )  # fmt: skip
            recours.decrets.set([par_cid[c] for c in cids])
            if mode == "ambigu":
                self.rapport.alerte(
                    f"recours {r['numero']} : décret attaqué ambigu ({len(cids)} décrets le même jour)"
                )
        self.rapport.comptes["decrets_dissolution"] = len(lus)
        self.rapport.comptes["groupements_dissous"] = GroupementDissous.objects.count()
        self.rapport.comptes["recours_dissolution"] = RecoursDissolution.objects.count()
        self.rapport.comptes["recours_dissolution_sans_decret"] = sans_decret

    def ordonnances(self):
        """Ordonnances publiées depuis la Constitution de 1958 (fonds JORF), articles de loi qui les ratifient
        ou habilitent le Gouvernement à en prendre, et première ratification expresse de chacune
        (donnees/ordonnances.py ; docs/synthese/sources.md, fiche 2)."""
        par_numero = defaultdict(list)
        articles = []
        for brut in _bruts(Source.JORF_ORDONNANCES, "xml"):
            cid = brut.identifiant_source
            if cid.startswith("JORFARTI"):
                a = ordonnances.lire_article(brut.contenu["xml"])
                if a["ratifiees"] or a["habilite"]:
                    articles.append((brut, a))
                continue
            o = ordonnances.lire_ordonnance(brut.contenu["xml"])
            # ordonnances de juges (sans numéro) et textes antérieurs à 1958 : hors série
            if not o["numero"] or o["date_texte"] is None or o["date_texte"] < ordonnances.CONSTITUTION_1958:
                continue
            par_numero[o["numero"]].append(
                Ordonnance(
                    numero=o["numero"], nor=o["nor"], date=o["date_texte"],
                    date_publication=o["date_publication"], titre=o["titre"], fondement=o["fondement"],
                    **_trace(brut, cid, f"https://www.legifrance.gouv.fr/jorf/id/{cid}"),
                )
            )  # fmt: skip
        # même numéro publié deux fois (rectificatif au NOR terminé par « Z » ou « F », sans visa ; texte
        # publié deux fois) : le texte qui porte le visa de la Constitution, sinon le premier publié, est
        # gardé (mesure du 29/11/2026 : 89 doublons, tous dans ce cas)
        doublons = 0
        for numero, liste in par_numero.items():
            if len(liste) > 1:
                liste.sort(
                    key=lambda x: (not x.fondement, x.date_publication or dt.date.max, x.identifiant_source)
                )
                doublons += len(liste) - 1
                par_numero[numero] = liste[:1]
        Ordonnance.objects.bulk_create([o for liste in par_numero.values() for o in liste])
        ArticleLoiOrdonnances.objects.bulk_create(
            [
                ArticleLoiOrdonnances(
                    loi_cid=a["loi_cid"], loi_numero=a["loi_numero"], loi_date=a["loi_date"],
                    loi_titre=a["loi_titre"], article=a["article"], habilite=a["habilite"],
                    ratifie=bool(a["ratifiees"]),
                    **_trace(brut, brut.identifiant_source,
                             f"https://www.legifrance.gouv.fr/jorf/article_jo/{brut.identifiant_source}"),
                )
                for brut, a in articles
            ]
        )  # fmt: skip
        objets = {x.identifiant_source: x for x in ArticleLoiOrdonnances.objects.all()}
        inconnues, ratifiees = set(), {}

        # première ratification : la loi la plus ancienne, jamais antérieure à l'ordonnance
        def ordre(x):
            return (x[1]["loi_date"] or dt.date.max, x[0].identifiant_source)

        for brut, a in sorted(articles, key=ordre):
            for numero in a["ratifiees"]:
                candidates = par_numero.get(numero, [])
                if not candidates:
                    inconnues.add(numero)
                    continue
                o = candidates[0]
                if o.pk not in ratifiees and (a["loi_date"] is None or a["loi_date"] >= o.date):
                    ratifiees[o.pk] = objets[brut.identifiant_source]
        for pk, article in ratifiees.items():
            Ordonnance.objects.filter(pk=pk).update(ratification=article)
        self.rapport.comptes["ordonnances"] = Ordonnance.objects.count()
        self.rapport.comptes["ordonnances_ratifiees"] = len(ratifiees)
        self.rapport.comptes["ordonnances_doublons"] = doublons
        self.rapport.comptes["articles_loi_ordonnances"] = len(articles)
        # numéros cités sans ordonnance connue : lacunes du stock avant 2000, ordonnances de 1958 (article 92)
        self.rapport.comptes["ratifications_sans_ordonnance"] = len(inconnues)

    def regimes(self):
        """Déclarations, prorogations et fins de l'état d'urgence et de l'état d'urgence sanitaire, lues
        phrase par phrase dans les articles du fonds JORF (donnees/regimes.py ; docs/synthese/sources.md,
        fiche 3)."""
        actes = []
        for brut in _bruts(Source.JORF_REGIMES, "xml"):
            a = regimes.lire_article(brut.contenu["xml"])
            url = f"https://www.legifrance.gouv.fr/jorf/article_jo/{brut.identifiant_source}"
            for n, x in enumerate(a["actes"], 1):
                actes.append(
                    ActeRegimeException(
                        texte_cid=a["texte_cid"], nature=a["nature"], numero=a["numero"], date=a["date"],
                        date_publication=a["date_publication"], titre=a["titre"], article=a["article"],
                        acte=x["acte"], regime=x["regime"], debut=x["debut"], fin=x["fin"],
                        territoire=x["territoire"], cites=x["cites"], phrase=x["phrase"],
                        **_trace(brut, f"{brut.identifiant_source}#{n}", url),
                    )
                )  # fmt: skip
        ActeRegimeException.objects.bulk_create(actes)
        self.rapport.comptes["actes_regimes"] = len(actes)

    def actes_structurants(self):
        """Registre des actes structurants (donnees/actes.py ; docs/synthese/etude-registre-actes.md) : un
        acte par texte, inscrit par nature (lois constitutionnelles et organiques) ou par les articles qui
        modifient un texte de la liste ; une modification par article et texte modifié, phrase citée."""
        textes, mods = {}, []
        for brut in _bruts(Source.JORF_ACTES, "xml"):
            xml = brut.contenu["xml"]
            if brut.identifiant_source.startswith("JORFTEXT"):
                v = actes.lire_version(xml)
                # une version par texte suffit ; celle d'un article donne les mêmes champs
                textes.setdefault(brut.identifiant_source, (brut, v))
                continue
            a = actes.lire_article(xml)
            if not a["texte_cid"] or not a["modifications"]:
                continue
            textes.setdefault(a["texte_cid"], (brut, a))
            mods.append((brut, a))
        objets = {}
        for cid, (brut, t) in textes.items():
            if t["nature"] not in ActeStructurant.Nature.values:
                continue
            objets[cid] = ActeStructurant(
                nature=t["nature"], numero=t["numero"], date=t["date"],
                date_publication=t["date_publication"], titre=t["titre"], **_trace(brut, cid, f"https://www.legifrance.gouv.fr/jorf/id/{cid}"),
            )  # fmt: skip
        ActeStructurant.objects.bulk_create(objets.values())
        lignes = [
            ModificationActe(
                acte=objets[a["texte_cid"]],
                texte_modifie=cle,
                article=a["article"][:20],
                phrase=phrase,
                **_trace(
                    brut,
                    f"{brut.identifiant_source}#{cle}",
                    f"https://www.legifrance.gouv.fr/jorf/article_jo/{brut.identifiant_source}",
                ),
            )  # fmt: skip
            for brut, a in mods
            if a["texte_cid"] in objets
            for cle, phrase in a["modifications"].items()
        ]
        ModificationActe.objects.bulk_create(lignes)
        self.rapport.comptes["actes_structurants"] = len(objets)
        self.rapport.comptes["modifications_actes"] = len(lignes)

    def decrets_revision(self):
        """Décrets de référendum et de convocation du Congrès (donnees/revisions.py ; étude du 11/12/2026)."""
        objets = {}
        for brut in _bruts(Source.JORF_REVISIONS, "xml"):
            d = revisions.lire_decret(brut.contenu["xml"])
            objets[brut.identifiant_source] = DecretRevision(
                **d, **_trace(brut, brut.identifiant_source, f"https://www.legifrance.gouv.fr/jorf/id/{brut.identifiant_source}"),
            )  # fmt: skip
        DecretRevision.objects.bulk_create(objets.values())
        self.rapport.comptes["decrets_revision"] = len(objets)

    def titres_journal_officiel(self):
        """Textes du Journal officiel dont le titre porte un mot du registre des listes
        (donnees/titres_jo.py ; docs/jalon3/titres-journal-officiel.md) : classe lue dans la relecture
        versionnée ; publiés seulement les emplois d'une expression active du registre."""
        dossier = Path(settings.RACINE_DEPOT) / "docs/jalon3"
        relecture = titres_jo.lire_relecture(dossier / "titres-jo-relecture.csv")
        liste_motifs = titres_jo.motifs(dossier / "registre.json")
        actives = titres_jo.actives(dossier / "registre.json")
        objets = {}
        for brut in _bruts(Source.JORF_TITRES, "xml"):
            v = titres_jo.lire_version(brut.contenu["xml"])
            presents = titres_jo.mots(v["titre"], liste_motifs)
            if not presents or v["date_publication"] is None:
                continue
            classe, raison = titres_jo.classe(brut.identifiant_source, v["titre"], relecture)
            objets[brut.identifiant_source] = TitreJournalOfficiel(
                nature=v["nature"][:30], numero=v["numero"][:30], date=v["date"],
                date_publication=v["date_publication"], titre=v["titre"], mots=presents, classe=classe,
                raison=raison[:200],
                publie=classe == "emploi" and any(m["expression"] in actives for m in presents),
                **_trace(brut, brut.identifiant_source, f"https://www.legifrance.gouv.fr/jorf/id/{brut.identifiant_source}"),
            )  # fmt: skip
        TitreJournalOfficiel.objects.bulk_create(objets.values())
        self.rapport.comptes["titres_journal_officiel"] = len(objets)
        self.rapport.comptes["titres_journal_officiel_publies"] = sum(o.publie for o in objets.values())
        self.rapport.comptes["titres_journal_officiel_a_relire"] = sum(
            o.classe == "à relire" for o in objets.values()
        )

    def historique_49(self):
        """Engagements et motions des législatures 1 à 14, lus dans les pages « depuis 1958 » de l'Assemblée
        (donnees/historique49.py ; docs/synthese/sources.md, fiche 5), avec leurs corrections datées."""
        pages = {b.identifiant_source: b for b in _bruts(Source.AN_HISTORIQUE_49, "lignes")}
        appliquees = set()

        def corriger(alinea, fait):
            c = historique49.correction(alinea, fait)
            if not c:
                return
            champ, valeur, justification, preuve = c
            self._correction(
                "MotionHistorique" if alinea == "49-2" else "EngagementHistorique",
                fait["cle"], champ, str(fait[champ]), valeur, justification, preuve,
            )  # fmt: skip
            fait[champ] = dt.date.fromisoformat(valeur)
            appliquees.add(fait["cle"])

        motions = []
        if brut := pages.get("49-3"):
            for e in historique49.engagements(brut.contenu["lignes"]):
                corriger("49-3", e)
                engagement = EngagementHistorique.objects.create(
                    legislature=e["legislature"], gouvernement=e["gouvernement"][:60], texte=e["texte"],
                    date=e["date"], budgetaire=e["budgetaire"], **_trace(brut, e["cle"], brut.contenu["url"]),
                )  # fmt: skip
                for n, m in enumerate(e["motions"], 1):
                    motions.append(
                        MotionHistorique(
                            alinea=3, legislature=e["legislature"], engagement=engagement,
                            date_depot=m["date_depot"], date_vote=m["date_vote"],
                            majorite_requise=m["majorite_requise"], voix_pour=m["voix_pour"],
                            adoptee=m["adoptee"], **_trace(brut, f"{e['cle']}#{n}", brut.contenu["url"]),
                        )
                    )  # fmt: skip
        if brut := pages.get("49-2"):
            for m in historique49.motions_spontanees(brut.contenu["lignes"]):
                corriger("49-2", m)
                motions.append(
                    MotionHistorique(
                        alinea=2, legislature=m["legislature"], date_depot=m["date_depot"],
                        date_vote=m["date_vote"], auteurs=m["auteurs"], objet=m["objet"],
                        premier_ministre=m["premier_ministre"][:60], majorite_requise=m["majorite_requise"],
                        voix_pour=m["voix_pour"], adoptee=m["adoptee"],
                        **_trace(brut, m["cle"], brut.contenu["url"]),
                    )
                )  # fmt: skip
        MotionHistorique.objects.bulk_create(motions)
        if pages and len(appliquees) < len(historique49.CORRECTIONS):
            # la page a été corrigée par l'Assemblée, ou la ligne a changé : la correction est à revoir
            n = len(historique49.CORRECTIONS) - len(appliquees)
            self.rapport.alerte(f"Historique du 49.3 : {n} correction(s) sans objet")
        self.rapport.comptes["engagements_historiques"] = EngagementHistorique.objects.count()
        self.rapport.comptes["motions_historiques"] = len(motions)

    def nominations_conseil(self):
        """Membres du Conseil constitutionnel depuis 1959 (page des membres) et parcours de chacun (sa fiche),
        avec la personne qui exerçait l'autorité de nomination (donnees/nominations_conseil.py)."""
        bruts = {b.identifiant_source: b for b in _bruts(Source.CC_MEMBRES, "html")}
        liste = bruts.get("liste")
        if liste is None:
            return
        titulaires = nominations_conseil.autorites()
        objets = []
        for m in nominations_conseil.lire_liste(liste.contenu["html"]):
            url = nominations_conseil.SITE + m["chemin"]
            fiche = bruts.get(url)
            objets.append(
                NominationConseil(
                    nom=m["nom"], qualite=m["qualite"], autorite=m["autorite"],
                    titulaire=nominations_conseil.titulaire(m["autorite"], m["date_nomination"], titulaires),
                    date_nomination=m["date_nomination"], date_debut=m["date_debut"], date_fin=m["date_fin"],
                    texte_fonction=m["texte_fonction"][:200], texte_nomination=m["texte_nomination"][:300],
                    observation=m["observation"][:300],
                    fiche=nominations_conseil.lire_fiche(fiche.contenu["html"]) if fiche else [],
                    **_trace(fiche or liste, m["chemin"], url),
                )
            )  # fmt: skip
        NominationConseil.objects.bulk_create(objets)
        self.rapport.comptes["nominations_conseil"] = len(objets)
        self.rapport.comptes["nominations_conseil_sans_fiche"] = sum(1 for o in objets if not o.fiche)
        self.rapport.comptes["nominations_conseil_sans_titulaire"] = sum(
            1 for o in objets if o.qualite == "nomme" and not o.titulaire
        )
        self.votes_nominations(objets)

    def votes_nominations(self, nominations):
        """Votes des commissions des lois (référentiel versionné), reliés à la nomination qu'ils précèdent."""
        votes = []
        for v in nominations_conseil.votes():
            votes.append(
                VoteCommissionNomination(
                    nomination=nominations_conseil.nomination_du_vote(v, nominations),
                    nom=v["nom"], autorite=v["autorite"], chambre=v["chambre"], date=v["date"],
                    votants=v["votants"], blancs_nuls=v["blancs_nuls"], exprimes=v["exprimes"],
                    pour=v["pour"], contre=v["contre"], url_source=v["source"], remarque=v["remarque"],
                )
            )  # fmt: skip
        VoteCommissionNomination.objects.bulk_create(votes)
        self.rapport.comptes["votes_nominations"] = len(votes)
        self.rapport.comptes["votes_nominations_sans_nomination"] = sum(1 for v in votes if not v.nomination)

    def executer(self) -> Rapport:
        liens = self.detacher_groupes()
        for modele in FAITS_RECONSTRUITS:
            modele.objects.all().delete()
        Correction.objects.filter(justification__startswith="Automatique").delete()
        self.legislatures()
        self.gouvernements()
        self.groupes()
        self.rattacher_groupes(liens)
        self.composition_senat()
        self.dossiers()
        self.lois()
        self.themes()
        self.scrutins()
        self.engagements_et_motions()
        self.decisions()
        self.tables_cc()
        self.classements_c1()
        self.dissolutions()
        self.ordonnances()
        self.regimes()
        self.actes_structurants()
        self.titres_journal_officiel()
        self.decrets_revision()
        self.historique_49()
        self.nominations_conseil()
        return self.rapport


def transformer() -> Rapport:
    # Une seule transaction pour toute la reconstruction : si une étape échoue, la base garde les
    # faits de la veille (pas de tables vides ni à moitié reconstruites, liens de groupe conservés).
    # Ne pas poser @transaction.atomic sur une méthode de Transformation à la place : un décorateur
    # déplacé par l'insertion d'une méthode (c5fe1c7, 05/12/2026) avait rendu executer non atomique.
    with transaction.atomic():
        return Transformation().executer()


def composition(jour: dt.date) -> dict[str, int]:
    """Effectif de chaque groupe à une date (députés distincts), d'après AMO30."""
    effectifs = defaultdict(set)
    for groupe, acteur in (
        AppartenanceGroupe.objects.filter(date_debut__lte=jour)
        .exclude(date_fin__lt=jour)
        .values_list("groupe__uid", "acteur")
    ):
        effectifs[groupe].add(acteur)
    return {g: len(a) for g, a in effectifs.items()}
