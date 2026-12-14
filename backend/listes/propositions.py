"""Formulaire « Proposer un mot » (décision du porteur du 28/11/2026) : seul envoi de données ouvert au
public.

Un visiteur propose un mot ou une expression pour la liste d'attente, avec la liste visée (obligatoire,
parmi les listes publiées) et un motif facultatif. La proposition est enregistrée, jamais publiée telle
quelle : le porteur seul l'inscrit au registre s'il le souhaite (la revue de nuit la lui signale ;
administration Django en secours).

Aucune donnée personnelle n'est demandée ni gardée. Défenses : champ piège (réponse normale, rien
d'enregistré), corps JSON seulement (un formulaire d'un autre site ne peut pas l'envoyer sans requête
préalable CORS, refusée), longueurs bornées, adresses web refusées, 5 envois par visiteur et par jour
(empreinte HMAC de l'adresse et du jour ; en IPv6, le /64 compte comme un visiteur), 20 par réseau (/24 en
IPv4, /48 en IPv6), 30 envois par jour en tout (200 jusqu'au 14/12/2026 : audit de qualité du 13/12, S2,
pour que la file de 100 ne se remplisse pas en un jour), formulaire fermé tant que 100 propositions attendent
d'être traitées.

Un mot déjà au registre (expression, variante ou motif, quel que soit son statut ; demande du porteur du
06/12/2026) est signalé au visiteur dès l'envoi, avec sa fiche ; la proposition est gardée, déjà traitée
(statut « ajouté », précision « déjà au registre »), et ne compte pas dans les 100 qui attendent.
"""

import datetime as dt
import hashlib
import hmac
import ipaddress
import re
import unicodedata

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from ninja import Router, Schema, Status
from ninja.errors import HttpError

from listes.calculs import slug
from listes.importation import _cle
from listes.models import CompteurPropositions, Expression, PropositionMot

router = Router(tags=["listes de mots"])

PAR_VISITEUR = 5
PAR_RESEAU = 20  # /24 en IPv4, /48 en IPv6 : quelques adresses voisines ne remplissent plus la file (S2)
PAR_JOUR = 30
EN_ATTENTE = 100  # propositions non traitées au-delà desquelles le formulaire est fermé (porteur, 28/11/2026)
LIEN = re.compile(r"https?:|www\.|\.(?:com|net|org|ru|xyz|info|top)\b", re.IGNORECASE)
# Expression : lettres et chiffres, séparés par des espaces, apostrophes, tirets ou parenthèses (« mot(s) »).
# Les textes du formulaire sont lus par l'agent de la revue de nuit : rien d'autre n'y a sa place (audit de
# qualité du 13/12/2026, S1).
MOT = re.compile(r"[^\W_]+(?:[ '’()-][^\W_]*)*")  # un séparateur par tour : pas de retour arrière explosif
# Catégories Unicode refusées partout : contrôle (sauf saut de ligne et tabulation), mise en forme
# (caractères invisibles, inversion du sens d'écriture), usage privé, demi-codets.
CATEGORIES_REFUSEES = {"Cc", "Cf", "Co", "Cs"}


class Proposition(Schema):
    expression: str
    liste: str
    motif: str = ""
    # Champ piège : invisible pour un humain (caché par la page), rempli par les robots qui remplissent tout
    site: str = ""


def listes_publiees():
    """Listes et familles où un mot peut entrer : celles qui ont au moins une expression active."""
    return sorted(
        set(
            Expression.objects.filter(statut=Expression.Statut.ACTIVE)
            .exclude(liste__startswith="hors liste")
            .values_list("liste", flat=True)
        )
    )


