"""Signalement par courriel des rubriques nouvelles des tables du Conseil (jalon 2, C1).

Règle décidée le 08/11/2026 (`docs/jalon2/jalon2-definitions.md`, § 2) : une rubrique absente de la table de
correspondance prend la famille de sa rubrique parente (« correspondance déduite du niveau supérieur ») et
**est signalée par courriel** ; sans parent connu, ses censures restent en « classement provisoire ». Aucune
validation manuelle n'est demandée : le courriel informe, il ne bloque rien.

Une rubrique est **nouvelle** quand tous ses passages viennent de tables intégrées depuis `depuis` (version du
texte vue pour la première fois). La première intégration des tables (aucune table plus ancienne) n'est pas
signalée : toutes les rubriques y seraient nouvelles.

Envoi : Postfix du VPS en local (127.0.0.1:25, relais OVH), sujet en ASCII (le relais refuse l'UTF-8 dans les
en-têtes), destinataire lu dans `/etc/observatoire/alerte.env` (`ALERTE_DESTINATAIRE`, hors dépôt, le même
que pour les courriels d'échec). Écrit le 12/11/2026.
"""

from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.core.mail import send_mail

from collecte.models import EnregistrementBrut, Source

from . import correspondance, tables_cc
from .models import ClassementTable


def destinataire(fichier: Path | None = None) -> str | None:
    """Adresse `ALERTE_DESTINATAIRE` du fichier d'alerte, ou None s'il manque (poste de développement)."""
    fichier = fichier or settings.ALERTE_FICHIER
    try:
        lignes = Path(fichier).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for ligne in lignes:
        cle, _, valeur = ligne.strip().partition("=")
        if cle.strip() == "ALERTE_DESTINATAIRE" and valeur.strip():
            return valeur.strip().strip("\"'")
    return None


def rubriques_nouvelles(depuis):
    """(première intégration ?, rubriques nouvelles sans correspondance écrite), triées par chemin.

    Chaque rubrique : dict(chemin, famille déduite ou None, passages, decisions, annees)."""
    tables = EnregistrementBrut.objects.filter(source=Source.CC_TABLES)
    if not tables.filter(premiere_collecte__date_collecte__lt=depuis).exists():
        return True, []
    # Champs utiles seulement : charger le brut de chaque passage (texte entier de la table, 8 421 passages)
    # dépassait 2 Go et a fait tuer la tâche de nuit le 13/11/2026
    passages = defaultdict(list)
    lignes = ClassementTable.objects.values(
        "rubrique_id",
        "rubrique__chemin",
        "annee_table",
        "decision__numero",
        "decision__nature",
        "brut__premiere_collecte__date_collecte",
    )
    for ligne in lignes.iterator(chunk_size=2000):
        passages[ligne["rubrique_id"]].append(ligne)
    nouvelles = [
        r_id
        for r_id, cts in passages.items()
        if all(ct["brut__premiere_collecte__date_collecte"] >= depuis for ct in cts)
    ]
    regles = correspondance.charger(correspondance.FICHIER)
    res = []
    for r_id in nouvelles:
        cts = passages[r_id]
        chemin = cts[0]["rubrique__chemin"]
        famille, precision = correspondance.famille(chemin, regles)
        if famille is not None and precision == len(tables_cc.niveaux(chemin)):
            continue  # chemin écrit tel quel dans la table de correspondance : rien à signaler
        res.append(
            {
                "chemin": chemin,
                "famille": famille,
                "passages": len(cts),
                "decisions": sorted({f"{ct['decision__numero']} {ct['decision__nature']}" for ct in cts}),
                "annees": sorted({ct["annee_table"] for ct in cts}),
            }
        )
    return False, sorted(res, key=lambda r: r["chemin"])


LIBELLES = {
    None: "aucune famille connue : censures en classement provisoire",
    "ignorée": "rubrique ignorée (déduite du niveau supérieur)",
    "article": "famille de l'article cité (déduite du niveau supérieur)",
}


def message(rubriques):
    """(sujet en ASCII, corps) du courriel."""
    n = len(rubriques)
    sujet = f"[observatoire] A LIRE : {n} rubrique(s) nouvelle(s) dans les tables du Conseil"
    lignes = [
        f"{n} rubrique(s) des tables analytiques du Conseil constitutionnel apparaissent pour la "
        "première fois et ne figurent pas dans la table de correspondance de C1 "
        "(backend/donnees/referentiels/correspondance_tables_cc.csv).",
        "",
        "Règle appliquée automatiquement (docs/jalon2/jalon2-definitions.md, § 2) : la rubrique prend "
        "la famille de sa rubrique parente, marquée « déduite du niveau supérieur » ; sans parent connu, "
        "ses censures restent en « classement provisoire ». Rien n'est bloqué ; aucune action n'est requise.",
        "Pour fixer une famille explicitement : ajouter le chemin au fichier de correspondance "
        "(PR, avec la date et la raison).",
        "",
    ]
    for r in rubriques:
        famille = LIBELLES.get(r["famille"], f"famille {r['famille']} (déduite du niveau supérieur)")
        decisions = ", ".join(r["decisions"][:5]) + (" …" if len(r["decisions"]) > 5 else "")
        lignes += [
            f"- {r['chemin']}",
            f"  {famille} ; {r['passages']} passage(s), tables {', '.join(map(str, r['annees']))} ; "
            f"{decisions}",
        ]
    return sujet, "\n".join(lignes) + "\n"


def signaler(depuis, sortie=print):
    """Envoie le courriel s'il y a des rubriques nouvelles ; renvoie leur nombre. Lève une exception si
    l'envoi échoue (la tâche de nuit échoue alors, et le courriel d'échec prend le relais)."""
    initiale, rubriques = rubriques_nouvelles(depuis)
    if initiale:
        sortie("Tables du Conseil : première intégration, rubriques nouvelles non signalées")
        return 0
    if not rubriques:
        return 0
    sujet, corps = message(rubriques)
    sortie(corps)
    adresse = destinataire()
    if adresse is None:
        sortie(f"Pas de destinataire ({settings.ALERTE_FICHIER} absent) : courriel non envoyé")
        return len(rubriques)
    send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [adresse])
    sortie(f"Courriel envoyé : {sujet}")
    return len(rubriques)
