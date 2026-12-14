"""Actes de l'exécutif et procédure parlementaire : dissolutions, ordonnances, procédure accélérée,
articles 44 et 47, régimes d'exception, registre des actes, titres du Journal officiel."""

import datetime as dt
from collections import Counter

from ninja import Router, Schema
from ninja.errors import HttpError

from api.commun import (
    _detail_lois,
)
from donnees.models import (
    DecisionCC,
)
from donnees.sessions import annee_parlementaire

router = Router()


class GroupementSortie(Schema):
    nom: str
    nature: str


class RecoursSortie(Schema):
    numero: str
    url: str
    date: dt.date
    refere: bool
    formation: str
    solution: str
    rattachement: str
    ecli: str


class DecretDissolutionSortie(Schema):
    cid: str
    date: dt.date
    date_publication: dt.date | None
    nor: str
    titre: str
    url: str
    fondement: str
    alineas: list[str]
    noms_lus: bool
    groupements: list[GroupementSortie]
    recours: list[RecoursSortie]


def _detail_dissolutions():
    from indicateurs import dissolutions

    return dissolutions.detail(dissolutions.charger()[0])


@router.get("/dissolutions", response=list[DecretDissolutionSortie], tags=["détail"])
def decrets_dissolution(request, annee: int | None = None, fondement: str | None = None):
    """Décrets de dissolution d'associations et de groupements de fait depuis 2000 (DS, code public G4),
    du plus récent au plus ancien, avec les groupements dissous et les décisions du Conseil d'État qui les
    jugent. Filtres : `annee` du décret ; `fondement` (csi, loi_1936, sport)."""
    decrets = _detail_lois("DS", _detail_dissolutions, avec_lois=False)
    return [
        x
        for x in decrets
        if (annee is None or x["date"].year == annee) and (fondement is None or x["fondement"] == fondement)
    ]


class RatificationSortie(Schema):
    loi_numero: str
    loi_date: dt.date | None
    loi_titre: str
    article: str
    url: str


class OrdonnanceSortie(Schema):
    numero: str
    date: dt.date
    date_publication: dt.date | None
    nor: str
    titre: str
    url: str
    fondement: str
    ratifiee_dans_le_delai: bool
    ratification: RatificationSortie | None


class HabilitationSortie(Schema):
    loi_numero: str
    loi_date: dt.date | None
    loi_titre: str
    article: str
    url: str


def _detail_ordonnances():
    from indicateurs import ordonnances

    return ordonnances.detail(ordonnances.charger()[0])


def _detail_habilitations():
    from indicateurs import ordonnances

    return ordonnances.detail_habilitations(ordonnances.charger()[1])


@router.get("/ordonnances", response=list[OrdonnanceSortie], tags=["détail"])
def ordonnances_article_38(request, annee: int | None = None, fondement: str | None = None):
    """Ordonnances de l'article 38 et de l'article 74-1 depuis 2000 (OR, code public G5), de la plus récente
    à la plus ancienne, avec la loi qui les ratifie expressément. Filtres : `annee` de l'ordonnance ;
    `fondement` (38, 74-1)."""
    return [
        x
        for x in _detail_lois("OR", _detail_ordonnances, avec_lois=False)
        if (annee is None or x["date"].year == annee) and (fondement is None or x["fondement"] == fondement)
    ]


class LoiProcedureAccelereeSortie(Schema):
    numero: str | None
    date: dt.date
    titre: str
    url: str
    nature: str
    legislature: int
    annee_parlementaire: str
    categorie: str
    date_procedure_acceleree: dt.date | None
    dossier_url: str


def _detail_procedure_acceleree():
    from indicateurs import procedure_acceleree as pa

    lois, legislatures = pa.charger()
    res = []
    for loi in lois:
        leg = pa.legislature_a_la_date(legislatures, loi.date_promulgation)
        if leg not in pa.LEGISLATURES:
            continue
        res.append(
            {
                "cle": loi.pk,
                "legislature": leg,
                "annee_parlementaire": annee_parlementaire(loi.date_promulgation),
                "categorie": pa.classer(loi),
                "date_procedure_acceleree": loi.dossier.date_procedure_acceleree if loi.dossier else None,
                "dossier_url": loi.dossier.url_source if loi.dossier else "",
            }
        )
    return res


