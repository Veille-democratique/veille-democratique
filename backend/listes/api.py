"""API du jalon 3 : listes de mots (docs/jalon3/jalon3-definitions.md, § 11). Lecture seule.

Le classement est une interprétation automatisée (Claude Haiku 5.5, consignes publiées) : chaque réponse
donne la version des consignes et la date du dernier import.
"""

import csv
import gzip
import io
import json
import zlib
from pathlib import Path

from django.conf import settings
from django.db.models import Count
from django.http import Http404, HttpResponse, StreamingHttpResponse
from ninja import Query, Router

from listes import calculs
from listes.models import Classement, Expression, Occurrence, OccurrenceExpression, Seance, VolumeMensuel

router = Router(tags=["listes de mots"])
CHAMBRES = ("an", "senat")  # jalon 5 : chiffres séparés par chambre, Assemblée par défaut
DOSSIER = Path(settings.RACINE_DEPOT) / "docs/jalon3"
PAR_PAGE = 50
# Numéro de page borné (revue de nuit n° 22, F1) : un numéro démesuré faisait déborder l'OFFSET de PostgreSQL
# (réponse 500) ; la plus grande liste compte environ 230 pages. Hors bornes : réponse 422.
PAGE = Query(1, ge=1, le=10_000)
# Année bornée à ce que Python accepte pour une date (revue de nuit n° 55, F2) : `annee=602827151`, demandée
# par un robot, faisait échouer le filtre (réponse 500). Hors bornes : réponse 422.
ANNEE = Query(None, ge=1, le=9999)


def _chambre(chambre):
    if chambre not in CHAMBRES:
        raise Http404("Chambre inconnue (an ou senat)")
    return chambre


def _contexte(chambre="an"):
    imp = calculs.dernier_import()
    if imp is None:
        raise Http404("Listes non importées")
    return {
        "consignes": imp.consignes,
        "import": imp.date,
        "modele": "Claude Haiku 5.5",
        "relecture": calculs.relecture(DOSSIER, _chambre(chambre)),
    }


@router.get("/resume")
def resume(request, chambre: str = "an"):
    """Comptes par liste et par famille : emplois, mises à distance, hors sujet, indécis."""
    return {**_contexte(chambre), "chambre": chambre, "listes": calculs.resume(_chambre(chambre))}


@router.get("/disqualifier-les-arbitres")
def l7(request, chambre: str = "an"):
    """L7 : comptes par législature (Sénat : par année) et par expression, tous les extraits classés."""
    return {**_contexte(chambre), "chambre": chambre, **calculs.l7(_chambre(chambre))}


@router.get("/hors-de-la-communaute-politique")
def l8a(request, chambre: str = "an"):
    """L8 a : série annuelle de la liste (années de changement de législature en deux lignes), expressions."""
    return {**_contexte(chambre), "chambre": chambre, **calculs.l8a(_chambre(chambre))}


@router.get("/cadres-de-la-guerre-et-de-l-exception")
def l9(request, chambre: str = "an"):
    """L9 : comme L8 a, plus les domaines auxquels les cadres sont appliqués (définitions § 5.3)."""
    return {**_contexte(chambre), "chambre": chambre, **calculs.l9(_chambre(chambre))}


@router.get("/familles")
def familles(request, chambre: str = "an"):
    """L6 : parts de chaque terme dans sa famille, par année (seuils : 50 emplois par an, 20 par terme)."""
    return {
        **_contexte(chambre),
        "seuil_famille": calculs.SEUIL_FAMILLE,
        "seuil_terme": calculs.SEUIL_TERME,
        "chambre": chambre,
        "familles": calculs.familles(_chambre(chambre)),
    }


@router.get("/reception")
def reception(request, chambre: str = "an"):
    """Réception en séance : emplois suivis d'applaudissements, de protestations ou exclamations, et indice
    rapporté au taux de base de la législature (Assemblée seulement ; docs/jalon5/reception-en-seance.md)."""
    res = calculs.reception(_chambre(chambre))
    if res is None:
        raise Http404("Réception en séance : Assemblée seulement")
    return {**_contexte(chambre), "chambre": chambre, **res}


