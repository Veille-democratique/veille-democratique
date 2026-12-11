"""Lecture des objets contenus dans les archives sources.

Chaque objet est renvoyé sous la forme (identifiant_source, contenu JSON).
- AN (zip de fichiers JSON) : identifiant = « L<législature de l'archive>/<uid> » pour les
  dossiers et scrutins (une même fiche peut figurer dans plusieurs archives), « <uid> » pour AMO30.
  Les votes nominatifs des scrutins sont retirés (décision du 01/11/2026).
- DILA (tar.gz de fichiers XML) : identifiant = nom du fichier sans extension
  (ex. CONSTEXT000039795179) ; le XML est conservé tel quel dans {"xml": ...}.
"""

import html
import json
import re
import tarfile
import zipfile
from collections.abc import Iterator
from pathlib import Path


def retirer_votes_nominatifs(scrutin: dict) -> dict:
    groupes = (
        scrutin.get("scrutin", {})
        .get("ventilationVotes", {})
        .get("organe", {})
        .get("groupes", {})
        .get("groupe", [])
    )
    for groupe in groupes if isinstance(groupes, list) else [groupes]:
        if isinstance(groupe, dict):
            groupe.get("vote", {}).pop("decompteNominatif", None)
    return scrutin


def objets_archive_an(
    chemin: Path, legislature: int | None, scrutins: bool = False
) -> Iterator[tuple[str, dict]]:
    prefixe = f"L{legislature}/" if legislature else ""
    with zipfile.ZipFile(chemin) as archive:
        for nom in archive.namelist():
            if not nom.endswith(".json"):
                continue
            contenu = json.loads(archive.read(nom))
            if scrutins:
                contenu = retirer_votes_nominatifs(contenu)
            yield prefixe + Path(nom).stem, contenu


def objets_archive_dila(chemin: Path) -> Iterator[tuple[str, dict]]:
    with tarfile.open(chemin, "r:gz") as archive:
        for membre in archive:
            if membre.isfile() and membre.name.endswith(".xml"):
                fichier = archive.extractfile(membre)
                if fichier is not None:
                    yield Path(membre.name).stem, {"xml": fichier.read().decode("utf-8")}


def objets_csv_senat(chemin: Path) -> Iterator[tuple[str, dict]]:
    """promulguees.csv du Sénat (ISO-8859-1, séparateur « ; ») : une ligne par loi, repérée par son numéro."""
    import csv

    with open(chemin, encoding="latin-1", newline="") as f:
        for ligne in csv.DictReader(f, delimiter=";"):
            numero = (ligne.get("Numéro de la loi") or "").strip()
            if numero:
                yield numero, {k.strip(): (v or "").strip() for k, v in ligne.items() if k}


# Composition du Sénat : appartenances à garder (période des débats lus, depuis le 01/01/2010 ; avant le
# 06/12/2026 : depuis le début de la 15e législature)
SENAT_DEPUIS = "2010-01-01"


def _tables_dump(chemin: Path, noms: set[str]) -> dict[str, list[dict]]:
    """Lignes des tables `noms` d'un dump PostgreSQL (blocs COPY … FROM stdin), en dictionnaires ;
    \\N vaut None."""
    import io
    import zipfile

    tables: dict[str, list[dict]] = {n: [] for n in noms}
    with zipfile.ZipFile(chemin) as z, z.open(z.namelist()[0]) as f:
        colonnes, table = None, None
        for ligne in io.TextIOWrapper(f, encoding="utf-8"):
            if table is None:
                if ligne.startswith("COPY ") and (nom := ligne.split()[1]) in noms:
                    table, colonnes = nom, ligne[ligne.index("(") + 1 : ligne.index(")")].split(", ")
                continue
            if ligne.startswith("\\."):
                table = None
                continue
            valeurs = [None if v == "\\N" else v for v in ligne.rstrip("\n").split("\t")]
            tables[table].append(dict(zip(colonnes, valeurs, strict=True)))
    return tables


FICHE_SENATEUR = re.compile(r'href="(/senateur/[a-z0-9_-]+?(\d{5}[a-z])\.html)"')


def fiches_senateurs(html: str) -> dict[str, str]:
    """{matricule : adresse de la fiche} lus dans une liste des sénateurs de senat.fr (liens finissant par le
    matricule en minuscules, ex. /senateur/larcher_gerard86034e.html)."""
    return {m.upper(): f"https://www.senat.fr{chemin}" for chemin, m in FICHE_SENATEUR.findall(html)}


