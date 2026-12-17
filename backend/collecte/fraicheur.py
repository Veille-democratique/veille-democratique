"""Alerte « source figée » : un fichier que la source republie d'habitude chaque jour n'a pas changé depuis
plusieurs jours (demande du porteur du 16/12/2026).

Cas d'origine : l'Assemblée n'a plus republié `Dossiers_Legislatifs.json.zip` (17e législature) après le
13/12/2026 à 01:16 UTC ; les 49.3 du 14/12 manquaient au site alors que la collecte, qui trouvait l'archive
« inchangée », ne signalait rien. La date de publication (`Last-Modified`) est relevée à chaque collecte, même
quand l'archive n'est pas retéléchargée.

Un courriel « A LIRE », sans échec de la tâche : le site n'y peut rien, il s'agit d'informer. Il part la
première nuit où le seuil est dépassé, puis une fois par semaine tant que la source reste figée (pas de
courriel chaque nuit pour un fait que personne ne peut corriger). Le journal de la tâche porte l'état chaque
nuit, pour la revue de nuit.
"""

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from donnees.signalements import destinataire

from .models import Collecte, Source

SEUIL_JOURS = 3
RAPPEL_JOURS = 7
# Fichiers republiés chaque nuit, week-end compris (constaté du 07 au 13/12/2026) : législature en cours
SURVEILLES = [
    (Source.AN_DOSSIERS, 17, "Dossiers_Legislatifs.json.zip"),
    (Source.AN_SCRUTINS, 17, "Scrutins.json.zip"),
]
# Ce qui manque au site quand un fichier est figé, en tout et par page d'indicateur (affichage sur le site,
# demande du porteur du 17/12/2026 : le lecteur doit savoir que les faits récents ne sont pas encore arrivés)
PAGES = {
    "Dossiers_Legislatifs.json.zip": (
        "les engagements de responsabilité, les motions de censure et les procédures accélérées récents",
        {
            "49-3": "les engagements de responsabilité les plus récents",
            "motions-de-censure": "les motions de censure les plus récentes",
            "procedure-acceleree": "les procédures accélérées les plus récentes",
        },
    ),
    "Scrutins.json.zip": ("les votes récents", {"motions-de-censure": "les votes les plus récents"}),
}


def etat_public(maintenant=None):
    """Fichiers figés, pour le site : source, fichier, législature, date de publication, âge, ce qui manque au
    site, et pour chaque page touchée ce qui y manque."""
    res = []
    for nom, publie, age in figees(maintenant):
        manque, pages = PAGES.get(nom, ("", {}))
        res.append(
            {
                "source": "Assemblée nationale",
                "fichier": nom,
                "legislature": next(leg for _, leg, n in SURVEILLES if n == nom),
                "publie_le": publie,
                "jours": age,
                "pages": pages,
                "manque": manque,
            }
        )
    return res


def figees(maintenant=None):
    """[(nom du fichier, date de publication, âge en jours entiers)] des fichiers surveillés dont la dernière
    collecte réussie porte une date de publication plus ancienne que le seuil."""
    maintenant = maintenant or timezone.now()
    res = []
    for source, legislature, nom in SURVEILLES:
        c = (
            Collecte.objects.filter(
                source=source,
                legislature=legislature,
                nom_fichier=nom,
                statut=Collecte.Statut.OK,
                last_modified__isnull=False,
            )
            .order_by("-date_collecte")
            .first()
        )
        if c is None:
            continue
        age = (maintenant - c.last_modified).days
        if age >= SEUIL_JOURS:
            res.append((nom, c.last_modified, age))
    return res


def signaler(maintenant=None, sortie=print):
    """Écrit l'état dans le journal ; envoie le courriel la nuit où le seuil est franchi, puis chaque
    semaine. Renvoie le nombre de fichiers figés. Un envoi impossible lève une exception (la tâche échoue
    alors, et le courriel d'échec prend le relais)."""
    liste = figees(maintenant)
    for nom, publie, age in liste:
        sortie(f"Source figée : {nom} publié le {publie:%d/%m/%Y à %H:%M} UTC, il y a {age} jours")
    a_envoyer = [f for f in liste if (f[2] - SEUIL_JOURS) % RAPPEL_JOURS == 0]
    if not a_envoyer:
        return len(liste)
    noms = ", ".join(nom for nom, _, _ in a_envoyer)
    sujet = f"[observatoire] A LIRE : source figee depuis {min(a for _, _, a in a_envoyer)} jours ({noms})"
    corps = "\n".join(
        [
            "Ces fichiers sont d'habitude republiés chaque nuit par l'Assemblée nationale, mais leur date de "
            "publication n'a pas changé depuis plusieurs jours :",
            "",
            *(
                f"- {nom} : publié le {publie:%d/%m/%Y à %H:%M} UTC, il y a {age} jours"
                for nom, publie, age in a_envoyer
            ),
            "",
            "La collecte ne voit pas d'échec : elle trouve chaque nuit la même archive. Les faits qui en "
            "dépendent (49.3, motions de censure, scrutins) n'arrivent donc plus sur le site. Rien n'est "
            "bloqué de notre côté ; aucune action n'est requise. Rappel dans une semaine si rien ne change.",
            "",
        ]
    )
    sortie(corps)
    adresse = destinataire()
    if adresse is None:
        sortie(f"Pas de destinataire ({settings.ALERTE_FICHIER} absent) : courriel non envoyé")
        return len(liste)
    send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [adresse])
    sortie(f"Courriel envoyé : {sujet}")
    return len(liste)
