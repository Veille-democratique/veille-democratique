"""Orchestration de la collecte : téléchargement → contrôle → extraction → brut versionné."""

import datetime as dt
import email.utils
import json
import logging
import re
import tempfile
import time
from pathlib import Path

import requests
from django.conf import settings

from . import site_cc
from .enregistrement import Bilan, enregistrer
from .extraction import (
    fiches_senateurs,
    filtre_titres,
    garder_acte,
    garder_dissolution,
    garder_ordonnance,
    garder_regime,
    garder_revision,
    lignes_historique_49,
    objets_archive_an,
    objets_archive_dila,
    objets_ce_dissolutions,
    objets_csv_senat,
    objets_jade_dissolutions,
    objets_senateurs,
    parcourir_jorf,
    texte_pdf,
)
from .models import Collecte, EnregistrementBrut, Source
from .sources import (
    BASES_SENATEURS,
    CE_DECISIONS,
    FICHIERS_AN,
    FICHIERS_SENAT,
    FONDS_DILA,
    FONDS_FILTRES,
    LISTES_SENATEURS,
    PAGES_HISTORIQUE_49,
    SENAT_SENATEURS,
    SOURCES_SANS_FICHIER,
    TABLES_CC_DEBUT,
    FichierAN,
)
from .telechargement import (
    ENTETES,
    deja_traite,
    lister_fichiers_dila,
    md5_publie_an,
    telecharger,
)

journal = logging.getLogger(__name__)


def _finaliser(collecte: Collecte, bilan: Bilan | None, note: str = "") -> Collecte:
    collecte.message = note or str(bilan)
    collecte.save(update_fields=["message"])
    journal.info("%s : %s", collecte, collecte.message)
    return collecte


def _echec(collecte: Collecte, erreur: Exception) -> Collecte:
    """Intégration impossible (archive illisible, donnée inattendue…) : la collecte passe en échec, avec la
    cause, sans interrompre les autres fichiers. Elle sera retentée à la collecte suivante."""
    journal.exception("Intégration impossible : %s", collecte)
    collecte.statut = Collecte.Statut.ECHEC
    collecte.message = f"intégration impossible : {type(erreur).__name__} : {erreur}"[:2000]
    collecte.save(update_fields=["statut", "message"])
    return collecte


def archive_inchangee(fichier: FichierAN, md5_publie: str) -> Collecte | None:
    """Collecte « inchangée » si l'archive publiée est celle déjà intégrée, sans la retélécharger.

    Critères (tous requis) : même date de publication (Last-Modified) et même taille (Content-Length) que la
    dernière collecte réussie de ce fichier, et, si l'AN publie un MD5, même MD5 que celui calculé alors.
    Évite de retélécharger chaque nuit les archives figées (15e, 16e législatures) ; décision du 04/11/2026,
    après des téléchargements tronqués par le serveur de l'AN. En cas de doute (requête impossible, en-tête
    absent), on télécharge.
    """
    precedente = (
        Collecte.objects.filter(
            source=fichier.source,
            legislature=fichier.legislature,
            nom_fichier=fichier.nom_fichier,
            statut=Collecte.Statut.OK,
            last_modified__isnull=False,
            taille__isnull=False,
        )
        .exclude(md5_calcule="")
        .order_by("-date_collecte")
        .first()
    )
    if precedente is None:
        return None
    try:
        entetes = requests.head(fichier.url, headers=ENTETES, timeout=60, allow_redirects=True).headers
        last_modified = email.utils.parsedate_to_datetime(entetes["Last-Modified"])
        taille = int(entetes["Content-Length"])
    except requests.RequestException, KeyError, ValueError, TypeError:
        return None
    if last_modified != precedente.last_modified or taille != precedente.taille:
        return None
    if md5_publie and md5_publie != precedente.md5_calcule:
        return None
    return Collecte.objects.create(
        source=fichier.source,
        legislature=fichier.legislature,
        url=fichier.url,
        nom_fichier=fichier.nom_fichier,
        md5_publie=md5_publie,
        md5_calcule=precedente.md5_calcule,
        taille=taille,
        last_modified=last_modified,
        chemin_local=precedente.chemin_local,
        statut=Collecte.Statut.OK,
        message=f"archive inchangée depuis la collecte du {precedente.date_collecte:%d/%m/%Y} "
        "(date de publication, taille et MD5 identiques) : non retéléchargée",
    )


def collecter_fichier_an(fichier: FichierAN) -> Collecte:
    try:
        page = requests.get(fichier.page_md5, headers=ENTETES, timeout=60).text
        md5 = md5_publie_an(page, fichier.nom_fichier)
    except requests.RequestException:
        md5 = ""  # on télécharge quand même ; l'absence de MD5 publié reste visible (md5_publie vide)
    if inchangee := archive_inchangee(fichier, md5):
        journal.info("%s : %s", inchangee, inchangee.message)
        return inchangee
    collecte, chemin = telecharger(fichier.source, fichier.url, fichier.legislature, md5)
    if chemin is None:
        return collecte
    if deja_traite(collecte.source, collecte.nom_fichier, collecte.md5_calcule):
        return _finaliser(collecte, None, "archive identique à une collecte déjà intégrée")
    try:
        objets = objets_archive_an(chemin, fichier.legislature, scrutins=fichier.source == Source.AN_SCRUTINS)
        return _finaliser(collecte, enregistrer(collecte, objets))
    except Exception as erreur:  # noqa: BLE001 — un fichier défaillant ne doit pas bloquer les autres
        return _echec(collecte, erreur)


def horodatage_dila(nom: str) -> str:
    """« Freemium_dole_global_20250713-140000.tar.gz » → « 20250713-140000 » (date ET heure : un incrément
    publié le jour du stock, mais avant lui, est antérieur au stock ; revue du 05/11/2026, I2)."""
    return nom.removesuffix(".tar.gz").split("_")[-1]