class RecoursArticle44Sortie(Schema):
    date: dt.date
    legislature: int
    alinea: int
    texte: str
    dossier: str
    dossier_url: str
    seances: list[str]
    comptes_rendus: list[str]
    auteur: str
    objet: str


class ComptesArticle44Sortie(Schema):
    legislature: int
    alinea_2: int
    alinea_3: int


class Article44Sortie(Schema):
    corpus_jusquau: dt.date
    comptes: list[ComptesArticle44Sortie]
    recours: list[RecoursArticle44Sortie]


@router.get("/article-44", response=Article44Sortie, tags=["détail"])
def recours_article_44(request):
    """G8 : recours du Gouvernement à l'article 44, alinéas 2 et 3, de la Constitution, à l'Assemblée
    nationale, lus dans les comptes rendus des séances (registre, un recours par texte et par jour), avec le
    compte par législature et la date jusqu'à laquelle les comptes rendus ont été lus."""
    from indicateurs import article44

    return {
        "corpus_jusquau": article44.CORPUS_JUSQUAU,
        "comptes": article44.comptes(),
        "recours": article44.recours(),
    }


class OrdonnanceArticle47Sortie(Schema):
    numero: str
    date: dt.date
    titre: str
    url: str


class Articles47Sortie(Schema):
    lu_jusquau: dt.date | None
    ordonnances: list[OrdonnanceArticle47Sortie]


@router.get("/articles-47", response=Articles47Sortie, tags=["détail"])
def ordonnances_articles_47(request):
    """Lois de finances ou de financement de la sécurité sociale mises en vigueur par ordonnance (articles 47
    et 47-1 de la Constitution), lues dans le Journal officiel depuis 1959, et date du dernier fichier du
    Journal officiel lu. Liste vide : aucune."""
    from indicateurs import articles47

    return {"lu_jusquau": articles47.lu_jusquau(), "ordonnances": articles47.ordonnances()}


@router.get("/procedure-acceleree", response=list[LoiProcedureAccelereeSortie], tags=["détail"])
def lois_procedure_acceleree(request, legislature: int | None = None, annee: str | None = None):
    """Lois promulguées depuis la 15e législature (PA, code public G7), de la plus récente à la plus ancienne,
    avec leur catégorie : `acceleree`, `non_acceleree`, `sans_dossier` (procédure inconnue), ou écartée
    (`ecartees_traites`, `ecartees_finances`, `ecartees_constitutionnelles`). Filtres : `legislature`,
    `annee` (année parlementaire, « 2022-2023 »)."""
    lignes = _detail_lois("PA", _detail_procedure_acceleree)
    return sorted(
        (
            x
            for x in lignes
            if (legislature is None or x["legislature"] == legislature)
            and (annee is None or x["annee_parlementaire"] == annee)
        ),
        key=lambda x: x["date"],
        reverse=True,
    )


@router.get("/ordonnances/habilitations", response=list[HabilitationSortie], tags=["détail"])
def habilitations_ordonnances(request, annee: int | None = None):
    """Articles de loi qui autorisent le Gouvernement à prendre des ordonnances (article 38), depuis 2000,
    du plus récent au plus ancien. Filtre : `annee` de la loi."""
    return [
        x
        for x in _detail_lois("OR", _detail_habilitations, avec_lois=False, nom="OR/habilitations")
        if annee is None or (x["loi_date"] and x["loi_date"].year == annee)
    ]


class TexteRegimeSortie(Schema):
    acte: str
    nature: str
    numero: str
    date: dt.date | None
    titre: str
    article: str
    debut: dt.date | None
    fin: dt.date | None
    territoire: str
    url: str


class EpisodeRegimeSortie(Schema):
    regime: str
    debut: dt.date
    fin: dt.date
    en_cours: bool
    jours: int
    territoires: list[str]
    textes: list[TexteRegimeSortie]


def _detail_regimes():
    from indicateurs import regimes

    return regimes.detail(regimes.charger(), dt.date.today())


