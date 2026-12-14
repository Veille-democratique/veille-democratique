"""Dossiers législatifs, lois, thèmes et révisions de la Constitution."""

import datetime as dt
import re
import xml.etree.ElementTree as ET

from django.utils.text import slugify

from collecte.models import Source
from donnees import (
    an,
    lois_anciennes,
    revisions,
)
from donnees.models import (
    DecretRevision,
    DossierLegislatif,
    EtapeRevision,
    Loi,
    LoiTheme,
    TexteRevision,
    Theme,
)
from donnees.transformation.outils import (
    MOIS,
    TITRES_TRAITE,
    _bruts,
    _jour,
    _par_uid_archive_recente,
    _trace,
    decouper_themes,
)


class EtapesLois:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
