"""Calcul des trois indicateurs du premier jalon (cadrage 3.1) et enregistrement figé.

Périodes : législature (15e à 17e), année parlementaire, session (année + type) ;
année et session dans une législature.
Chaque exécution produit un lot de résultats (`lot`) rattaché aux dernières collectes réussies.
"""

import datetime as dt
import uuid
from collections import Counter, defaultdict
from decimal import Decimal

from django.db import transaction

from collecte.models import Collecte
from donnees.models import DecisionCC, Engagement493, Legislature, Loi, MotionCensure
from donnees.sessions import annee_parlementaire, type_session

from . import (
    c1,
    c3,
    c5,
    censures_dc,
    dissolutions,
    facteurs,
    historique49,
    ordonnances,
    procedure_acceleree,
    regimes,
)
from .models import DefinitionIndicateur, ResultatIndicateur

LEGISLATURES_JALON = (15, 16, 17)

DEFINITIONS = {
    "I1": (
        "Engagements de responsabilité du Gouvernement (article 49, alinéa 3)",
        "Nombre d'engagements de responsabilité du Gouvernement sur un texte (actes AN21-DGVT de type "
        "Art.49.3 des dossiers législatifs de l'Assemblée nationale), par période. Unité de compte : "
        "l'engagement ; le nombre de textes distincts est fourni en complément. Ventilation : textes "
        "budgétaires (lois de finances, de financement de la sécurité sociale, rectificatives, résultats "
        "de gestion) et autres textes, d'après la procédure du dossier du texte.",
        "Cadrage §9, 31/10/2026 (a) ; 01/11/2026",
    ),
    "I2": (
        "Motions de censure",
        "Nombre de motions de censure déposées et votées, par période, ventilées en motions spontanées "
        "(article 49, alinéa 2) et provoquées par un engagement (alinéa 3) ; nombre de motions adoptées. "
        "Voix favorables et seuil d'adoption lus dans chaque scrutin (nbrSuffragesRequis). Rattachement "
        "des scrutins aux motions : référence de scrutin du dossier, sinon ordre chronologique (méthode "
        "publiée) ; en 15e législature, rattachement des motions aux engagements par dossier et date.",
        "Cadrage §9, 31/10/2026 (b) ; 01/11/2026",
    ),
    "I3": (
        "Décisions de contrôle a priori du Conseil constitutionnel (DC)",
        "Répartition des décisions DC sur les lois ordinaires et organiques (NATURE_QUALIFIEE DC04 et DC03, "
        "décisions annexes exclues) selon l'issue principale lue dans le champ SOLUTION de CONSTIT "
        "(conformité, non-conformité partielle, non-conformité totale) ; une décision absente du fonds "
        "CONSTIT est lue sur le site du Conseil constitutionnel (solution publiée, loi déférée retrouvée par "
        "son titre), jusqu'à sa publication dans le fonds ; les réserves sont comptées comme "
        "attribut indépendant. Part de censures (non-conformité partielle ou totale) rapportée aux lois "
        "déférées et aux lois promulguées (lois ordinaires et organiques, hors lois de traités et lois "
        "constitutionnelles ; source AN contrôlée par DOLE). Décision rattachée à la période selon sa date.",
        "Cadrage §9, 01/11/2026 ; 12/11/2026 (c, d) : décisions absentes de CONSTIT",
    ),
    "C1": (
        "Lois censurées au fond par le Conseil constitutionnel, par famille de normes",
        "Nombre de lois dont au moins une disposition a été déclarée contraire à la Constitution au fond "
        "(cavaliers, autres vices de procédure et déclassements exclus), en DC ou en QPC (non-conformités "
        "totales, partielles et de date à date), par famille de normes méconnues. Unité : la loi qui a créé "
        "ou rédigé la disposition, rattachée à sa date de promulgation (depuis le 1er janvier 2010, "
        "législatures 13 à 17, années parlementaires). DC : loi déférée ; une loi censurée en totalité, "
        "jamais promulguée, compte parmi les lois déférées à la date de la décision. QPC : loi citée par la "
        "décision, et en seconde série avec les rattachements probables par l'historique des articles "
        "(Légifrance) ; horizon de 5 ans après la promulgation, série complète à côté, période marquée "
        "incomplète tant que ses lois n'ont pas toutes 5 ans. Famille : tables analytiques du Conseil et "
        "table de correspondance publiée ; règles de lecture en classement provisoire ; une censure rangée "
        "sous plusieurs droits compte dans chacun (les familles ne s'additionnent pas). Parts rapportées aux "
        "lois promulguées (hors traités et lois constitutionnelles) et, pour la DC, aux lois déférées, avec "
        "effectifs et marge à 95 % (Wilson).",
        "Définitions du jalon 2 v0.6 (§ 2, 7, 8) ; cadrage §9, 08/11, 10/11, 11/11, 12/11 et 13/11/2026",
    ),
    "C5": (
        "Articles censurés parce qu'ils n'avaient pas leur place dans la loi",
        "Nombre d'articles de la loi déférée déclarés contraires à la Constitution, au dispositif d'une "
        "décision DC sur une loi ordinaire ou organique, parce qu'ils n'avaient pas leur place dans la "
        "loi ou y avaient été introduits trop tard : total des trois catégories, puis cavaliers "
        "législatifs (pas de lien, même indirect, avec le texte : article 45, alinéa 1, de la "
        "Constitution), cavaliers financiers ou sociaux (étrangers au domaine des lois de finances ou de "
        "financement de la sécurité sociale) et règle de l'entonnoir (ajout après la première lecture "
        "sans relation directe avec une disposition restant en discussion). Unité : l'article (décision, "
        "article) ; un article relevé dans deux catégories compte une fois dans le total. Part des lois "
        "déférées avec au moins un tel article, avec effectifs et marge à 95 % (Wilson). Décisions depuis"
        " le 1er janvier 2010, rattachées à la période de leur date (législatures 13 à 17, années "
        "parlementaires). Indicateur de qualité de la procédure législative.",
        "Définitions du jalon 2 v0.6 (§ 4, 7, 8) ; cadrage §9, 08/11, 11/11 et 04/12/2026",
    ),
    "DS": (
        "Dissolutions administratives d'associations et de groupements de fait",
        "Nombre d'associations et de groupements de fait dissous par décret, par année civile du décret, "
        "depuis le 1er janvier 2000. Source : Journal officiel (fonds JORF de la DILA) ; décret dont le "
        "titre contient « portant dissolution » et dont les visas citent l'article L. 212-1 du code de la"
        " sécurité intérieure ou la loi du 10 janvier 1936 sur les groupes de combat et milices privées. "
        "Unité : le groupement, lu dans l'article qui dit « … est dissous » ou « … sont dissous » (un "
        "décret peut en dissoudre plusieurs) ; nombre de décrets à côté ; nature (association, groupement"
        " de fait) telle qu'écrite dans le décret. Les dissolutions d'associations de supporters (article"
        " L. 332-18 du code du sport) forment une série à part, jamais additionnée. Motifs : alinéas de "
        "l'article L. 212-1 que le décret invoque explicitement (visas, citation de l'article, « au sens "
        "du », « sur le fondement des »), comptés par décret. Recours : décisions du Conseil d'État en "
        "données ouvertes (depuis le 30 septembre 2021, donc décrets depuis 2021, année 2021 incomplète),"
        " rattachées au décret attaqué par sa date puis par le nom du groupement ; solution telle que "
        "publiée par la juridiction. Un décret compte comme suspendu si un juge des référés a fait droit "
        "à la demande, annulé si une décision au fond l'a fait en tout ou partie, confirmé si une "
        "décision au fond a rejeté la requête ; une décision dont le décret attaqué reste ambigu n'est "
        "pas comptée. Le site ne classe pas les groupements selon leur orientation et ne juge pas les "
        "motifs.",
        "Plan d'action du 29/11/2026, phase D ; docs/synthese/sources.md, fiche 1 ; réponses du porteur "
        "du 29/11/2026",
    ),
    "OR": (
        "Ordonnances de l'article 38 de la Constitution et leur ratification",
        "Nombre d'ordonnances prises par le Gouvernement sur habilitation du Parlement (article 38 de la "
        "Constitution), par année civile de l'ordonnance, depuis le 1er janvier 2000. Source : Journal "
        "officiel (fonds JORF de la DILA) ; texte de nature « ordonnance », avec un numéro, dont le visa "
        "de la Constitution cite l'article 38 ; un même numéro publié deux fois (rectificatif) ne compte "
        "qu'une fois. Ratification : première loi qui dit, dans une même phrase, que l'ordonnance « est "
        "ratifiée » ou que des ordonnances « sont ratifiées » (listes comprises) ; une ratification "
        "implicite ou partielle n'est pas comptée. Part ratifiée dans les 3 ans (loi signée au plus tard "
        "3 ans après l'ordonnance), année marquée incomplète tant que ce délai court ; part ratifiée à la "
        "date du calcul à côté. Habilitations : articles de loi qui autorisent le Gouvernement à « prendre"
        " par ordonnances » des mesures, par année de la loi, et nombre de lois qui en contiennent. Les "
        "ordonnances de l'article 74-1 (outre-mer, sans habilitation) forment une série à part, jamais "
        "additionnée. Le site ne juge ni l'objet des ordonnances ni l'usage de la procédure.",
        "Plan d'action du 29/11/2026, phase D ; docs/synthese/sources.md, fiche 2 ; réponses du porteur "
        "du 29/11/2026",
    ),
    "PA": (
        "Lois adoptées en procédure accélérée",
        "Part des lois promulguées dont le Gouvernement a engagé la procédure accélérée (article 45, alinéa "
        "2, de la Constitution : une seule lecture par assemblée avant la commission mixte paritaire), par "
        "législature de promulgation et par année parlementaire, depuis la 15e. Lois retenues : lois "
        "ordinaires et organiques ; les lois "
        "de ratification de traités, de finances, de financement de la sécurité sociale (délais propres) et "
        "les lois constitutionnelles sont écartées et comptées à part. Source : dossiers législatifs de "
        "l'Assemblée nationale (acte « le gouvernement déclare l'urgence / engage la procédure accélérée », "
        "dans l'une ou l'autre assemblée) ; une loi sans dossier à l'Assemblée est comptée à part et sort du "
        "dénominateur. Effectifs et marge à 95 % (Wilson) ; législature en cours marquée incomplète. Le site "
        "ne juge ni l'objet des lois ni l'usage de la procédure.",
        "Étude des autres procédures du 04/12/2026 (docs/synthese/etude-autres-procedures.md), réponses 1 "
        "et 2 du porteur ; cadrage §9, 04/12/2026",
    ),
    "RE": (
        "Régimes d'exception : état d'urgence et état d'urgence sanitaire",
        "Nombre de jours, par année civile depuis 1990, pendant lesquels l'état d'urgence (loi n° 55-385 du "
        "3 avril 1955) s'appliquait sur tout ou partie du territoire, et, en série à part jamais "
        "additionnée, l'état d'urgence sanitaire (articles L. 3131-12 et suivants du code de la santé "
        "publique). Source : Journal officiel (fonds JORF de la DILA) ; actes lus phrase par phrase dans "
        "les articles des lois et des décrets : déclaration (« est déclaré »), prorogation (« est prorogé », "
        "ou date de l'article 1er d'une loi de prorogation remplacée par une autre), fin (« il est mis "
        "fin »). Une déclaration vaut de son début écrit à sa fin écrite, sinon pour la durée légale (12 "
        "jours pour l'état d'urgence, un mois pour l'état d'urgence sanitaire) ; une prorogation repousse "
        "la fin des déclarations qu'elle cite ; une fin arrête celles qu'elle cite, ou celles dont tout le "
        "territoire y est nommé. Les périodes qui se chevauchent forment un épisode ; le territoire est "
        "écrit à chaque épisode, jamais additionné. Nombre de déclarations et de lois de prorogation par "
        "année à côté. Les épisodes antérieurs à 1990 sont cités sans compte. Le site ne juge ni les motifs "
        "ni les mesures prises pendant ces régimes.",
        "Plan d'action du 29/11/2026, phase D ; docs/synthese/sources.md, fiche 3 ; réponses du porteur "
        "du 30/11/2026",
    ),
    "HI": (
        "49.3 et motions de censure depuis 1958",
        "Nombre d'engagements de responsabilité du Gouvernement sur un texte (article 49, alinéa 3) et de "
        "motions de censure déposées (alinéas 2 et 3), par année parlementaire (octobre à septembre) et par "
        "législature, depuis la 1re législature ; motions adoptées à côté. Sources : jusqu'à la 14e "
        "législature, les pages « Engagements de responsabilité du Gouvernement et motions de censure "
        "depuis 1958 » et « Motions de censure depuis 1958 » de l'Assemblée nationale, lignes lues telles "
        "qu'écrites, erreurs de date corrigées par une correction datée et publiée ; à partir de la 15e, les "
        "faits des indicateurs 49.3 et motions de censure (données ouvertes de l'Assemblée). Engagements "
        "ventilés en textes budgétaires (lois de finances, de financement de la sécurité sociale, "
        "rectificatives, de règlement) et autres textes : d'après l'intitulé jusqu'à la 14e législature, "
        "d'après la procédure du dossier ensuite. Motion adoptée : voix pour au moins égales à la majorité "
        "requise. Depuis la révision constitutionnelle du 23 juillet 2008, le 49.3 est limité aux textes "
        "budgétaires et à un autre texte par session : les périodes ne se comparent pas sans ce repère.",
        "Plan d'action du 29/11/2026, phase E ; docs/synthese/sources.md, fiche 5 ; réponses du porteur "
        "du 30/11/2026",
    ),
    "HC": (
        "Censures en contrôle a priori depuis 1959",
        "Nombre de décisions du Conseil constitutionnel en contrôle a priori (DC) sur une loi ordinaire "
        "(lois de finances et de financement de la sécurité sociale comprises) ou organique, et nombre de"
        " celles qui déclarent la loi contraire à la Constitution en tout ou en partie (non-conformité "
        "totale ou partielle, quel qu'en soit le motif : fond, procédure ou cavalier), par année "
        "parlementaire et par législature, depuis 1959. Traités, règlements des assemblées et décisions "
        "annexes exclus ; réserves non comptées. Part des lois ordinaires examinées qui sont censurées, "
        "et, à partir de 1978, part des lois ordinaires promulguées (liste des lois promulguées du Sénat,"
        " hors traités : nature lue à l'Assemblée nationale quand elle connaît la loi, sinon titre de la "
        "loi ; plus les lois censurées en totalité, à la date de la décision), avec effectifs "
        "et marge à 95 % (Wilson) ; lois organiques, toujours examinées, comptées à part. Source : fonds "
        "CONSTIT de la DILA. Deux ruptures, marquées et non corrigées : saisine par 60 députés ou 60 "
        "sénateurs depuis le 29 octobre 1974 ; question prioritaire de constitutionnalité depuis le 1er "
        "mars 2010, comptée dans les autres indicateurs du Conseil et pas ici. Ce n'est pas la « censure "
        "au fond » de C1.",
        "Plan d'action du 29/11/2026, phase E ; docs/synthese/sources.md, fiche 7 ; réponses du porteur "
        "du 01/12/2026 ; lois de traités à titre court écartées le 02/12/2026 (épreuve de lecture)",
    ),
    "C3a": (
        "Lois jamais examinées par le Conseil constitutionnel",
        "Part des lois promulguées depuis le 1er janvier 2010 dont aucune disposition n'a été examinée "
        "par le Conseil constitutionnel, ni en DC ni en QPC, à la date du calcul, par année de "
        "promulgation. Lois ordinaires, lois de finances et de financement de la sécurité sociale "
        "comprises ; lois organiques (contrôle obligatoire), lois de traités et lois constitutionnelles "
        "exclues. Examen en DC : loi déférée selon CONSTIT ou la liste des lois promulguées du Sénat, qui"
        " se complètent. Examen en QPC : la décision cite la loi dans la phrase de saisine ou au début "
        "des motifs, par son numéro ou sa date ; les QPC qui ne citent qu'un article de code ne sont pas "
        "rattachées, le chiffre est donc une borne haute, publiée avec une seconde série où toute loi "
        "visée par une QPC compte comme examinée. Horizon de 5 ans après la promulgation pour la partie "
        "QPC, série complète à côté, période marquée incomplète tant que ses lois n'ont pas toutes 5 ans."
        " Effectifs et marge à 95 % (Wilson).",
        "Définitions du jalon 2 v0.6 (§ 3, 7, 8) ; cadrage §9, 10/11, 11/11 et 14/11/2026",
    ),
    "C3b": (
        "Lois censurées en QPC sans contrôle préalable",
        "Parmi les lois dont au moins une disposition a été déclarée contraire à la Constitution au fond "
        "en QPC, part de celles qui n'avaient jamais été déférées au Conseil avant leur promulgation "
        "(CONSTIT depuis 1959 et liste des lois promulguées du Sénat), par époque de la loi (avant 1959, "
        "1959 – 29 octobre 1974, 1974-2009, depuis 2010) et pour l'ensemble. Catégories : jamais déférée "
        "; déférée, disposition non examinée ; déférée, puis censurée après un changement des "
        "circonstances constaté par la décision. Loi d'origine : loi citée par la décision (ratio "
        "principal), et en seconde série avec les rattachements probables par l'historique des articles "
        "(Légifrance). Les QPC qui portent seulement sur une ordonnance sont comptées à part, comme "
        "celles dont aucune loi n'est rattachée. Effectifs et marge à 95 % (Wilson).",
        "Définitions du jalon 2 v0.6 (§ 3, 7, 8) ; cadrage §9, 09/11, 10/11, 11/11 et 14/11/2026",
    ),
    "H": (
        "Lois censurées pour atteinte aux droits et libertés",
        "Part des lois promulguées dont au moins une disposition a été déclarée contraire à la Constitution "
        "au fond pour méconnaissance des droits et libertés (familles 1, 2, 3 et 5 de C1 : libertés, "
        "garanties pénales et procédurales, égalité, droits sociaux et environnement), en DC ou en QPC dans "
        "les 5 ans suivant la promulgation, par législature de promulgation (13e à partir du 1er janvier "
        "2010, jusqu'à la 17e) et par année parlementaire. Une loi compte dès qu'une de ses censures relève "
        "d'une de ces familles. Mêmes lois, mêmes règles de rattachement et mêmes séries que C1 : DC et QPC "
        "aussi publiées séparément, QPC dont la décision cite la loi et, en seconde série, avec les "
        "rattachements probables ; série complète à côté de l'horizon de 5 ans, période marquée incomplète "
        "tant que ses lois n'ont pas toutes 5 ans. Effectifs et marge à 95 % (Wilson). Le site publie les "
        "séries avec ce qui peut les faire varier (facteurs confondants), sans verdict.",
        "Définitions du jalon 2 v0.6 (§ 2, 7, 8) ; cadrage §9, 08/11, 10/11, 11/11 et 04/12/2026",
    ),
    "FC": (
        "Facteurs confondants des atteintes aux droits et libertés",
        "Publiés à côté de la part des lois censurées pour atteinte aux droits et libertés, sans "
        "commentaire. Lois : celles de C1 et de H (promulguées depuis le 1er "
        "janvier 2010, hors traités et lois constitutionnelles, plus les lois déférées censurées en "
        "totalité, à la date de la décision), par législature de promulgation (13e à 17e) et par année "
        "parlementaire. Taux de saisine : part des lois ordinaires (lois de finances et de financement de "
        "la sécurité sociale comprises) déférées au Conseil constitutionnel avant leur promulgation "
        "(CONSTIT et liste des lois promulguées du Sénat), avec marge à 95 % (Wilson) ; les lois "
        "organiques, toujours examinées, sont comptées à part. Volume législatif : nombre de lois. "
        "Activité QPC : nombre de décisions QPC rendues (décisions annexes exclues), à la date de la "
        "décision.",
        "Définitions du jalon 2 v0.6 (§ 1) ; cadrage §9, 08/11, 14/11 et 04/12/2026",
    ),
}