def objets_senateurs(chemin: Path, fiches: dict[str, str] | None = None) -> Iterator[tuple[str, dict]]:
    """Base des sénateurs (export_sens.zip) : un objet par groupe politique (libellés datés) et un par
    sénateur ayant appartenu à un groupe depuis le 21/06/2017 (identité et appartenances datées). Ni adresse,
    ni date de naissance, ni courriel : seuls les champs affichés sont gardés."""
    t = _tables_dump(chemin, {"sen", "grppol", "libgrppol", "memgrppol", "elusen"})
    jour = lambda v: v[:10] if v else None  # noqa: E731
    libelles: dict[str, list[dict]] = {}
    for x in t["libgrppol"]:
        libelles.setdefault(x["grppolcod"], []).append(
            {
                "debut": jour(x["libgrppoldatdeb"]),
                "fin": jour(x["libgrppoldatfin"]),
                "abrege": x["evelic"] or "",
                "libelle": x["evelil"] or x["evelib"] or "",
            }
        )
    for g in t["grppol"]:
        yield (
            f"groupe-{g['grppolcod']}",
            {
                "code": g["grppolcod"],
                "abrege": g["grppolliccou"] or "",
                "libelle": g["grppollilcou"] or "",
                "debut": jour(g["grppoldatcre"]),
                "fin": jour(g["grppoldatfin"]),
                "libelles": sorted(libelles.get(g["grppolcod"], []), key=lambda x: x["debut"] or ""),
            },
        )
    appartenances: dict[str, list[dict]] = {}
    for m in t["memgrppol"]:
        if m["memgrppoldatfin"] and m["memgrppoldatfin"][:10] < SENAT_DEPUIS:
            continue
        appartenances.setdefault(m["senmat"], []).append(
            {
                "id": m["memgrppolid"],
                "groupe": m["grppolcod"],
                "type": m["typapppolcod"],
                "debut": jour(m["memgrppoldatdeb"]),
                "fin": jour(m["memgrppoldatfin"]),
            }
        )
    # Mandats de sénateur : une appartenance à un groupe peut survivre à la fin du mandat (ministre remplacé,
    # démission) ; seules les appartenances pendant un mandat sont comptées (transformation)
    mandats: dict[str, list[dict]] = {}
    for e in t["elusen"]:
        if not (e["eludatfin"] and e["eludatfin"][:10] < SENAT_DEPUIS):
            mandats.setdefault(e["senmat"], []).append(
                {"debut": jour(e["eludatdeb"]), "fin": jour(e["eludatfin"])}
            )
    for s in t["sen"]:
        if s["senmat"] in appartenances:
            yield (
                f"senateur-{s['senmat']}",
                {
                    "matricule": s["senmat"],
                    "civilite": s["quacod"] or "",
                    "prenom": s["senprenomuse"] or "",
                    "nom": s["sennomuse"] or "",
                    "nom_tri": s["sennomusecap"] or "",
                    "url": (fiches or {}).get(s["senmat"], ""),
                    "appartenances": sorted(
                        appartenances[s["senmat"]], key=lambda x: (x["debut"] or "", x["id"])
                    ),
                    "mandats": sorted(mandats.get(s["senmat"], []), key=lambda x: x["debut"] or ""),
                },
            )


def texte_pdf(chemin: Path) -> str:
    """Texte d'un PDF par `pdftotext -layout` (poppler-utils), comme dans explorations/tables_cc.py :
    la mise en page (retraits, numéros de rubrique) porte le plan de classement."""
    import shutil
    import subprocess

    if shutil.which("pdftotext") is None:
        raise RuntimeError("pdftotext absent : installer le paquet poppler-utils (docs/exploitation.md)")
    return subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(chemin), "-"],
        capture_output=True,
        check=True,
        timeout=600,
    ).stdout.decode("utf-8", errors="replace")


# ---------- Dissolutions administratives (phase D, docs/synthese/sources.md, fiche 1) ----------
# Filtres larges à la collecte : seuls les décrets « portant dissolution » du Journal officiel et leurs
# articles,
# et les décisions du Conseil d'État qui parlent de dissolution en citant l'article L. 212-1 du code de la
# sécurité intérieure, sont gardés ; le classement (fondement, rattachement) se fait à la transformation
# (donnees/dissolutions.py), pour rester reproductible depuis le brut.

_VERSION_JORF = re.compile(r"texte/version/.*(JORFTEXT\d+)\.xml$")
_ARTICLE_JORF = re.compile(r"/article/.*(JORFARTI\d+)\.xml$")
_DISSOLUTION = re.compile(r"portant\s+dissolution", re.IGNORECASE)


