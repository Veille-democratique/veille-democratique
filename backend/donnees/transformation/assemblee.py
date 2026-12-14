"""Assemblée nationale : scrutins, engagements de l'article 49.3 et motions de censure, historique
depuis 1958."""

import datetime as dt

from collecte.models import Source
from donnees import (
    an,
    historique49,
)
from donnees.models import (
    Engagement493,
    EngagementHistorique,
    ModeRattachement,
    MotionCensure,
    MotionHistorique,
    Scrutin,
    ScrutinGroupe,
)
from donnees.transformation.outils import (
    FENETRE_VOTE_JOURS,
    _bruts,
    _jour,
    _par_uid_archive_recente,
    _trace,
)


class EtapesAssemblee:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