def archives_a_traiter(source: str, noms: list[str]) -> list[str]:
    """Archives du fonds à intégrer pour `source`, dans l'ordre : stock global (si jamais intégré, ou plus
    récent que tout ce qui l'est) puis incréments non encore intégrés."""
    deja = set(
        Collecte.objects.filter(
            source=source, statut=Collecte.Statut.OK, message__startswith="intégré"
        ).values_list("nom_fichier", flat=True)
    )
    stocks = [n for n in noms if n.startswith("Freemium_")]
    increments = [n for n in noms if not n.startswith("Freemium_")]
    a_traiter = []
    stocks_integres = sorted(n for n in deja if n.startswith("Freemium_"))
    increments_integres = sorted((n for n in deja if not n.startswith("Freemium_")), key=horodatage_dila)
    dernier_integre = max(
        [horodatage_dila(n) for n in stocks_integres] + [horodatage_dila(n) for n in increments_integres]
        or [""]
    )
    if stocks and (not stocks_integres or horodatage_dila(stocks[-1]) > dernier_integre):
        # Premier stock, ou stock plus récent que tout ce qui est intégré : on l'intègre. La DILA supprime ses
        # incréments quand elle publie un nouveau stock (constaté le 09/11/2026) : un incrément jamais vu
        # serait sinon perdu. Un stock plus ancien que le dernier incrément intégré n'est pas appliqué : il
        # ramènerait des textes à une version antérieure.
        stock = stocks[-1]
        a_traiter.append(stock)
        if stocks_integres:
            journal.info("%s : nouveau stock %s intégré (précédent : %s)", source, stock, stocks_integres[-1])
    elif stocks_integres:
        stock = stocks_integres[-1]
        if stocks and stocks[-1] > stock:
            journal.info(
                "%s : stock %s plus ancien que le dernier incrément intégré, non appliqué", source, stocks[-1]
            )
    else:
        stock = None
    if stock:
        # Seuls les incréments postérieurs au stock intégré s'appliquent, à CHAQUE collecte : un incrément
        # antérieur, encore listé par la DILA, ramènerait des textes à une version plus ancienne que celle
        # du stock (correctif du 04/11/2026, collecte/reparation.py).
        increments = [n for n in increments if horodatage_dila(n) >= horodatage_dila(stock)]
    a_traiter += [n for n in increments if n not in deja]
    return a_traiter


# Sources du fonds JORF : une seule lecture de chaque archive, chaque objet passé aux filtres de toutes
# (audit du 13/12/2026, A5 et X3). Valeur : fabrique du filtre (registre des titres relu à chaque fois).
FILTRES_JORF = {
    Source.JORF: lambda: garder_dissolution,
    Source.JORF_ORDONNANCES: lambda: garder_ordonnance,
    Source.JORF_REGIMES: lambda: garder_regime,
    Source.JORF_ACTES: lambda: garder_acte,
    Source.JORF_TITRES: filtre_titres,
    Source.JORF_REVISIONS: lambda: garder_revision,
}


def collecter_fonds_dila(source: str) -> list[Collecte]:
    """Stock global (si jamais intégré) puis incréments non encore intégrés, dans l'ordre."""
    if source in FILTRES_JORF:
        return collecter_fonds_jorf([source])
    url = FONDS_DILA[source]
    resultats = []
    for nom in archives_a_traiter(source, lister_fichiers_dila(url)):
        collecte, chemin = telecharger(source, url + nom)
        if chemin is not None:
            extraire = objets_jade_dissolutions if source == Source.JADE else objets_archive_dila
            try:
                _finaliser(collecte, enregistrer(collecte, extraire(chemin)))
            except Exception as erreur:  # noqa: BLE001
                _echec(collecte, erreur)
            if source in FONDS_FILTRES:
                chemin.unlink(
                    missing_ok=True
                )  # seul le filtre est gardé (brut) : l'archive ne reste pas sur le disque
        resultats.append(collecte)
        if collecte.statut != Collecte.Statut.OK:
            break  # ne pas appliquer un incrément plus récent après un échec
    return resultats


def collecter_fonds_jorf(sources: list[str]) -> list[Collecte]:
    """Fonds JORF pour plusieurs sources (audit du 13/12/2026, A5) : chaque archive est téléchargée et lue
    une seule fois pour toutes les sources qui l'attendent, chacune gardant sa collecte et son brut. Les
    archives sont prises dans l'ordre chronologique ; une source en échec sur une archive n'applique plus les
    suivantes (comme collecter_fonds_dila), les autres continuent."""
    url = FONDS_DILA[sources[0]]
    noms = lister_fichiers_dila(url)
    plans = {s: archives_a_traiter(s, noms) for s in sources}
    ordre = sorted(
        set().union(*plans.values()), key=lambda n: (horodatage_dila(n), not n.startswith("Freemium_"))
    )
    arretees, resultats = set(), []
    for nom in ordre:
        attendue = [s for s in sources if nom in plans[s] and s not in arretees]
        if not attendue:
            continue
        premiere, chemin = telecharger(attendue[0], url + nom)
        collectes = {attendue[0]: premiere} | {s: _copie_collecte(premiere, s) for s in attendue[1:]}
        if chemin is not None:
            try:
                _integrer_jorf(chemin, collectes)
            finally:
                chemin.unlink(missing_ok=True)  # seul le filtre est gardé (brut)
        for source, collecte in collectes.items():
            resultats.append(collecte)
            if collecte.statut != Collecte.Statut.OK:
                arretees.add(source)
    return resultats