@router.get("/reception/extraits")
def reception_extraits(request, liste: str, leg: int, reaction: str, page: int = 1):
    """Extraits comptés par un nombre de la page Réception en séance : emplois de `liste` dans la
    législature `leg` suivis de `reaction` (« applaudissements » ou « protestations »), par pages de 50.
    Assemblée seulement."""
    res = calculs.reception()
    fiche = next((x for x in res["listes"] if x["liste"] == liste), None)
    if fiche is None or reaction not in calculs.REACTIONS:
        raise Http404("Liste ou réaction inconnue")
    tous = calculs.extraits_reception(liste, leg, reaction)
    page = max(1, page)
    return {
        **_contexte(),
        "chambre": "an",
        "liste": {k: fiche[k] for k in ("liste", "code", "adresse", "intitule", "famille", "slug")},
        "legislature": leg,
        "emplois": next((x["emplois"] for x in fiche["par_legislature"] if x["legislature"] == leg), 0),
        "reaction": reaction,
        "total": len(tous),
        "page": page,
        "par_page": PAR_PAGE,
        "occurrences": tous[(page - 1) * PAR_PAGE : page * PAR_PAGE],
    }


@router.get("/extraits")
def extraits(
    request,
    liste: str,
    expr: str | None = None,
    classe: str | None = None,
    leg: int | None = None,
    orateur: str | None = None,
    annee: int | None = ANNEE,
    categorie: str | None = None,
    page: int = PAGE,
    chambre: str = "an",
    compte: bool = False,
):
    """Extraits d'une liste (`liste` : adresse de sa page, par exemple « disqualifier-les-arbitres »), du
    plus ancien au plus récent, par pages de 50. Filtres : `expr` (adresse d'une expression de la liste, ou
    l'expression en toutes lettres), et
    ceux des extraits d'une expression. `comptes` : extraits par classe avec les autres filtres. `compte` : le
    nombre seul, sans les extraits (encart « Lire les N extraits » des pages des listes)."""
    nom = calculs.liste_par_adresse(liste)
    if nom is None:
        raise Http404("Liste inconnue")
    if classe and classe not in Classement.Classe.values:
        raise Http404("Classe inconnue")
    if orateur and orateur not in ("gouvernement", "interruptions"):
        raise Http404("Orateur inconnu")
    if categorie and categorie not in calculs.CATEGORIES_ORATEUR:
        raise Http404("Catégorie d'orateur inconnue")
    exprs = {
        calculs.slug(e): e
        for e in Expression.objects.filter(liste=nom, statut=Expression.Statut.ACTIVE).values_list(
            "expression", flat=True
        )
    }
    # Adresse (gouvernement-des-juges) ou expression en toutes lettres (« gouvernement des juges », outil MCP
    # extraits) : slug() ne change pas une adresse déjà formée (audit de qualité du 14/12/2026, S2).
    expr = calculs.slug(expr) if expr else expr
    if expr and expr not in exprs:
        raise Http404("Expression inconnue")
    filtres = {
        "expression": exprs.get(expr) if expr else None,
        "legislature": leg,
        "orateur_": orateur,
        "annee": annee,
        "categorie": categorie,
        "chambre": _chambre(chambre),
    }
    q = calculs.extraits_liste(nom, classe=classe, **filtres)
    total = q.count()
    if compte:
        return {"total": total}
    autres = calculs.extraits_liste(nom, **filtres)  # comptes par classe : page complète seulement (F2)
    comptes = dict(autres.order_by().values_list("classement__classe").annotate(n=Count("id", distinct=True)))
    code, adresse, intitule = calculs.LISTES[nom]
    return {
        **_contexte(chambre),
        "chambre": chambre,
        "liste": {"code": code, "adresse": adresse, "intitule": intitule},
        "expressions": [{"slug": s, "expression": e} for s, e in sorted(exprs.items(), key=lambda x: x[1])],
        "total": total,
        "page": page,
        "par_page": PAR_PAGE,
        "comptes": {c: comptes.get(c, 0) for c in Classement.Classe.values},
        "occurrences": [calculs.extrait_de_liste(o, nom) for o in q[(page - 1) * PAR_PAGE : page * PAR_PAGE]],
    }


@router.get("/expressions/{slug}")
def expression(request, slug: str, chambre: str = "an"):
    fiche = calculs.expression(slug, _chambre(chambre))
    if fiche is None:
        raise Http404("Expression inconnue")
    return {**_contexte(chambre), "chambre": chambre, **fiche}


@router.get("/expressions/{slug}/frise")
def frise(request, slug: str):
    """Emplois par année à l'Assemblée et au Sénat (jamais additionnés) et repères : premier emploi relevé
    dans chaque chambre, premier emploi par un membre du Gouvernement dans chaque chambre, premier titre au
    Journal officiel. Un premier emploi antérieur au 1er janvier 2018 vaut `{"date_donnee": false}` (« dès
    le début du corpus »)."""
    f = calculs.frise(slug)
    if f is None:
        raise Http404("Expression inconnue")
    return f