def definitions() -> dict[str, DefinitionIndicateur]:
    res = {}
    for code, (intitule, texte, reference) in DEFINITIONS.items():
        courante = DefinitionIndicateur.objects.filter(code=code).first()
        if courante is None or courante.texte_methode != texte:
            # Méthode modifiée : nouvelle version, jamais de réécriture
            courante = DefinitionIndicateur.objects.create(
                code=code,
                version=(courante.version + 1) if courante else 1,
                date=dt.date.today(),
                intitule=intitule,
                texte_methode=texte,
                reference_journal=reference,
            )
        res[code] = courante
    return res


def periodes(jour: dt.date, legislature: int) -> list[tuple[str, str]]:
    annee = annee_parlementaire(jour)
    return [
        (ResultatIndicateur.PeriodeType.LEGISLATURE, str(legislature)),
        (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee),
        (ResultatIndicateur.PeriodeType.SESSION, f"{annee}/{type_session(jour)}"),
        (ResultatIndicateur.PeriodeType.LEGISLATURE_ANNEE, f"{legislature}/{annee}"),
        (ResultatIndicateur.PeriodeType.LEGISLATURE_SESSION, f"{legislature}/{annee}/{type_session(jour)}"),
    ]


class _Legislatures:
    def __init__(self):
        self.liste = sorted(Legislature.objects.all(), key=lambda lg: lg.date_debut)

    def a_la_date(self, jour: dt.date) -> int | None:
        candidates = [lg for lg in self.liste if lg.date_debut <= jour]
        return candidates[-1].numero if candidates else None