def _copie_collecte(collecte: Collecte, source: str) -> Collecte:
    """Même téléchargement, enregistré pour une autre source du fonds (provenance de son brut)."""
    champs = ("legislature", "url", "nom_fichier", "md5_publie", "md5_calcule", "taille", "last_modified")
    return Collecte.objects.create(
        source=source,
        statut=collecte.statut,
        message=collecte.message,
        chemin_local=collecte.chemin_local,
        **{c: getattr(collecte, c) for c in champs},
    )


def _integrer_jorf(chemin: Path, collectes: dict[str, Collecte]) -> None:
    """Une lecture de l'archive ; les objets gardés par chaque filtre vont dans un fichier temporaire (le
    stock en garde des dizaines de Mo), puis chaque source enregistre les siens. Un filtre qui lève une
    exception ne met en échec que sa source."""
    erreurs: dict[str, Exception] = {}

    def protege(source, garder):
        def filtre(texte, article, xml):
            if source in erreurs:
                return None
            try:
                return garder(texte, article, xml)
            except Exception as erreur:  # noqa: BLE001
                erreurs[source] = erreur
                return None

        return filtre

    with tempfile.TemporaryDirectory(dir=chemin.parent) as dossier:
        fichiers = {s: Path(dossier) / f"{s}.jsonl" for s in collectes}
        sorties = {s: f.open("w", encoding="utf-8") for s, f in fichiers.items()}
        try:
            filtres = {s: protege(s, FILTRES_JORF[s]()) for s in collectes}
            for source, identifiant, objet in parcourir_jorf(chemin, filtres):
                sorties[source].write(json.dumps([identifiant, objet], ensure_ascii=False) + "\n")
        except Exception as erreur:  # noqa: BLE001 — archive illisible : toutes ses sources en échec
            for collecte in collectes.values():
                _echec(collecte, erreur)
            return
        finally:
            for sortie in sorties.values():
                sortie.close()
        for source, collecte in collectes.items():
            if source in erreurs:
                _echec(collecte, erreurs[source])
                continue
            try:
                _finaliser(collecte, enregistrer(collecte, _relire(fichiers[source])))
            except Exception as erreur:  # noqa: BLE001
                _echec(collecte, erreur)


def _relire(fichier: Path):
    with fichier.open(encoding="utf-8") as entree:
        for ligne in entree:
            identifiant, objet = json.loads(ligne)
            yield identifiant, objet


def mois_ce(index: str) -> list[str]:
    """Adresses relatives des archives mensuelles listées par l'index du Conseil d'État, triées."""
    return sorted(set(re.findall(r'href="(/DCE/\d{4}/\d\d/CE_\d{6}\.zip)"', index)))


def collecter_decisions_ce(pause: float = 3.0) -> list[Collecte]:
    """Décisions du Conseil d'État sur les décrets de dissolution (29/11/2026). Chaque archive mensuelle
    non encore
    intégrée est téléchargée ; les deux plus récentes le sont chaque nuit (le mois en cours s'enrichit chaque
    jour) et ne sont réintégrées que si leur MD5 change. Une archive à la fois, avec une pause ; archive
    supprimée
    après intégration (seules les décisions filtrées sont gardées)."""
    racine = CE_DECISIONS.split("/DCE/")[0]
    try:
        liens = mois_ce(requests.get(CE_DECISIONS, headers=ENTETES, timeout=60).text)
    except requests.RequestException as erreur:
        collecte = Collecte.objects.create(
            source=Source.CE_DECISIONS, url=CE_DECISIONS, nom_fichier="index", statut=Collecte.Statut.ECHEC,
            message=f"index illisible : {erreur}"[:2000],
        )  # fmt: skip
        return [collecte]
    deja = set(
        Collecte.objects.filter(
            source=Source.CE_DECISIONS, statut=Collecte.Statut.OK, message__startswith="intégré"
        ).values_list("nom_fichier", flat=True)
    )
    a_traiter = [lien for lien in liens if lien.rsplit("/", 1)[1] not in deja] + liens[-2:]
    resultats = []
    for lien in dict.fromkeys(a_traiter):
        collecte, chemin = telecharger(Source.CE_DECISIONS, racine + lien)
        if chemin is not None:
            if deja_traite(collecte.source, collecte.nom_fichier, collecte.md5_calcule):
                _finaliser(collecte, None, "archive identique à une collecte déjà intégrée")
            else:
                try:
                    _finaliser(collecte, enregistrer(collecte, objets_ce_dissolutions(chemin)))
                except Exception as erreur:  # noqa: BLE001
                    _echec(collecte, erreur)
            chemin.unlink(missing_ok=True)
        resultats.append(collecte)
        time.sleep(pause)
    return resultats


def collecter_themes_senat(url: str) -> Collecte:
    """Lois promulguées et leurs thèmes (Sénat) : petit fichier, retéléchargé chaque nuit."""
    collecte, chemin = telecharger(Source.SENAT_PROMULGUEES, url)
    if chemin is None:
        return collecte
    if deja_traite(collecte.source, collecte.nom_fichier, collecte.md5_calcule):
        return _finaliser(collecte, None, "fichier identique à une collecte déjà intégrée")
    try:
        bilan = enregistrer(collecte, objets_csv_senat(chemin))
        if bilan.nouveaux + bilan.modifies + bilan.inchanges == 0:
            # Colonne renommée, encodage changé… : sans ce contrôle, la collecte passerait « OK » et les
            # thèmes cesseraient d'être mis à jour sans alerte (revue n° 5, M2)
            raise ValueError("aucune loi lue dans le fichier (format modifié par le Sénat ?)")
        return _finaliser(collecte, bilan)
    except Exception as erreur:  # noqa: BLE001
        return _echec(collecte, erreur)


