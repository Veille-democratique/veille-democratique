"""Étape de la transformation : arrêts de la Cour européenne des droits de l'homme contre la France et
leur exécution (jalon CEDH, étape f ; règles de docs/synthese/cedh-definitions.md)."""

from django.utils import timezone

from collecte import hudoc
from collecte.models import Source
from donnees import cedh
from donnees.models import ArretCedh, ExecutionCedh, StatCedhAnnuelle
from donnees.transformation.outils import _bruts, _trace


class EtapesCedh:
    def arrets_cedh(self, aujourdhui=None):
        aujourdhui = aujourdhui or timezone.localdate()
        fiches = {}
        for brut in _bruts(Source.CEDH_ARRETS, "colonnes"):
            champs = cedh.lire_arret(brut.contenu["colonnes"])
            if champs["date"] is None or not champs["titre"]:
                self.rapport.alerte(f"Fiche HUDOC {brut.identifiant_source} sans date ni titre : écartée")
                continue
            fiches[brut.identifiant_source] = (brut, {"itemid": brut.identifiant_source, **champs})
        executions = {}
        for brut in _bruts(Source.CEDH_EXECUTION, "resultats"):
            lu = cedh.lire_execution(brut.contenu["resultats"])
            if lu and brut.contenu.get("arret") in fiches:
                executions[brut.contenu["arret"]] = (brut, lu)
        definitifs = {i for i, (_b, e) in executions.items() if e["date_definitive"]}
        statuts = cedh.statuts([c for _b, c in fiches.values()], aujourdhui, definitifs)

        arrets = {}
        for itemid, (brut, champs) in fiches.items():
            lus = {k: v for k, v in champs.items() if k != "itemid"}
            arrets[itemid] = ArretCedh(
                statut=statuts[itemid][0], **lus, **_trace(brut, itemid, hudoc.lien_public(itemid))
            )
        ArretCedh.objects.bulk_create(arrets.values())
        renvoyes = []
        for itemid, (_statut, gc) in statuts.items():
            if gc:
                arrets[itemid].arret_grande_chambre = arrets[gc]
                renvoyes.append(arrets[itemid])
        ArretCedh.objects.bulk_update(renvoyes, ["arret_grande_chambre"])

        objets = [
            ExecutionCedh(
                arret=arrets[itemid],
                **{k: v for k, v in e.items() if k != "identifiant_source"},
                **_trace(brut, e["identifiant_source"], hudoc.lien_exec(e["identifiant_source"])),
            )
            for itemid, (brut, e) in executions.items()
        ]
        ExecutionCedh.objects.bulk_create(objets)
        c = self.rapport.comptes
        c["arrets_cedh"] = len(arrets)
        c["arrets_cedh_violation"] = sum(1 for a in arrets.values() if a.categorie == "violation")
        c["arrets_cedh_non_definitifs"] = sum(1 for a in arrets.values() if a.statut == "non définitif")
        c["arrets_cedh_renvoyes"] = len(renvoyes)
        c["executions_cedh"] = len(objets)
        tableaux = [StatCedhAnnuelle(**x) for x in cedh.stats()]
        StatCedhAnnuelle.objects.bulk_create(tableaux)
        c["stats_cedh_annees"] = len({s.annee for s in tableaux})
