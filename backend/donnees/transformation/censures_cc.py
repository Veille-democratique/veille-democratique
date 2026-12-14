"""Conseil constitutionnel : censures, dispositions censurées en QPC, lois citées, tables analytiques
et classement des censures (C1)."""

import datetime as dt
import re
from collections import Counter, defaultdict

from collecte import legifrance as api_legifrance
from collecte.models import EnregistrementBrut, Source
from donnees import (
    an,
    c5,
    correspondance,
    lois_anciennes,
    qpc,
    tables_cc,
)
from donnees import legifrance as historique
from donnees.censures import MOTIFS_MODELE, REGLES_VERSION, censures
from donnees.models import (
    Censure,
    ClassementCensure,
    ClassementTable,
    CorrespondanceRubrique,
    DecisionCC,
    DispositionCensuree,
    FamilleNorme,
    Loi,
    RubriqueTable,
)
from donnees.normes import norme_principale
from donnees.transformation.outils import (
    DEBUT_JALON2,
    _bruts,
    _trace,
)


class EtapesCensuresCC:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