def _fiches_senateurs() -> dict[str, str]:
    """Adresses des fiches publiées par le Sénat ; une liste illisible n'empêche pas la collecte
    (noms affichés sans lien)."""
    fiches: dict[str, str] = {}
    for url in LISTES_SENATEURS:
        try:
            reponse = requests.get(url, headers=ENTETES, timeout=60)
            reponse.raise_for_status()
            fiches |= fiches_senateurs(reponse.text)
        except requests.RequestException as erreur:
            journal.warning("Liste des sénateurs illisible (%s) : %s", url, erreur)
    return fiches


def collecter_senateurs(url: str = SENAT_SENATEURS) -> Collecte:
    """Base des sénateurs (composition du Sénat) : retéléchargée chaque nuit, objets versionnés s'ils
    changent."""
    collecte, chemin = telecharger(Source.SENAT_SENATEURS, url)
    if chemin is None:
        return collecte
    if deja_traite(collecte.source, collecte.nom_fichier, collecte.md5_calcule):
        return _finaliser(collecte, None, "fichier identique à une collecte déjà intégrée")
    try:
        objets = list(objets_senateurs(chemin, _fiches_senateurs()))
        # Table renommée, format changé : sans ce contrôle, la composition cesserait d'être mise à jour sans
        # alerte (même garde que les thèmes, revue n° 5, M2)
        if (n := sum(cle.startswith("senateur-") for cle, _ in objets)) < 300:
            cause = "fichier publié vide" if n == 0 else "fichier incomplet ou format modifié"
            raise ValueError(
                f"{n} sénateurs lus dans la base, moins de 300 "
                f"({cause} ? archive de {collecte.taille} octets)"
            )
        return _finaliser(collecte, enregistrer(collecte, objets))
    except Exception as erreur:  # noqa: BLE001
        return _echec(collecte, erreur)


# Lignes attendues au moins dans chaque page (119 et 75 le 30/11/2026) : en dessous, le format a changé
MINIMUM_HISTORIQUE_49 = {"49-3": 100, "49-2": 60}


def collecter_historique_49() -> list[Collecte]:
    """Pages « … depuis 1958 » de l'Assemblée (49.3 et motions de censure ; docs/synthese/sources.md,
    fiche 5) : un objet brut par page, versionné quand elle change."""
    resultats = []
    for cle, url in PAGES_HISTORIQUE_49.items():
        collecte, chemin = telecharger(Source.AN_HISTORIQUE_49, url)
        resultats.append(collecte)
        if chemin is None:
            continue
        if deja_traite(collecte.source, collecte.nom_fichier, collecte.md5_calcule):
            _finaliser(collecte, None, "fichier identique à une collecte déjà intégrée")
            continue
        try:
            contenu = lignes_historique_49(chemin.read_text(encoding="utf-8"))
            if len(contenu["lignes"]) < MINIMUM_HISTORIQUE_49[cle]:
                n = len(contenu["lignes"])
                raise ValueError(f"{n} lignes lues dans la page {cle} (format modifié ?)")
            _finaliser(collecte, enregistrer(collecte, [(cle, contenu | {"url": url})]))
        except Exception as erreur:  # noqa: BLE001
            _echec(collecte, erreur)
    return resultats


def _plus_recent(a: str, b: str) -> str:
    """Adresse la plus récente de deux adresses d'une même table, d'après le dossier de dépôt
    « files/AAAA-MM » (à égalité, la seconde)."""

    def depot(c):
        m = re.search(r"/files/(\d{4}-\d{2})/", c)
        return m.group(1) if m else ""

    return b if depot(b) >= depot(a) else a


def collecter_tables_cc(adresses: list[str] | None, lecteur: site_cc.Lecteur) -> list[Collecte]:
    """Tables analytiques du Conseil (une par année) : seules les adresses jamais intégrées sont téléchargées,
    pour ne pas retélécharger 50 Mo chaque nuit. Un objet brut par année : `tables-AAAA`, texte du PDF.

    Adresses des tables : celles déjà connues (`site_cc.TABLES_CONNUES`), puis celles des pages « actualités »
    du plan du site, lues une fois chacune (`adresses` : None si le plan n'a pas pu être lu)."""
    tables = {a: site_cc.SITE_CC + c for a, c in site_cc.TABLES_CONNUES.items()}
    lues = site_cc.actualites_lues()
    resultats = []
    for page in [a for a in adresses or [] if site_cc.ACTUALITE_TABLES.search(a) and a not in lues]:
        collecte = Collecte.objects.create(
            source=Source.CC_TABLES, url=page, nom_fichier="actualite", statut=Collecte.Statut.OK
        )
        try:
            trouvees = site_cc.tables_des_actualites(lecteur.get(page), TABLES_CC_DEBUT)
            lues[page] = "tables : " + " ".join(f"{a}={c}" for a, c in sorted(trouvees.items()))
            resultats.append(_finaliser(collecte, None, lues[page]))
        except Exception as erreur:  # noqa: BLE001
            resultats.append(_echec(collecte, erreur))
    for message in lues.values():
        for annee, chemin in re.findall(r"(\d{4})=(\S+)", message):
            url = site_cc.SITE_CC + chemin
            tables[int(annee)] = _plus_recent(tables.get(int(annee), url), url)
    for annee, url in sorted(tables.items()):
        if Collecte.objects.filter(
            source=Source.CC_TABLES, url=url, statut=Collecte.Statut.OK, message__startswith="intégré"
        ).exists():
            continue
        collecte, chemin = telecharger(Source.CC_TABLES, url)
        if chemin is None:
            resultats.append(collecte)
            continue
        try:
            texte = texte_pdf(chemin)
            if "paragr." not in texte and "cons." not in texte:
                raise ValueError(f"table {annee} : aucune référence de décision lue (PDF illisible ?)")
            objet = (f"tables-{annee}", {"annee": annee, "url": url, "texte": texte})
            resultats.append(_finaliser(collecte, enregistrer(collecte, [objet])))
        except Exception as erreur:  # noqa: BLE001
            resultats.append(_echec(collecte, erreur))
    return resultats