def _compter(elements, cle_legislature, cle_date, ventilations) -> dict:
    """{(periode_type, periode): Counter(ventilation)}"""
    comptes = defaultdict(Counter)
    for e in elements:
        leg = cle_legislature(e)
        if leg not in LEGISLATURES_JALON:
            continue
        for periode in periodes(cle_date(e), leg):
            for v in ventilations(e):
                comptes[periode][v] += 1
    return comptes


def dernieres_collectes() -> list[Collecte]:
    """Dernière collecte intégrée de chaque fichier source (AN : par fichier ; DILA : dernier incrément)."""
    vues, res = set(), []
    for c in Collecte.objects.filter(statut=Collecte.Statut.OK).order_by("-date_collecte"):
        cle = (c.source, c.legislature, c.nom_fichier) if c.source.startswith("AN_") else (c.source,)
        if cle not in vues:
            vues.add(cle)
            res.append(c)
    return res


def calculer() -> uuid.UUID:
    defs = definitions()
    legs = _Legislatures()
    lot = uuid.uuid4()
    resultats = []

    def ajouter(code, comptes, ratios=()):
        for (ptype, periode), c in comptes.items():
            for ventilation, n in c.items():
                resultats.append(
                    ResultatIndicateur(
                        definition=defs[code],
                        periode_type=ptype,
                        periode=periode,
                        ventilation=ventilation,
                        valeur=Decimal(n),
                        numerateur=n,
                        lot=lot,
                    )
                )
            for nom, num, den, comptes_den in ratios:
                d = (comptes_den or comptes).get((ptype, periode), Counter())[den]
                if d:
                    resultats.append(
                        ResultatIndicateur(
                            definition=defs[code],
                            periode_type=ptype,
                            periode=periode,
                            ventilation=nom,
                            valeur=(Decimal(c[num]) / Decimal(d)).quantize(Decimal("0.0001")),
                            numerateur=c[num],
                            denominateur=d,
                            lot=lot,
                        )
                    )

    # I1 — engagements 49.3
    engagements = list(Engagement493.objects.select_related("dossier_engagement"))
    ajouter(
        "I1",
        _compter(
            engagements,
            lambda e: legs.a_la_date(e.date),
            lambda e: e.date,
            lambda e: ["total", "budgetaire" if e.budgetaire else "autres"],
        ),
    )
    textes = defaultdict(set)
    for e in engagements:
        leg = legs.a_la_date(e.date)
        if leg in LEGISLATURES_JALON and e.dossier_texte_id:
            for periode in periodes(e.date, leg):
                textes[periode].add(e.dossier_texte_id)
    for (ptype, periode), ids in textes.items():
        resultats.append(
            ResultatIndicateur(
                definition=defs["I1"],
                periode_type=ptype,
                periode=periode,
                ventilation="textes_distincts",
                valeur=len(ids),
                numerateur=len(ids),
                lot=lot,
            )
        )

    # I2 — motions de censure (rattachées à la période de leur dépôt)
    motions = list(MotionCensure.objects.select_related("scrutin"))

    def vent_motion(m):
        v = ["deposees", f"deposees_alinea_{m.alinea}"]
        if m.statut == MotionCensure.Statut.VOTEE:
            v += ["votees", f"votees_alinea_{m.alinea}"]
            if m.scrutin and m.scrutin.sort == "adopté":
                v.append("adoptees")
        return v

    ajouter(
        "I2", _compter(motions, lambda m: legs.a_la_date(m.date_depot), lambda m: m.date_depot, vent_motion)
    )

    # I3 — décisions DC sur les lois ; dénominateur : lois promulguées hors traités et constitutionnelles
    decisions = DecisionCC.objects.filter(nature_qualifiee__in=["DC03", "DC04"], annexe="")

    def vent_decision(d):
        v = ["deferees", d.issue_principale, f"deferees_{d.nature_qualifiee}"]
        if d.issue_principale in (DecisionCC.Issue.NC_PARTIELLE, DecisionCC.Issue.NC_TOTALE):
            v.append("censures")
        if d.reserves:
            v.append("avec_reserves")
        return v

    comptes_dc = _compter(decisions, lambda d: d.legislature_id, lambda d: d.date, vent_decision)
    lois = Loi.objects.exclude(nature__in=[Loi.Nature.TRAITE, Loi.Nature.CONSTITUTIONNELLE])
    comptes_lois = _compter(
        lois,
        lambda lo: legs.a_la_date(lo.date_promulgation),
        lambda lo: lo.date_promulgation,
        lambda lo: ["promulguees"],
    )
    for periode, c in comptes_lois.items():
        comptes_dc[periode]["lois_promulguees"] += c["promulguees"]
    traites = _compter(
        Loi.objects.filter(nature=Loi.Nature.TRAITE),
        lambda lo: legs.a_la_date(lo.date_promulgation),
        lambda lo: lo.date_promulgation,
        lambda lo: ["lois_traites_promulguees"],
    )
    for periode, c in traites.items():
        comptes_dc[periode].update(c)
    ajouter(
        "I3",
        comptes_dc,
        ratios=[
            ("part_censures_deferees", "censures", "deferees", None),
            ("part_censures_promulguees", "censures", "lois_promulguees", None),
        ],
    )

    # C1 — lois censurées au fond, par famille de normes (jalon 2)
    censures_c1, lois_c1, deferees_c1 = c1.charger()

    def periodes_c1(loi):
        leg = legs.a_la_date(loi.date)
        if leg not in c1.LEGISLATURES:
            return []
        return [
            (ResultatIndicateur.PeriodeType.LEGISLATURE, str(leg)),
            (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee_parlementaire(loi.date)),
        ]

    def ajouter_lignes(code, lignes):
        for ligne in lignes:
            n, d = ligne["numerateur"], ligne.get("denominateur")
            bornes = ligne.get("bornes")
            resultats.append(
                ResultatIndicateur(
                    definition=defs[code],
                    periode_type=ligne["periode_type"],
                    periode=ligne["periode"],
                    ventilation=ligne["ventilation"],
                    serie=ligne["serie"],
                    valeur=(Decimal(n) / Decimal(d)).quantize(Decimal("0.0001")) if d else Decimal(n),
                    numerateur=n,
                    denominateur=d,
                    borne_basse=Decimal(bornes[0]).quantize(Decimal("0.0001")) if bornes else None,
                    borne_haute=Decimal(bornes[1]).quantize(Decimal("0.0001")) if bornes else None,
                    incomplet=ligne.get("incomplet", False),
                    lot=lot,
                )
            )

    censurees_c1 = c1.lois_censurees(censures_c1, lois_c1)
    ajouter_lignes("C1", c1.resultats(censurees_c1, lois_c1, deferees_c1, periodes_c1, dt.date.today()))
    # H — droits et libertés (familles 1, 2, 3, 5), mêmes lois et mêmes contrôles que C1
    ajouter_lignes("H", c1.resultats_h(censurees_c1, lois_c1, deferees_c1, periodes_c1, dt.date.today()))

    # C5 — articles censurés comme cavaliers ou pour l'entonnoir (jalon 2), période de la décision
    def periodes_c5(jour):
        leg = legs.a_la_date(jour)
        if leg not in c1.LEGISLATURES:
            return []
        return [
            (ResultatIndicateur.PeriodeType.LEGISLATURE, str(leg)),
            (ResultatIndicateur.PeriodeType.ANNEE_PARLEMENTAIRE, annee_parlementaire(jour)),
            # drill-down législature → année, comme l'indicateur 3 (demande du porteur du 14/11/2026) : année
            # à cheval sur deux législatures n'y compte que sa part
            (ResultatIndicateur.PeriodeType.LEGISLATURE_ANNEE, f"{leg}/{annee_parlementaire(jour)}"),
        ]

    ajouter_lignes("C5", c5.resultats(*c5.charger(), periodes_c5))

    # C3a, C3b — lois jamais examinées ; lois censurées en QPC sans contrôle préalable (jalon 2)
    ajouter_lignes("C3a", c3.resultats_c3a(*c3.charger_c3a(), dt.date.today()))
    ajouter_lignes("C3b", c3.resultats_c3b(*c3.charger_c3b()))

    # DS (G4) — dissolutions administratives par année du décret, et issue des recours (phase D, 29/11/2026)
    ajouter_lignes("DS", dissolutions.resultats(*dissolutions.charger(), dt.date.today()))

    # OR (G5) — ordonnances de l'article 38, ratification dans les 3 ans, habilitations (phase D, 29/11/2026)
    ajouter_lignes("OR", ordonnances.resultats(*ordonnances.charger(), dt.date.today()))

    # RE (G6) — régimes d'exception : jours par an sous l'état d'urgence, et sous l'état d'urgence sanitaire
    # (phase D, 30/11/2026)
    ajouter_lignes("RE", regimes.resultats(regimes.charger(), dt.date.today()))

    # PA (G7) — lois adoptées en procédure accélérée (étude des autres procédures, 04/12/2026)
    ajouter_lignes("PA", procedure_acceleree.resultats(*procedure_acceleree.charger()))

    # HI (G1, G2) — 49.3 et motions de censure depuis 1958 (phase E, 30/11/2026)
    ajouter_lignes("HI", historique49.resultats(*historique49.charger(), dt.date.today()))

    # HC (C1) — censures en DC depuis 1959 (phase E, fiche 7, 01/12/2026)
    ajouter_lignes("HC", censures_dc.resultats(*censures_dc.charger(), dt.date.today()))

    # Facteurs confondants de H : taux de saisine, volume législatif, activité QPC (jalon 2)
    ajouter_lignes("FC", facteurs.resultats(*facteurs.charger(), periodes_c5))

    collectes = dernieres_collectes()
    with transaction.atomic():
        crees = ResultatIndicateur.objects.bulk_create(resultats)
        lien = ResultatIndicateur.collectes.through
        lien.objects.bulk_create(
            [lien(resultatindicateur_id=r.pk, collecte_id=c.pk) for r in crees for c in collectes]
        )
    return lot