@router.get("/regimes-exception", response=list[EpisodeRegimeSortie], tags=["détail"])
def episodes_regimes(request, regime: str | None = None):
    """Épisodes d'état d'urgence et d'état d'urgence sanitaire depuis 1990 (RE, code public G6), du plus
    récent au plus ancien, avec leurs territoires et les textes qui les déclarent, les prorogent ou y
    mettent fin.
    Filtre : `regime` (urgence, sanitaire)."""
    return [
        x
        for x in _detail_lois("RE", _detail_regimes, avec_lois=False)
        if regime is None or x["regime"] == regime
    ]


# ---------- Registre des actes structurants (étude du 05/12/2026, docs/synthese/etude-registre-actes.md)
# Liste, pas un indicateur : ni score ni série calculée. Année = année de publication au Journal officiel (le
# critère d'inscription porte sur la publication depuis 1990).


TAILLE_PAGE_ACTES = 50  # liste complète avec les phrases citées : 510 Ko (05/12/2026)


class ResumeActeSortie(Schema):
    annee: int
    nature: str
    textes: list[str]


class ModificationActeSortie(Schema):
    texte: str
    article: str
    phrase: str
    url: str


class DecisionActeSortie(Schema):
    numero: str
    date: dt.date
    issue: str
    url: str


class ActeSortie(Schema):
    nature: str
    numero: str
    date: dt.date | None
    date_publication: dt.date | None
    titre: str
    url: str
    modifications: list[ModificationActeSortie]
    decisions: list[DecisionActeSortie]


def _actes():
    """Actes du registre, du plus récent au plus ancien ; 503 tant que la première collecte n'a rien inscrit
    (une page à zéro dirait qu'aucune règle n'a changé)."""
    from donnees.models import ActeStructurant

    actes = list(
        ActeStructurant.objects.filter(date_publication__isnull=False)
        .prefetch_related("modifications")
        .order_by("-date_publication", "-numero")
    )
    if not actes:
        raise HttpError(503, "Registre pas encore constitué")
    return actes


def _decisions_actes(numeros):
    """Décisions DC (hors décisions annexes) sur les lois du registre, par numéro de loi : DecisionCC depuis
    2002, DecisionHistoriqueCC avant."""
    from donnees.models import DecisionHistoriqueCC

    res = {}
    recentes = DecisionCC.objects.filter(nature="DC", annexe="", loi__numero__in=numeros).select_related(
        "loi"
    )
    anciennes = DecisionHistoriqueCC.objects.filter(annexe="", loi_numero__in=numeros)
    for loi, d in [(d.loi.numero, d) for d in recentes] + [(d.loi_numero, d) for d in anciennes]:
        x = {"numero": d.numero, "date": d.date, "issue": d.get_issue_principale_display(), "url": d.url_cc}
        if x not in res.setdefault(loi, []):
            res[loi].append(x)
    return {n: sorted(v, key=lambda x: x["date"]) for n, v in res.items()}


@router.get("/registre-actes/resume", response=list[ResumeActeSortie], tags=["détail"])
def registre_actes_resume(request):
    """Registre des actes structurants : pour chaque acte, l'année de publication, la nature et les textes de
    la liste qu'il modifie (clés de `ModificationActe.Cible`), pour les comptes et les filtres de la page."""
    return [
        {
            "annee": a.date_publication.year,
            "nature": a.nature,
            "textes": sorted({m.texte_modifie for m in a.modifications.all()}),
        }
        for a in _actes()
    ]


