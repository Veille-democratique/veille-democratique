"""Articles 47 et 47-1 de la Constitution : loi de finances ou de financement de la sécurité sociale mise en
vigueur par ordonnance, faute de vote du Parlement dans le délai (70 ou 50 jours). Étude des autres procédures
du 04/12/2026 (docs/synthese/etude-autres-procedures.md, réponse 4 du porteur) : vérifié dans le fonds JORF
déjà collecté pour G5, écrit sur la page du 49.3, sans série.

Une ordonnance est retenue si elle n'est prise ni sur l'article 38 ni sur l'article 74-1 (visa de la
Constitution, `donnees.ordonnances.fondement`), si son titre porte sur une loi de finances ou de financement
de la sécurité sociale, et si elle est postérieure au 4 février 1959 : les ordonnances budgétaires antérieures
(n° 58-1374 portant loi de finances pour 1959, n° 59-246 de finances rectificative) ont été prises avant la
réunion du Parlement, sur les dispositions transitoires (article 92, abrogé depuis). La date de lecture est
celle du dernier fichier du Journal officiel intégré.
"""

import datetime as dt
import re

from collecte.models import Collecte, Source
from collecte.service import horodatage_dila
from donnees.models import Ordonnance

FIN_DISPOSITIONS_TRANSITOIRES = dt.date(1959, 2, 4)
TITRE = re.compile(r"lois? de finances|financement de la s[ée]curit[ée] sociale", re.I)


def ordonnances():
    """Ordonnances des articles 47 et 47-1, de la plus récente à la plus ancienne."""
    candidates = Ordonnance.objects.filter(date__gt=FIN_DISPOSITIONS_TRANSITOIRES).exclude(
        fondement__in=(Ordonnance.Fondement.ARTICLE_38, Ordonnance.Fondement.ARTICLE_74_1)
    )
    return [
        {"numero": o.numero, "date": o.date, "titre": o.titre, "url": o.url_source}
        for o in candidates.order_by("-date")
        if TITRE.search(o.titre)
    ]


def lu_jusquau() -> dt.date | None:
    """Date du dernier fichier du Journal officiel intégré (stock ou incrément de la DILA)."""
    noms = Collecte.objects.filter(
        source=Source.JORF_ORDONNANCES, statut=Collecte.Statut.OK, message__startswith="intégré"
    ).values_list("nom_fichier", flat=True)
    dates = [horodatage_dila(n)[:8] for n in noms]
    dates = [d for d in dates if d.isdigit()]
    return dt.datetime.strptime(max(dates), "%Y%m%d").date() if dates else None