def objets_jorf_dissolutions(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF (tar.gz de la DILA), lu en flux : versions des décrets dont le titre contient « portant
    dissolution », et articles de ces décrets (le titre et la nature du texte figurent dans chaque
    article)."""
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # tarfile en flux garde chaque fiche lue (oom-kill du 29/11)
            if not membre.isfile():
                continue
            texte, article = _VERSION_JORF.search(membre.name), _ARTICLE_JORF.search(membre.name)
            if not (texte or article):
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if texte:
                titre = re.search(r"<TITREFULL>([^<]*)", xml)
                if "<NATURE>DECRET</NATURE>" in xml and titre and _DISSOLUTION.search(titre.group(1)):
                    yield texte.group(1), {"xml": xml}
            else:
                contexte = re.search(r'<TEXTE [^>]*nature="DECRET"[^>]*>\s*<TITRE_TXT[^>]*>([^<]*)', xml)
                if contexte and _DISSOLUTION.search(contexte.group(1)):
                    yield article.group(1), {"xml": xml}


# ---------- Ordonnances de l'article 38 (phase D, docs/synthese/sources.md, fiche 2) ----------
# Filtre large : toutes les versions de textes de nature ORDONNANCE, et les articles de loi qui parlent de
# ratifier une ordonnance ou habilitent le Gouvernement à en prendre ; fondement (article 38 ou 74-1) et
# ratifications lus à la transformation (donnees/ordonnances.py). Volume mesuré sur le stock du 08/11/2026 :
# 3 343 ordonnances et 1 441 articles, 40 Mo de XML.

_HABILITATION = re.compile(r"(?:prendre|légiférer)\s*,?\s+par\s+(?:voie\s+d.)?ordonnances?", re.IGNORECASE)


def article_loi_ordonnances(xml: str) -> bool:
    """Article d'une loi qui parle de ratifier une ordonnance, ou qui habilite le Gouvernement à en
    prendre."""
    if 'nature="LOI"' not in xml:
        return False
    return ("ratifi" in xml and "rdonnance" in xml) or bool(_HABILITATION.search(xml))


def objets_jorf_ordonnances(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF lu en flux (comme objets_jorf_dissolutions) : versions des ordonnances et articles de loi
    retenus par article_loi_ordonnances."""
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile():
                continue
            texte, article = _VERSION_JORF.search(membre.name), _ARTICLE_JORF.search(membre.name)
            if not (texte or article):
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if texte and "<NATURE>ORDONNANCE</NATURE>" in xml:
                yield texte.group(1), {"xml": xml}
            elif article and article_loi_ordonnances(xml):
                yield article.group(1), {"xml": xml}


# ---------- Régimes d'exception (phase D, docs/synthese/sources.md, fiche 3) ----------
# Filtre large : articles de loi ou de décret qui parlent de l'état d'urgence et disent qu'il est déclaré,
# prorogé ou qu'il y est mis fin ; les actes et leurs dates sont lus à la transformation (donnees/regimes.py).

_ETAT_URGENCE = re.compile(r"état\s+d['’]urgence", re.IGNORECASE)
# « la date : « 16 février 2021 » est remplacée par la date : « 1er juin 2021 » » : prorogation écrite
# comme une modification de la loi qui prorogeait (loi n° 2021-160, 30/11/2026)
_ACTE_REGIME = re.compile(
    r"\best\s+(?:déclaré|prorogé)\b|\bmis\s+fin\b|\best\s+remplacée\s+par\s+la\s+date\b", re.IGNORECASE
)


def article_regime(xml: str) -> bool:
    """Article d'une loi ou d'un décret qui déclare, proroge ou fait cesser un état d'urgence."""
    if 'nature="LOI"' not in xml and 'nature="DECRET"' not in xml:
        return False
    return bool(_ETAT_URGENCE.search(xml) and _ACTE_REGIME.search(xml))


def objets_jorf_regimes(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF lu en flux (comme objets_jorf_dissolutions) : articles retenus par article_regime."""
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile():
                continue
            article = _ARTICLE_JORF.search(membre.name)
            if not article:
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if article_regime(xml):
                yield article.group(1), {"xml": xml}


def objets_jorf_actes(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF lu en flux (comme objets_jorf_dissolutions), registre des actes structurants (étude du
    05/12/2026) : versions des lois constitutionnelles et organiques depuis 1990, et articles de loi ou
    d'ordonnance qui modifient un texte de la liste (donnees/actes.py, critère strict). Volume mesuré sur le
    stock du 08/11/2026 : 449 textes."""
    from donnees import actes  # fonctions pures, sans modèle

    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile():
                continue
            texte, article = _VERSION_JORF.search(membre.name), _ARTICLE_JORF.search(membre.name)
            if not (texte or article):
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if texte and actes.garder_version(xml):
                yield texte.group(1), {"xml": xml}
            elif article and actes.garder_article(xml):
                yield article.group(1), {"xml": xml}


def objets_jorf_titres(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF lu en flux (comme objets_jorf_dissolutions) : versions des textes publiés depuis 1990 dont
    le titre porte un mot du registre des listes (donnees/titres_jo.py ; étude du 06/12/2026 : 822 textes
    sur le stock du 08/11/2026). Le registre est lu à chaque collecte : un mot inscrit plus tard n'est cherché
    que dans les archives collectées après son inscription, sauf relecture du stock."""
    from django.conf import settings

    from donnees import titres_jo  # fonctions pures, sans modèle

    liste_motifs = titres_jo.motifs(Path(settings.RACINE_DEPOT) / "docs/jalon3/registre.json")
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile():
                continue
            texte = _VERSION_JORF.search(membre.name)
            if not texte:
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if titres_jo.garder_version(xml, liste_motifs):
                yield texte.group(1), {"xml": xml}


def objets_jorf_revisions(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JORF lu en flux (comme objets_jorf_dissolutions) : versions des décrets qui soumettent un texte
    au référendum ou au Parlement réuni en Congrès, ou qui abrogent un tel décret (donnees/revisions.py ;
    étude du 11/12/2026 : 25 décrets sur le stock du 08/11/2026, rectificatifs exclus)."""
    from donnees import revisions  # fonctions pures, sans modèle

    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile():
                continue
            texte = _VERSION_JORF.search(membre.name)
            if not texte:
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if revisions.garder_decret(xml):
                yield texte.group(1), {"xml": xml}


def objets_jade_dissolutions(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Fonds JADE (tar.gz de la DILA), lu en flux : décisions du Conseil d'État qui parlent de dissolution et
    citent l'article L. 212-1 (identifiant CETATEXT…, adresse Légifrance des recours)."""
    with tarfile.open(chemin, "r|gz") as archive:
        for membre in archive:
            archive.members = []  # voir objets_jorf_dissolutions
            if not membre.isfile() or "CETATEXT" not in membre.name:
                continue
            fichier = archive.extractfile(membre)
            if fichier is None:
                continue
            xml = fichier.read().decode("utf-8", "replace")
            if (
                "<JURIDICTION>Conseil d'État</JURIDICTION>" in xml
                and "dissolution" in xml
                and re.search(r"L\.?\s*212-1\b", xml)
            ):
                yield Path(membre.name).stem, {"xml": xml}


def objets_ce_dissolutions(chemin: Path) -> Iterator[tuple[str, dict]]:
    """Archive mensuelle des décisions du Conseil d'État (zip de XML, opendata.justice-administrative.fr) :
    décisions qui parlent de dissolution et citent l'article L. 212-1 ; identifiant = nom du fichier
    (ex. DCE_476384_20231109)."""
    with zipfile.ZipFile(chemin) as archive:
        for nom in archive.namelist():
            if not nom.endswith(".xml"):
                continue
            xml = archive.read(nom).decode("utf-8", "replace")
            if "dissolution" in xml and re.search(r"L\.?\s*212-1\b", xml):
                yield Path(nom).stem, {"xml": xml}


_ROMAIN = {"I": 1, "V": 5, "X": 10}
_TITRE_LEGISLATURE = re.compile(
    r"([XVI]+)\s*(?:è|&egrave;|é|&eacute;)(?:me|re)\s+l(?:é|&eacute;)gislature([\s\S]*?)</table>"
)
_MISE_A_JOUR = re.compile(r"Mise\s+(?:à|&agrave;)\s+jour\s*:\s*([\d/]+)")


def _romain(s: str) -> int:
    valeurs = [_ROMAIN[c] for c in s]
    return sum(-v if i + 1 < len(valeurs) and valeurs[i + 1] > v else v for i, v in enumerate(valeurs))


def _cellules(tr: str) -> list[list[str]]:
    """Cellules d'une ligne de tableau ; chaque cellule est une liste de valeurs (les motions d'un même
    engagement sont écrites l'une sous l'autre, séparées par <br> ou par des paragraphes)."""
    res = []
    for td in re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr):
        morceaux = re.split(r"<br\s*/?>|</p>\s*<p[^>]*>", td)
        valeurs = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", m)).split()) for m in morceaux]
        res.append([v for v in valeurs if v])
    return res


def lignes_historique_49(page: str) -> dict:
    """Page « … depuis 1958 » de l'Assemblée (article 49, alinéa 2 ou 3) : date de mise à jour et lignes
    des tableaux par législature, cellules brutes (interprétées dans donnees/historique49.py). Le bilan par
    Premier ministre, qui suit les tableaux, n'est pas repris."""
    corps = page[page.find("richtext") :]
    lignes = []
    for m in _TITRE_LEGISLATURE.finditer(corps):
        legislature = _romain(m.group(1))
        for tr in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", m.group(2)):
            cellules = _cellules(tr)
            # en-têtes (« Gouvernement », « Dépôt ») et lignes « Néant » écartés
            if len(cellules) >= 5 and cellules[0][:1] not in (["Gouvernement"], ["Dépôt"]):
                lignes.append({"legislature": legislature, "cellules": cellules})
    maj = _MISE_A_JOUR.search(corps)
    return {"mise_a_jour": maj.group(1) if maj else "", "lignes": lignes}