@router.get("/registre-actes", response=list[ActeSortie], tags=["détail"])
def registre_actes(
    request, annee: int | None = None, texte: str | None = None, nature: str | None = None,
    depuis: int | None = None, page: int = 1,
):  # fmt: skip
    """Registre des actes structurants (lois constitutionnelles et organiques, lois et ordonnances qui
    modifient un texte de la liste) publiés au Journal officiel depuis 1990, du plus récent au plus ancien,
    avec la proposition qui modifie chaque texte, citée telle quelle, et la décision du Conseil
    constitutionnel sur la loi s'il y en a une. Filtres : `annee` et `depuis` (année de publication),
    `texte` (clé du texte modifié), `nature` (LOI_CONSTIT, LOI_ORGANIQUE, LOI, ORDONNANCE). Par pages de
    50 textes (`page`, à partir de 1)."""
    actes = [
        a
        for a in _actes()
        if (annee is None or a.date_publication.year == annee)
        and (depuis is None or a.date_publication.year >= depuis)
        and (nature is None or a.nature == nature)
        and (texte is None or any(m.texte_modifie == texte for m in a.modifications.all()))
    ][TAILLE_PAGE_ACTES * (max(page, 1) - 1) : TAILLE_PAGE_ACTES * max(page, 1)]
    decisions = _decisions_actes([a.numero for a in actes if a.nature != "ORDONNANCE" and a.numero])
    return [
        {
            "nature": a.nature,
            "numero": a.numero,
            "date": a.date,
            "date_publication": a.date_publication,
            "titre": a.titre,
            "url": a.url_source,
            "modifications": [
                {"texte": m.texte_modifie, "article": m.article, "phrase": m.phrase, "url": m.url_source}
                for m in a.modifications.all()
            ],
            "decisions": decisions.get(a.numero, []) if a.nature != "ORDONNANCE" else [],
        }
        for a in actes
    ]


class MotTitreSortie(Schema):
    liste: str
    expression: str
    slug: str


class TitreJOSortie(Schema):
    nature: str
    numero: str
    date: dt.date | None
    date_publication: dt.date | None
    titre: str
    url: str
    mots: list[MotTitreSortie]


class EcartTitreSortie(Schema):
    classe: str
    raison: str
    nombre: int


class TitreARelireSortie(Schema):
    identifiant: str
    date_publication: dt.date | None
    titre: str
    mots: list[MotTitreSortie]


class TitresJOSortie(Schema):
    textes: list[TitreJOSortie]
    ecartes: list[EcartTitreSortie]
    a_relire: list[TitreARelireSortie]


@router.get("/journal-officiel/titres", response=TitresJOSortie, tags=["détail"])
def titres_journal_officiel(request):
    """Textes publiés au Journal officiel depuis 1990 dont le titre emploie un mot du registre des listes
    (relecture versionnée, docs/jalon3/titres-jo-relecture.csv), du plus récent au plus ancien, avec le lien
    Légifrance de chacun ; liste sans courbe ni comptage annuel. `ecartes` : titres relus et non publiés (hors
    sujet ou indécis), comptés par raison. `a_relire` : titres trouvés pas encore relus, non publiés sur le
    site (la revue de nuit les relit). 503 tant que la première collecte n'a rien trouvé."""
    from donnees.models import TitreJournalOfficiel
    from listes.calculs import slug

    titres = list(TitreJournalOfficiel.objects.order_by("-date_publication", "-numero", "identifiant_source"))
    if not titres:
        raise HttpError(503, "Titres du Journal officiel pas encore collectés")

    def mots(t):
        return [{**m, "slug": slug(m["expression"])} for m in t.mots]

    A_RELIRE = TitreJournalOfficiel.Classe.A_RELIRE
    # un emploi non publié : son expression a été retirée du registre depuis la relecture
    ecartes = Counter(
        (t.classe, t.raison or "expression retirée du registre")
        for t in titres
        if not t.publie and t.classe != A_RELIRE
    )
    return {
        "textes": [
            {
                "nature": t.nature,
                "numero": t.numero,
                "date": t.date,
                "date_publication": t.date_publication,
                "titre": t.titre,
                "url": t.url_source,
                "mots": mots(t),
            }
            for t in titres
            if t.publie
        ],
        "ecartes": [
            {"classe": c, "raison": r, "nombre": n}
            for (c, r), n in sorted(ecartes.items(), key=lambda x: (-x[1], x[0]))
        ],
        "a_relire": [
            {
                "identifiant": t.identifiant_source,
                "date_publication": t.date_publication,
                "titre": t.titre,
                "mots": mots(t),
            }
            for t in titres
            if t.classe == A_RELIRE
        ],
    }