@router.get("/expressions/{slug}/occurrences")
def occurrences(
    request,
    slug: str,
    classe: str | None = None,
    leg: int | None = None,
    orateur: str | None = None,
    annee: int | None = ANNEE,
    categorie: str | None = None,
    page: int = PAGE,
    chambre: str = "an",
):
    """Extraits classés, du plus ancien au plus récent, par pages de 50. Filtres : `classe`, `leg`
    (législature), `orateur` (« gouvernement » ou « interruptions »), `annee`, `categorie` (catégorie
    exclusive d'orateur des graphiques : « deputes », « interruptions », « gouvernement », « autres »).
    `comptes` : extraits par classe avec les autres filtres (boutons de classe de la page)."""
    fiche = calculs.expression(slug, _chambre(chambre))
    if fiche is None:
        raise Http404("Expression inconnue")
    if classe and classe not in Classement.Classe.values:
        raise Http404("Classe inconnue")
    if orateur and orateur not in ("gouvernement", "interruptions"):
        raise Http404("Orateur inconnu")
    if categorie and categorie not in calculs.CATEGORIES_ORATEUR:
        raise Http404("Catégorie d'orateur inconnue")
    filtres = {
        "legislature": leg,
        "orateur_": orateur,
        "annee": annee,
        "categorie": categorie,
        "chambre": chambre,
    }
    autres = calculs.occurrences(expression=fiche["expression"], **filtres)
    comptes = dict(autres.order_by().values_list("classement__classe").annotate(n=Count("id", distinct=True)))
    q = calculs.occurrences(expression=fiche["expression"], classe=classe, **filtres)
    total = q.count()
    return {
        "total": total,
        "page": page,
        "par_page": PAR_PAGE,
        "comptes": {c: comptes.get(c, 0) for c in Classement.Classe.values},
        "occurrences": [calculs.extrait(o) for o in q[(page - 1) * PAR_PAGE : page * PAR_PAGE]],
    }


@router.get("/registre")
def registre(request):
    """Toutes les fiches du registre, jamais effacées : actives, retirées (date et raison), hors liste."""
    r = json.loads((DOSSIER / "registre.json").read_text(encoding="utf-8"))
    return {
        **_contexte(),
        "titre": r["titre"],
        "regles": r["regles"],
        "ouverture": r["ouverture"],
        "fiches": calculs.registre(),
        "historique": calculs.historique_registre(r, calculs.entrees_attente()),
    }


@router.get("/registre/fichier")
def registre_fichier(request):
    """Le registre tel qu'il est publié (JSON), à télécharger : fiches, règles et historique."""
    contenu = (DOSSIER / "registre.json").read_bytes()
    reponse = HttpResponse(contenu, content_type="application/json; charset=utf-8")
    reponse["Content-Disposition"] = 'attachment; filename="registre-listes-de-mots.json"'
    return reponse


@router.get("/temoins")
def temoins(request, chambre: str = "an"):
    """Mots prononcés et mots témoins (amendement, commission, article) pour un million de mots, par an."""
    return {**_contexte(chambre), "chambre": chambre, "temoins": calculs.temoins(_chambre(chambre))}


@router.get("/consignes")
def consignes(request):
    """Texte intégral des consignes du classement en vigueur."""
    ctx = _contexte()
    chemin = DOSSIER / f"consignes-classement-{ctx['consignes']}.txt"
    if not chemin.exists():
        raise Http404("Consignes absentes")
    texte = chemin.read_text(encoding="utf-8")
    return {**ctx, "texte": texte}


@router.get("/production")
def production(request):
    """Comment ces chiffres sont produits : archives de l'Assemblée (adresse, date, MD5 publié et calculé),
    volumes à chaque étape et fichiers importés depuis le poste (empreinte SHA-256)."""
    from django.db.models import Sum

    from api.api import api

    imp = calculs.dernier_import()
    if imp is None:
        raise Http404("Listes non importées")
    cl_an = Classement.objects.filter(occurrence__seance__chambre="an")
    classes = dict(cl_an.values_list("classe").annotate(n=Count("id")))
    vol = VolumeMensuel.objects.filter(chambre="an").aggregate(mots=Sum("mots"), mois=Count("id"))
    vol_senat = VolumeMensuel.objects.filter(chambre="senat").aggregate(mots=Sum("mots"), mois=Count("id"))
    return {
        **_contexte(),
        "version": api.version,
        "commit": imp.commit,
        "sources": imp.sources,
        "fichiers": [{"nom": k, "sha256": v} for k, v in imp.fichiers.items()],
        "volumes": {
            "seances": Seance.objects.filter(chambre="an").count(),
            "occurrences": Occurrence.objects.filter(seance__chambre="an").count(),
            "expressions": Expression.objects.filter(statut="active").count(),
            "classes": {c: classes.get(c, 0) for c, _ in Classement.Classe.choices},
            "corriges": cl_an.filter(corrige=True).count(),
            "mots": vol["mots"] or 0,
            "mois": vol["mois"],
        },
        # Sénat (jalon 5) : volumes à part, jamais additionnés à ceux de l'Assemblée
        "volumes_senat": {
            "seances": Seance.objects.filter(chambre="senat").count(),
            "occurrences": Occurrence.objects.filter(seance__chambre="senat").count(),
            "mots": vol_senat["mots"] or 0,
            "mois": vol_senat["mois"],
        },
    }