def collecter_decisions_cc(adresses: list[str], lecteur: site_cc.Lecteur) -> Collecte:
    """Pages des décisions DC et QPC du plan du site absentes de la base (CONSTIT), lues une fois chacune et
    gardées comme brut (décision du porteur du 12/11/2026)."""
    from donnees.models import DecisionCC
    from donnees.site_cc import lire

    collecte = Collecte.objects.create(
        source=Source.CC_DECISIONS, url=site_cc.PLAN, nom_fichier="decisions", statut=Collecte.Statut.OK
    )
    try:
        plan = site_cc.decisions_du_plan(adresses)
        connues = site_cc.numeros_connus(DecisionCC.objects.values_list("numero", "nature"))
        if not connues:
            return _finaliser(collecte, None, "aucune décision en base : comparaison après la transformation")
        manquantes = [
            plan[k]
            for k in sorted(plan)
            if not site_cc.est_connue(k, connues) and not site_cc.deja_gardee(plan[k])
        ]
        objets, illisibles = [], []
        for url in manquantes[: site_cc.PAGES_DECISIONS_NUIT]:
            page = lecteur.get(url)
            if lire(page) is None:
                illisibles.append(url)  # page modifiée ou erreur : pas gardée, redemandée la nuit suivante
                continue
            objets.append((url, {"url": url, "html": page}))
        bilan = enregistrer(collecte, objets)
        note = (
            f"{bilan} ; {len(plan)} décisions DC et QPC au plan du site, "
            f"{len(manquantes)} absentes de la base, "
            f"{len(objets)} pages gardées ; {lecteur.requetes} requêtes au site"
        )
        if illisibles:
            collecte.statut = Collecte.Statut.ECHEC
            collecte.save(update_fields=["statut"])
            note += " ; pages illisibles : " + " ".join(illisibles)
        return _finaliser(collecte, None, note)
    except Exception as erreur:  # noqa: BLE001
        return _echec(collecte, erreur)


def collecter_membres_cc(adresses: list[str], lecteur: site_cc.Lecteur) -> Collecte:
    """Page « Les membres depuis 1959 », lue chaque nuit, et fiches des membres du plan du site, lues une fois
    chacune (étude des nominations du 05/12/2026)."""
    from donnees.nominations_conseil import lire_fiche, lire_liste

    collecte = Collecte.objects.create(
        source=Source.CC_MEMBRES, url=site_cc.LISTE_MEMBRES, nom_fichier="membres", statut=Collecte.Statut.OK
    )
    try:
        liste = lecteur.get(site_cc.LISTE_MEMBRES)
        if not lire_liste(liste):
            raise ValueError("page des membres sans membre (format modifié ?)")
        objets = [("liste", {"url": site_cc.LISTE_MEMBRES, "html": liste})]
        fiches = [
            a for a in site_cc.fiches_du_plan(adresses) if not site_cc.deja_gardee(a, Source.CC_MEMBRES)
        ]
        illisibles = []
        for url in fiches[: site_cc.FICHES_MEMBRES_NUIT]:
            page = lecteur.get(url)
            if not lire_fiche(page):
                illisibles.append(url)  # gardée quand même : certaines fiches n'ont pas de parcours
            objets.append((url, {"url": url, "html": page}))
        bilan = enregistrer(collecte, objets)
        note = f"{bilan} ; {len(fiches)} fiches nouvelles, {lecteur.requetes} requêtes au site"
        if illisibles:
            note += " ; fiches sans rubrique : " + " ".join(illisibles)
        return _finaliser(collecte, None, note)
    except Exception as erreur:  # noqa: BLE001
        return _echec(collecte, erreur)


def collecter_site_cc(source: str | None = None, lecteur: site_cc.Lecteur | None = None) -> list[Collecte]:
    """Plan du site du Conseil, lu une fois pour les tables et les décisions (`collecte/site_cc.py`)."""
    lecteur = lecteur or site_cc.Lecteur()
    resultats = []
    try:
        adresses = site_cc.plan_du_site(lecteur)
    except Exception as erreur:  # noqa: BLE001
        adresses = None
        plan = Collecte.objects.create(
            source=Source.CC_DECISIONS,
            url=site_cc.PLAN,
            nom_fichier="plan-du-site",
            statut=Collecte.Statut.OK,
        )
        resultats.append(_echec(plan, erreur))
    if source in (None, Source.CC_TABLES):
        resultats += collecter_tables_cc(adresses, lecteur)
    if source in (None, Source.CC_DECISIONS) and adresses is not None:
        resultats.append(collecter_decisions_cc(adresses, lecteur))
    if source in (None, Source.CC_MEMBRES) and adresses is not None:
        resultats.append(collecter_membres_cc(adresses, lecteur))
    return resultats


# Textes lus au plus par nuit (290 dossiers de révision de la 14e à la 17e législature le 11/12/2026 : la
# première collecte s'étale sur trois nuits, puis quelques textes par mois)
TEXTES_REVISION_NUIT = 100


def textes_revision_a_lire() -> list[tuple[str, str, str]]:
    """(identifiant du texte, adresse de sa page, uid du dossier) des premiers textes des dossiers de
    révision de la Constitution (procédure 7) qui ne sont pas encore gardés ; lus dans le brut courant des
    dossiers de l'Assemblée, collecté juste avant (nouveau dépôt visible le lendemain)."""
    from donnees import revisions

    gardes = set(
        EnregistrementBrut.objects.filter(source=Source.TEXTES_REVISION).values_list(
            "identifiant_source", flat=True
        )
    )
    dossiers = EnregistrementBrut.objects.filter(
        source=Source.AN_DOSSIERS,
        est_courant=True,
        contenu__dossierParlementaire__procedureParlementaire__code=revisions.PROCEDURE_REVISION,
    )
    a_lire = {}
    for brut in dossiers.iterator(chunk_size=500):
        dp = brut.contenu["dossierParlementaire"]
        texte = revisions.texte_initial(dp)
        if texte and texte[0] not in gardes:
            a_lire[texte[0]] = (texte[0], texte[1], dp["uid"])
    return sorted(a_lire.values())


