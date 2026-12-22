"""Référentiels : législatures, sessions, gouvernements, groupes et composition du Sénat."""

import datetime as dt

from collecte.models import Source
from donnees import (
    an,
)
from donnees.legislatures import a_la_date
from donnees.models import (
    AppartenanceGroupe,
    AppartenanceGroupeSenat,
    Depute,
    Gouvernement,
    GroupePolitique,
    GroupeSenat,
    Legislature,
    LibelleGroupeSenat,
    Senateur,
    Session,
)
from donnees.sessions import annee_parlementaire, bornes_session_ordinaire, type_session
from donnees.transformation.outils import (
    _bruts,
    _circonscription,
    _jour,
    _mandat_a,
    _siege,
    _texte,
    _trace,
)


class EtapesReferentiel:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
        numero = a_la_date(((n, lg.date_debut) for n, lg in self.legs.items()), jour)
        return self.legs[numero] if numero is not None else None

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
