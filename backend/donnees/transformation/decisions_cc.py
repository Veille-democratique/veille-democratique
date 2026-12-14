"""Conseil constitutionnel : décisions, présences, saisines, lois déférées et nominations."""

import datetime as dt
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from collecte import site_cc as site_cc_collecte
from collecte.models import Source
from donnees import (
    composition_conseil,
    decisions_historiques,
    nominations_conseil,
    qpc,
    revisions,
    site_cc,
)
from donnees.censures import normaliser
from donnees.models import (
    DecisionCC,
    DecisionHistoriqueCC,
    DecisionReferendumCC,
    Loi,
    LoiCiteeQPC,
    MembreConseil,
    NominationConseil,
    PresenceDecision,
    SaisineDC,
    VoteCommissionNomination,
)
from donnees.transformation.outils import (
    DEBUT_JALON2,
    SANS_NUMERO_CONSTIT,
    SANS_NUMERO_SITE_CC,
    SOURCE_MEMBRES,
    _bruts,
    _jour,
    _normaliser_titre,
    _trace,
)


class EtapesDecisionsCC:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