def collecter_textes_revision(lecteur: site_cc.Lecteur | None = None) -> Collecte | None:
    """Premier texte de chaque dossier de révision de la Constitution, lu une fois sur le site de l'Assemblée
    ou du Sénat (articles de la Constitution visés, donnees/revisions.py). Une page absente (404 : texte
    jamais mis en ligne, 5 cas le 11/12/2026) est notée et redemandée la nuit suivante, sans échec. Échec si
    une page reçue n'a pas d'intitulé de proposition ou de projet de loi (site modifié), ou si aucune page
    n'a pu être lue pour une autre raison (site indisponible). Aucune collecte enregistrée s'il n'y a rien à
    lire."""
    from donnees import revisions

    a_lire = textes_revision_a_lire()
    if not a_lire:
        return None
    lecteur = lecteur or site_cc.Lecteur()
    collecte = Collecte.objects.create(
        source=Source.TEXTES_REVISION,
        url=SOURCES_SANS_FICHIER[Source.TEXTES_REVISION],
        nom_fichier="textes",
        statut=Collecte.Statut.OK,
    )
    try:
        objets, absents, sans_intitule, erreurs = [], [], [], []
        for texte, url, dossier in a_lire[:TEXTES_REVISION_NUIT]:
            try:
                contenu = revisions.texte_page(lecteur.get(url))
            except requests.RequestException as erreur:
                code = getattr(getattr(erreur, "response", None), "status_code", None)
                (absents if code == 404 else erreurs).append(
                    f"{url} ({erreur.__class__.__name__} {code or ''})"
                )
                continue
            if not revisions.INTITULE_LARGE.search(contenu):
                sans_intitule.append(url)
                continue
            objets.append((texte, {"url": url, "dossier": dossier, "texte": contenu}))
        bilan = enregistrer(collecte, objets)
        note = f"{bilan} ; {len(a_lire)} textes à lire, {lecteur.requetes} requêtes"
        for libelle, liste in (
            ("pages sans intitulé", sans_intitule),
            ("erreurs", erreurs),
            ("pages absentes (404)", absents),
        ):
            if liste:
                note += f" ; {libelle} : " + " ".join(liste)
        if sans_intitule or (erreurs and not objets):
            collecte.statut = Collecte.Statut.ECHEC
            collecte.save(update_fields=["statut"])
        return _finaliser(collecte, None, note)
    except Exception as erreur:  # noqa: BLE001
        return _echec(collecte, erreur)


def collecter(source: str | None = None) -> list[Collecte]:
    fichiers = [f for f in FICHIERS_AN if source in (None, f.source)]
    resultats = [collecter_fichier_an(f) for f in fichiers]
    # MD5 publié discordant (l'AN met parfois en ligne un fichier avant son empreinte) ou connexion coupée
    # pendant le téléchargement (29/12/2026, revue n° 54, F2). Une seule nouvelle tentative, après un délai ;
    # verifier_collecte ne retient que la dernière collecte de chaque fichier.
    a_refaire = [
        f
        for f, c in zip(fichiers, resultats, strict=True)
        if c.statut == Collecte.Statut.MD5_DISCORDANT or getattr(c, "coupee", False)
    ]
    if a_refaire:
        delai = settings.COLLECTE_DELAI_NOUVELLE_TENTATIVE
        journal.warning(
            "MD5 discordant ou connexion coupée pour %s : nouvelle tentative dans %s s",
            ", ".join(f.nom_fichier for f in a_refaire),
            delai,
        )
        time.sleep(delai)
        resultats += [collecter_fichier_an(f) for f in a_refaire]
    for fonds in FONDS_DILA:
        if fonds not in FILTRES_JORF and source in (None, fonds):
            resultats += collecter_fonds_dila(fonds)
    if jorf := [s for s in FONDS_DILA if s in FILTRES_JORF and source in (None, s)]:
        resultats += collecter_fonds_jorf(jorf)
    if source in (None, Source.CE_DECISIONS):
        resultats += collecter_decisions_ce()
    if source in (None, Source.SENAT_PROMULGUEES):
        resultats += [collecter_themes_senat(url) for url in FICHIERS_SENAT]
    if source in (None, Source.SENAT_SENATEURS):
        resultats += [collecter_senateurs(url) for url in BASES_SENATEURS]
    if source in (None, Source.AN_HISTORIQUE_49):
        resultats += collecter_historique_49()
    if source in (None, Source.TEXTES_REVISION) and (textes := collecter_textes_revision()) is not None:
        resultats.append(textes)
    if source in (None, Source.CC_TABLES, Source.CC_DECISIONS, Source.CC_MEMBRES):
        resultats += collecter_site_cc(source)
    if source in (None, Source.LEGIFRANCE):
        resultats += collecter_legifrance()
    if source in (None, Source.CEDH_ARRETS, Source.CEDH_EXECUTION):
        resultats += collecter_cedh()
    return resultats