COLONNES_OCCURRENCES = [
    "uid", "date", "legislature", "compte_rendu", "liste_code", "liste", "expression", "forme", "classe",
    "justification", "corrige", "motif_correction", "consignes", "categorie_orateur", "orateur", "qualite",
    "groupe", "interruption", "chambre",
]  # fmt: skip


@router.get("/export/occurrences.csv")
def export_occurrences(request):
    """Toutes les occurrences des expressions actives, une ligne par occurrence et par expression, avec
    leur classement (CSV, UTF-8, séparateur « ; ») : de quoi refaire les comptes (épreuve D2, décision du
    21/11/2026). Sans le texte de l'extrait, lisible au compte rendu de la séance ; orateur nommé pour les
    seuls députés et membres du Gouvernement, les autres désignés par leur qualité."""
    compresse, longueur = export_compresse()
    reponse = StreamingHttpResponse(_decompresser(compresse), content_type="text/csv; charset=utf-8")
    reponse["Content-Length"] = str(longueur)
    reponse["Content-Disposition"] = 'attachment; filename="observatoire-listes-de-mots-occurrences.csv"'
    return reponse


def export_compresse() -> tuple[bytes, int]:
    """Fichier calculé une fois par import (revue n° 18, M1), gardé compressé par chaque processus Gunicorn et
    servi en flux (audit du 14/12/2026, P1 : 26 Mo en clair, processus tué par manque de mémoire le 15/12).
    Préparé d'avance par `prechauffage.py`."""
    ctx = _contexte()
    return calculs._memo("export_occurrences_csv", lambda: _export_occurrences(ctx))


def _decompresser(compresse: bytes, morceau: int = 256 * 1024):
    d = zlib.decompressobj(wbits=31)  # en-tête gzip
    for i in range(0, len(compresse), morceau):
        yield d.decompress(compresse[i : i + morceau])
    yield d.flush()


def _export_occurrences(ctx) -> tuple[bytes, int]:
    """Le fichier compressé (gzip) et sa taille en clair ; écrit par lots, jamais entier en clair."""
    from api.routes.exports import _cellule_csv

    lignes = (
        OccurrenceExpression.objects.filter(expression__statut=Expression.Statut.ACTIVE)
        .select_related("expression", "occurrence__seance", "occurrence__classement")
        .order_by(
            "occurrence__seance__jour", "occurrence__uid", "expression__liste", "expression__expression"
        )
    )
    sortie = io.BytesIO()
    gz = gzip.GzipFile(fileobj=sortie, mode="wb", compresslevel=6, mtime=0)
    longueur = 0
    tampon = io.StringIO()
    tampon.write("\ufeff")  # BOM : ouverture correcte dans les tableurs
    ecrivain = csv.writer(tampon, delimiter=";")
    ecrivain.writerow(COLONNES_OCCURRENCES)

    def vider():
        nonlocal longueur
        octets = tampon.getvalue().encode("utf-8")
        longueur += len(octets)
        gz.write(octets)
        tampon.seek(0)
        tampon.truncate()

    for n, oe in enumerate(lignes.iterator(chunk_size=2000)):
        if n % 2000 == 1999:
            vider()
        o, e = oe.occurrence, oe.expression
        code, _adresse, intitule = calculs.LISTES.get(e.liste, ("L6", "", calculs.nom_famille(e.liste)))
        c = o.classement
        depute = o.categorie in calculs.PARLEMENTAIRES
        nomme = depute or o.categorie == Occurrence.Categorie.GOUVERNEMENT
        ligne = [
            o.uid, o.seance.jour.isoformat(), o.seance.legislature_id, o.seance.url_compte_rendu, code,
            intitule if code != "L6" else f"famille « {intitule} »", e.expression, o.forme, c.classe,
            c.justification, int(c.corrige), c.motif_correction, c.consignes or ctx["consignes"], o.categorie,
            o.orateur if nomme else "",
            "" if depute else o.qualite, o.groupe_sigle if depute else "", int(o.interruption),
            o.seance.chambre,
        ]  # fmt: skip
        ecrivain.writerow([_cellule_csv(x) for x in ligne])
    vider()
    gz.close()
    return sortie.getvalue(), longueur
