"""Actes de l'exécutif : dissolutions, ordonnances, régimes d'exception, actes structurants, titres du
Journal officiel."""

import datetime as dt
import re
from collections import defaultdict
from pathlib import Path

from django.conf import settings

from collecte.models import Source
from donnees import (
    actes,
    dissolutions,
    ordonnances,
    regimes,
    titres_jo,
)
from donnees.models import (
    ActeRegimeException,
    ActeStructurant,
    ArticleLoiOrdonnances,
    DecretDissolution,
    GroupementDissous,
    ModificationActe,
    Ordonnance,
    RecoursDissolution,
    TitreJournalOfficiel,
)
from donnees.transformation.outils import (
    _bruts,
    _trace,
    _url_ceta,
)


class EtapesExecutif:
    """Étapes de la transformation (mélangées dans `Transformation`)."""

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