def _adresse(request):
    """Adresse du visiteur : dernière valeur de X-Forwarded-For (ajoutée par Apache, la seule sûre), sinon
    REMOTE_ADDR (poste de développement)."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return xff.split(",")[-1].strip() if xff else request.META.get("REMOTE_ADDR", "")


def _cles(adresse):
    """Visiteur et réseau d'une adresse : l'adresse IPv4 et son /24 ; en IPv6, le /64 (une machine dispose en
    général de tout un /64) et le /48. Une adresse illisible compte pour elle-même, sans réseau."""
    try:
        ip = ipaddress.ip_address(adresse)
    except ValueError:
        return adresse, None
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.version == 4:
        return str(ip), str(ipaddress.ip_network(f"{ip}/24", strict=False))
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)), str(
        ipaddress.ip_network(f"{ip}/48", strict=False)
    )


def _empreinte(adresse, jour):
    cle = settings.SECRET_KEY.encode()
    return hmac.new(cle, f"{adresse}|{jour.isoformat()}".encode(), hashlib.sha256).hexdigest()


def _propre(texte):
    """Espaces réduits ; caractères de contrôle, invisibles et de mise en forme refusés."""
    if any(unicodedata.category(c) in CATEGORIES_REFUSEES and c not in "\n\t" for c in texte):
        raise HttpError(422, "Caractères non admis.")
    return " ".join(texte.split())


def deja_au_registre(expression):
    """Fiche du registre qui couvre déjà ce mot : même expression ou variante (casse, espaces et apostrophes
    ignorés, comme `marquer_propositions`), ou mot entier reconnu par son motif. Une fiche active ou en
    attente passe avant une fiche retirée ou hors liste. None si le mot est nouveau."""
    cle = _cle(expression)
    trouvees = []
    for e in Expression.objects.all():
        if cle in {_cle(x) for x in [e.expression, *e.variantes]}:
            trouvees.append(e)
            continue
        try:
            if re.fullmatch(rf"(?:{e.motif})", expression, re.IGNORECASE):
                trouvees.append(e)
        except re.error:
            continue
    if not trouvees:
        return None
    suivies = (Expression.Statut.ACTIVE, Expression.Statut.EN_ATTENTE)
    e = min(trouvees, key=lambda x: (x.statut not in suivies, x.liste, x.expression))
    return {
        "expression": e.expression,
        "liste": e.liste,
        "statut": e.statut,
        "slug": slug(e.expression) if e.statut == Expression.Statut.ACTIVE else None,
    }


# Durée de conservation des propositions traitées (ajoutées ou refusées), comptée depuis leur réception
# (décision du porteur du 14/12/2026, audit du 13/12/2026, O2). Les propositions encore à traiter restent.
CONSERVATION = dt.timedelta(days=365)


def purger_propositions() -> int:
    """Supprime les propositions traitées reçues il y a plus de CONSERVATION ; renvoie leur nombre."""
    limite = timezone.now() - CONSERVATION
    anciennes = PropositionMot.objects.filter(recue__lt=limite).exclude(statut=PropositionMot.Statut.PROPOSE)
    return anciennes.delete()[0]


def ouvert():
    return PropositionMot.objects.filter(statut=PropositionMot.Statut.PROPOSE).count() < EN_ATTENTE


@router.get("/listes")
def listes(request):
    """Listes qu'on peut viser dans une proposition (menu du formulaire), et si le formulaire est ouvert."""
    return {"listes": listes_publiees(), "ouvert": ouvert()}


@router.post("", response={201: dict})
def proposer(request, corps: Proposition):
    """Enregistre une proposition de mot pour la liste d'attente. Rien n'est publié sans le porteur."""
    if request.content_type != "application/json":
        raise HttpError(415, "Corps JSON attendu.")
    expression = _propre(corps.expression)
    motif = _propre(corps.motif)
    if not 2 <= len(expression) <= 80:
        raise HttpError(422, "Le mot ou l'expression doit compter de 2 à 80 caractères.")
    if not MOT.fullmatch(expression):
        raise HttpError(
            422,
            "Le mot ou l'expression ne peut contenir que des lettres, des chiffres, des espaces, "
            "des apostrophes, des tirets et des parenthèses.",
        )
    if len(motif) > 500:
        raise HttpError(422, "Le motif ne doit pas dépasser 500 caractères.")
    if LIEN.search(expression) or LIEN.search(motif):
        raise HttpError(422, "Les adresses web ne sont pas acceptées.")
    if corps.liste not in listes_publiees():
        raise HttpError(422, "Liste inconnue : choisir une liste publiée.")

    jour = timezone.localdate()
    with transaction.atomic():
        CompteurPropositions.objects.filter(jour__lt=jour).delete()
        if not ouvert():
            raise HttpError(
                429, "Formulaire fermé pour l'instant : les propositions reçues attendent d'être lues."
            )
        if PropositionMot.objects.filter(recue__date=jour).count() >= PAR_JOUR:
            raise HttpError(429, "Trop de propositions aujourd'hui : réessayer demain.")
        visiteur, reseau = _cles(_adresse(request))
        compteur, _ = CompteurPropositions.objects.select_for_update().get_or_create(
            empreinte=_empreinte(visiteur, jour), jour=jour
        )
        if compteur.envois >= PAR_VISITEUR:
            raise HttpError(429, f"{PAR_VISITEUR} propositions par jour au plus : réessayer demain.")
        compteurs = [compteur.pk]
        if reseau:
            du_reseau, _ = CompteurPropositions.objects.select_for_update().get_or_create(
                empreinte=_empreinte(f"réseau {reseau}", jour), jour=jour
            )
            if du_reseau.envois >= PAR_RESEAU:
                raise HttpError(
                    429, "Trop de propositions venues de ce réseau aujourd'hui : réessayer demain."
                )
            compteurs.append(du_reseau.pk)
        CompteurPropositions.objects.filter(pk__in=compteurs).update(envois=F("envois") + 1)
        if corps.site:  # robot : même réponse, rien d'enregistré
            return Status(201, {"recue": True})
        deja = deja_au_registre(expression)
        PropositionMot.objects.create(
            expression=expression,
            liste=corps.liste,
            motif=motif,
            statut=PropositionMot.Statut.AJOUTE if deja else PropositionMot.Statut.PROPOSE,
            decision="déjà au registre" if deja else "",
        )
    return Status(201, {"recue": True, "deja": deja} if deja else {"recue": True})