def articles_a_rattacher() -> list[dict]:
    """Articles de code censurés en QPC dont la décision ne cite pas la loi (transformation précédente) : ceux
    dont l'historique est demandé à Légifrance. Les articles de loi (sans code) ne sont pas cherchés
    (`docs/sources/qpc_loi_origine.md`, § 5)."""
    from donnees.models import DecisionCC, DispositionCensuree

    res = {}
    lignes = DispositionCensuree.objects.filter(
        mode_rattachement=DispositionCensuree.Rattachement.NON_RATTACHE,
        au_dispositif=True,
        censure__decision__nature=DecisionCC.Nature.QPC,
    ).select_related("censure__decision")
    for ligne in lignes.order_by("censure__decision__date", "id"):
        numero, _, code = ligne.article.removeprefix("article ").partition(" du ")
        if not code:
            continue
        d = ligne.censure.decision
        res.setdefault(
            (d.numero, code, numero),
            {
                "decision": d.numero,
                "code": code,
                "numero": numero,
                "mots": [m for m in ligne.mots.split(" | ") if m],
                "date_decision": d.date.isoformat(),
                "date_saisine": d.date_saisine.isoformat() if d.date_saisine else None,
            },
        )
    return list(res.values())


def collecter_legifrance(**options_api) -> list[Collecte]:
    """Historique des articles à rattacher (API Légifrance) : chaque réponse est gardée comme brut, et lue
    par la transformation suivante. Interruption (429 ou erreur serveur deux fois) : reprise la nuit suivante,
    alerte seulement si la précédente avait aussi été interrompue (`legifrance_api.md`, § 4). Budget de la
    nuit atteint : suite la nuit suivante, sans alerte. Plafond de sûreté ou jeton refusé : alerte."""
    from donnees import legifrance as historique

    from . import legifrance

    collecte = Collecte.objects.create(
        source=Source.LEGIFRANCE, url=legifrance.BASE, nom_fichier="api-legifrance", statut=Collecte.Statut.OK
    )
    if legifrance.identifiants() is None:
        return [_finaliser(collecte, None, "identifiants PISTE absents : aucune requête")]
    articles = articles_a_rattacher()
    api = legifrance.Api(collecte, **options_api)
    resolus = 0
    try:
        table = historique.codes(api)
        for a in articles:
            trouve = historique.trouver_code(table, a["code"])
            if trouve:
                r = historique.remonter(
                    api, trouve[0], a["numero"], a["mots"], a["date_decision"], a["date_saisine"]
                )
                resolus += r["etape"] == "résolu"
        note = f"terminé : {len(articles)} articles, {resolus} résolus"
    except legifrance.Arret as arret:
        note = f"interrompu ({arret.nature}) : {arret}"
        if arret.nature == "budget":
            note = f"à suivre : {arret}"
        elif arret.nature != "indisponible" or _interruption_precedente(collecte):
            collecte.statut = Collecte.Statut.ECHEC
            collecte.save(update_fields=["statut"])
    except Exception as erreur:  # noqa: BLE001
        return [_echec(collecte, erreur)]
    detail = ", ".join(f"{k} {v}" for k, v in sorted(api.requetes.items()))
    return [_finaliser(collecte, None, f"{note} ; {api.requetes.total()} requêtes ({detail or 'aucune'})")]


def _interruption_precedente(collecte: Collecte) -> bool:
    precedente = (
        Collecte.objects.filter(source=Source.LEGIFRANCE, nom_fichier=collecte.nom_fichier)
        .exclude(pk=collecte.pk)
        .order_by("-date_collecte")
        .first()
    )
    return precedente is not None and precedente.message.startswith("interrompu (indisponible)")


class _BudgetAtteint(Exception):
    """Plus de requête permise cette nuit (`hudoc.DOCUMENTS_NUIT`) : suite la nuit suivante."""


def _cedh_entrees_connues() -> list[dict]:
    """Entrées des flux RSS déjà gardés (flux des 30 jours et listes annuelles)."""
    entrees = []
    for contenu in EnregistrementBrut.objects.filter(
        source=Source.CEDH_ARRETS, est_courant=True, identifiant_source__regex=r"^(flux|liste-\d{4})$"
    ).values_list("contenu", flat=True):
        entrees += contenu.get("entrees", [])
    return entrees


def _cedh_execs_a_lire(maintenant) -> list[tuple[str, str, str]]:
    """(numéro de requête, identifiant de l'arrêt, date) des arrêts de violation gardés dont l'exécution n'a
    pas encore été cherchée, ou cherchée sans résultat il y a plus de `RELECTURE_EXEC_JOURS` jours ; du plus
    récent au plus ancien."""
    from . import hudoc

    cherches = {}
    for ident, contenu, quand in EnregistrementBrut.objects.filter(
        source=Source.CEDH_EXECUTION, est_courant=True
    ).values_list("identifiant_source", "contenu", "derniere_collecte__date_collecte"):
        cherches[ident] = (
            bool(contenu.get("resultats")) or (maintenant - quand).days < hudoc.RELECTURE_EXEC_JOURS
        )
    res = []
    for ident, contenu in EnregistrementBrut.objects.filter(
        source=Source.CEDH_ARRETS, est_courant=True, identifiant_source__startswith="001-"
    ).values_list("identifiant_source", "contenu"):
        colonnes = contenu.get("colonnes") or {}
        requetes = [r.strip() for r in (colonnes.get("appno") or "").split(";") if r.strip()]
        if not requetes or not hudoc.violations(colonnes) or cherches.get(f"requete:{requetes[0]}"):
            continue
        res.append((requetes[0], ident, (contenu.get("flux") or {}).get("date", "")))
    return sorted(res, key=lambda r: (r[2], r[1]), reverse=True)


def _cedh_statut(collecte: Collecte, erreur: Exception | None, lus: int, note: str) -> Collecte:
    """Échec si le format a changé, si la source nous refuse (403, 429) ou si rien n'a pu être lu ; sinon une
    interruption est seulement notée (reprise la nuit suivante)."""
    if erreur is not None:
        code = getattr(getattr(erreur, "response", None), "status_code", None)
        note += f" ; interrompu : {type(erreur).__name__} {code or ''} {erreur}"[:1500]
        if not isinstance(erreur, requests.RequestException) or code in (403, 429) or not lus:
            collecte.statut = Collecte.Statut.ECHEC
            collecte.save(update_fields=["statut"])
    return _finaliser(collecte, None, note)


def collecter_cedh(lecteur: site_cc.Lecteur | None = None, budget: int | None = None, maintenant=None):
    """Arrêts de la Cour contre la France et leur exécution, dans la limite de `budget` requêtes par nuit
    (règles en tête de `collecte/hudoc.py`). Ordre : flux des 30 derniers jours ; fiches des arrêts listés et
    pas encore lus, du plus récent au plus ancien ; quand il n'en reste plus, flux de l'année suivante (vers
    2010) ; enfin, exécution des arrêts de violation."""
    from django.utils import timezone

    from . import hudoc

    lecteur = lecteur or site_cc.Lecteur(entetes=hudoc.ENTETES)
    budget = hudoc.DOCUMENTS_NUIT if budget is None else budget
    maintenant = maintenant or timezone.now()
    aujourdhui = timezone.localdate(maintenant)

    def lire(url: str) -> str:
        if lecteur.requetes >= budget:
            raise _BudgetAtteint
        return lecteur.get(url)

    arrets = Collecte.objects.create(
        source=Source.CEDH_ARRETS,
        url=SOURCES_SANS_FICHIER[Source.CEDH_ARRETS],
        nom_fichier="hudoc",
        statut=Collecte.Statut.OK,
    )
    objets, erreur, absentes, listes = [], None, [], []
    gardes = set(
        EnregistrementBrut.objects.filter(source=Source.CEDH_ARRETS, identifiant_source__startswith="001-")
        .values_list("identifiant_source", flat=True)
        .distinct()
    )
    annees_lues = {
        int(i.removeprefix("liste-"))
        for i in EnregistrementBrut.objects.filter(
            source=Source.CEDH_ARRETS, identifiant_source__startswith="liste-"
        ).values_list("identifiant_source", flat=True)
    }
    entrees = _cedh_entrees_connues()
    annees = [a for a in range(aujourdhui.year, hudoc.DEBUT - 1, -1) if a not in annees_lues]
    try:
        debut = aujourdhui - dt.timedelta(days=hudoc.FLUX_JOURS)
        url = hudoc.adresse_flux(debut, aujourdhui)
        flux = hudoc.lire_flux(lire(url))
        objets.append(("flux", {"url": url, "debut": str(debut), "fin": str(aujourdhui), "entrees": flux}))
        entrees += flux
        while True:
            a_lire = [e for e in hudoc.arrets_distincts(entrees) if e["itemid"] not in gardes]
            if a_lire:
                e = a_lire[0]
                url = hudoc.adresse_fiche(e["itemid"])
                lignes = hudoc.lire_reponse(lire(url))
                contenu = {"url": url, "lien": hudoc.lien_public(e["itemid"]), "flux": e}
                if len(lignes) == 1 and lignes[0].get("itemid") == e["itemid"]:
                    contenu["colonnes"] = lignes[0]
                else:  # gardée comme absente : pas redemandée chaque nuit
                    contenu["absente"] = True
                    absentes.append(e["itemid"])
                objets.append((e["itemid"], contenu))
                gardes.add(e["itemid"])
            elif annees:
                annee = annees.pop(0)
                url = hudoc.adresse_flux(dt.date(annee, 1, 1), dt.date(annee, 12, 31))
                liste = hudoc.lire_flux(lire(url))
                objets.append((f"liste-{annee}", {"url": url, "annee": annee, "entrees": liste}))
                listes.append(f"{annee} : {len(hudoc.arrets_distincts(liste))} arrêts ({len(liste)} entrées)")
                entrees += liste
            else:
                break
    except _BudgetAtteint:
        pass
    except Exception as exc:  # noqa: BLE001 — une erreur arrête les requêtes de la nuit, sans nouvelle tentative
        erreur = exc
    bilan = enregistrer(arrets, objets)
    reste = len([e for e in hudoc.arrets_distincts(entrees) if e["itemid"] not in gardes])
    note = (
        f"{bilan} ; {lecteur.requetes} requêtes ; fiches restant à lire : {reste} ; "
        f"années restant à lister : {len(annees)}"
    )
    if listes:
        note += " ; listes lues : " + ", ".join(listes)
    if absentes:
        note += " ; fiches introuvables : " + " ".join(absentes)
    resultats = [_cedh_statut(arrets, erreur, len(objets), note)]
    if erreur is not None or lecteur.requetes >= budget:
        return resultats

    a_lire = _cedh_execs_a_lire(maintenant)
    if not a_lire:
        return resultats
    execution = Collecte.objects.create(
        source=Source.CEDH_EXECUTION,
        url=SOURCES_SANS_FICHIER[Source.CEDH_EXECUTION],
        nom_fichier="hudoc-exec",
        statut=Collecte.Statut.OK,
    )
    objets, erreur, avant = [], None, lecteur.requetes
    try:
        for requete, arret, _date in a_lire:
            url = hudoc.adresse_exec(requete)
            lignes = hudoc.lire_reponse(lire(url))
            fiches = hudoc.fiches_affaire(lignes)  # documents du Comité écartés
            contenu = {
                "url": url,
                "requete": requete,
                "arret": arret,
                "resultats": fiches,
                "trouves": len(lignes),
            }
            objets.append((f"requete:{requete}", contenu))
    except _BudgetAtteint:
        pass
    except Exception as exc:  # noqa: BLE001
        erreur = exc
    bilan = enregistrer(execution, objets)
    note = f"{bilan} ; {lecteur.requetes - avant} requêtes ; arrêts à chercher : {len(a_lire) - len(objets)}"
    resultats.append(_cedh_statut(execution, erreur, len(objets), note))
    return resultats
