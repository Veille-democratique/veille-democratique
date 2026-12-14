# ruff: noqa: E501  (textes réels cités en entier)
"""Dissolutions administratives et recours (phase D, docs/synthese/sources.md, fiche 1). Cas tirés des textes réels
du Journal officiel et des décisions du Conseil d'État (open data), réduits à l'utile."""

import datetime as dt
import io
import tarfile
import zipfile

import pytest

from collecte.extraction import objets_ce_dissolutions, objets_jorf_dissolutions
from collecte.models import Collecte, EnregistrementBrut, Source
from donnees import dissolutions as D
from donnees.models import DecretDissolution, GroupementDissous, RecoursDissolution
from donnees.transformation import Transformation

# ---------- groupements nommés dans l'article qui dissout ----------


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        (
            "Le groupement de fait « Les Soulèvements de la Terre » est dissous.",
            [("Les Soulèvements de la Terre", "groupement de fait")],
        ),
        ("L'association « Civitas » est dissoute.", [("Civitas", "association")]),
        (
            "Le groupement de fait « Les Remparts » et les associations « La Traboule » et « Top Sport Rhône » "
            "sont dissous.",
            [
                ("Les Remparts", "groupement de fait"),
                ("La Traboule", "association"),
                ("Top Sport Rhône", "association"),
            ],
        ),
        (
            "L'« Association des musulmans de Lagny-sur-Marne » est dissoute.",
            [("Association des musulmans de Lagny-sur-Marne", "association")],
        ),
        (
            "Le groupement de fait dénommé les Zouaves Paris est dissous.",
            [("Zouaves Paris", "groupement de fait")],
        ),
        (
            "Le groupement de fait « Défense collective » est dissout.",
            [("Défense collective", "groupement de fait")],
        ),
        # nom sans guillemets (décret du 25/11/2026)
        ("L'association Siratouna est dissoute.", [("Siratouna", "association")]),
        # article qui cite la loi (« Sont dissous… ») sans rien dissoudre lui-même
        (
            "Considérant qu'aux termes de l'article L. 212-1 du code de la sécurité intérieure : « Sont dissous, par "
            "décret en conseil des ministres, toutes les associations ou groupements de fait : […] »",
            [],
        ),
        ("Le ministre de l'intérieur est chargé de l'exécution du présent décret.", []),
    ],
)
def test_groupements(texte, attendu):
    assert [(g["nom"], g["nature"]) for g in D.groupements(texte)] == attendu


def test_fondement_lu_dans_les_visas():
    assert (
        D.fondement("Vu le code de la sécurité intérieure, notamment ses articles L. 212-1 et L. 212-1-1")
        == "csi"
    )
    assert (
        D.fondement("Vu la loi du 10 janvier 1936 sur les groupes de combat et milices privées") == "loi_1936"
    )
    assert D.fondement("Vu le code du sport, notamment son article L. 332-18") == "sport"
    assert (
        D.fondement("Vu le code général des collectivités territoriales, notamment son article L. 2121-6")
        == ""
    )


# ---------- décisions du Conseil d'État ----------


def _decision(
    numero, conclusions, solution="Rejet", formation="10ème et 9ème chambres réunies", date="2023-11-09"
):
    return (
        f"<Document><Dossier><Numero_Dossier>{numero}</Numero_Dossier><Date_Lecture>{date}</Date_Lecture>"
        f"<Numero_ECLI>ECLI:FR:CE:{numero}</Numero_ECLI><Type_Recours>Excès de pouvoir</Type_Recours>"
        f"<Solution>{solution}</Solution></Dossier><Audience><Formation_Jugement>{formation}</Formation_Jugement>"
        f"</Audience><Decision><Texte_Integral><p>{conclusions}</p><p>Vu le code de la sécurité intérieure, "
        "notamment son article L. 212-1 ;</p></Texte_Integral></Decision></Document>"
    )


@pytest.mark.parametrize(
    "conclusions",
    [
        "demande d'annuler pour excès de pouvoir le décret du 20 octobre 2021 portant dissolution de l'association",
        "M. A demande l'annulation pour excès de pouvoir du décret du 20 octobre 2021 prononçant la dissolution",
        "de suspendre l'exécution du décret du 20 octobre 2021 ayant prononcé sa dissolution",
        "de suspendre l'exécution du décret du 20 octobre 2021 prononçant sa dissolution",
    ],
)
def test_decret_attaque(conclusions):
    r = D.lire_decision(_decision("459704", conclusions))
    assert r["dates_decrets"] == [dt.date(2021, 10, 20)]
    assert (r["solution"], r["refere"]) == ("Rejet", False)


def test_decision_sans_decret_de_dissolution_ignoree():
    assert D.lire_decision(_decision("1", "demande d'annuler l'arrêté du 3 mai 2024 fixant la liste")) is None


def test_solution_lue_jamais_devinee():
    r = D.lire_decision(
        _decision("494845", "d'annuler le décret du 3 avril 2024 portant dissolution", solution="")
    )
    assert r["solution"] == ""


def _d(cid, jour, *noms):
    return {"cid": cid, "date_texte": jour, "groupements": [{"nom": n, "nature": ""} for n in noms]}


def test_rattachement():
    j = dt.date(2025, 6, 12)
    decrets = [
        _d("A", j, "La Jeune Garde"),
        _d("B", j, "Lyon Populaire"),
        _d("C", dt.date(2024, 4, 3), "Défense"),
    ]
    # date seule
    r = D.lire_decision(
        _decision("1", "d'annuler le décret du 3 avril 2024 portant dissolution du groupement")
    )
    assert D.rattacher(r, decrets) == (["C"], "date")
    # deux décrets le même jour : le nom, même pseudonymisé par la juridiction (« La Jeune B F »)
    r = D.lire_decision(
        _decision(
            "2",
            'le groupement " La Jeune B F " demande de suspendre le décret du 12 juin 2025 portant dissolution',
        )
    )
    assert D.rattacher(r, decrets) == (["A"], "nom")
    # aucun nom : ambigu, signalé
    r = D.lire_decision(
        _decision("3", "demande d'annuler le décret du 12 juin 2025 portant dissolution du groupement")
    )
    assert D.rattacher(r, decrets) == (["A", "B"], "ambigu")
    r = D.lire_decision(_decision("4", "demande d'annuler le décret du 5 novembre 1963 portant dissolution"))
    assert D.rattacher(r, decrets) == ([], "aucun")


# ---------- collecte (filtres) et transformation ----------

TEXTE = (
    "<TEXTELR><META><META_COMMUN><ID>{cid}</ID><NATURE>{nature}</NATURE></META_COMMUN><META_SPEC>"
    "<META_TEXTE_CHRONICLE><CID>{cid}</CID><NOR>INTD2416934D</NOR><DATE_PUBLI>{publi}</DATE_PUBLI>"
    "<DATE_TEXTE>{date}</DATE_TEXTE></META_TEXTE_CHRONICLE></META_SPEC></META><META_TEXTE_VERSION>"
    "<TITREFULL>{titre}</TITREFULL></META_TEXTE_VERSION><VISAS><p>{visas}</p></VISAS></TEXTELR>"
)
ARTICLE = (
    "<ARTICLE><META><META_SPEC><META_ARTICLE><NUM>{num}</NUM></META_ARTICLE></META_SPEC></META><CONTEXTE>"
    '<TEXTE cid="{cid}" nature="{nature}"><TITRE_TXT id_txt="{cid}">{titre}</TITRE_TXT></TEXTE></CONTEXTE>'
    "<BLOC_TEXTUEL><CONTENU><p>{texte}</p></CONTENU></BLOC_TEXTUEL></ARTICLE>"
)
CSI = "Vu le code de la sécurité intérieure, notamment son article L. 212-1 ;"


def _tar(chemin, fichiers):
    with tarfile.open(chemin, "w:gz") as t:
        for nom, contenu in fichiers.items():
            donnees = contenu.encode()
            info = tarfile.TarInfo(nom)
            info.size = len(donnees)
            t.addfile(info, io.BytesIO(donnees))


def _texte(cid, titre, date="2024-04-03", nature="DECRET", visas=CSI):
    return TEXTE.format(cid=cid, nature=nature, titre=titre, date=date, publi=date, visas=visas)


def test_filtre_jorf(tmp_path):
    t = "Décret du 3 avril 2024 portant dissolution d'un groupement de fait"
    _tar(
        tmp_path / "j.tar.gz",
        {
            "x/jorf/global/texte/version/JORF/TEXT/JORFTEXT1.xml": _texte("JORFTEXT1", t),
            "x/jorf/global/texte/struct/JORF/TEXT/JORFTEXT1.xml": _texte("JORFTEXT1", t),
            "x/jorf/global/texte/version/JORF/TEXT/JORFTEXT2.xml": _texte(
                "JORFTEXT2", "Décret relatif aux routes"
            ),
            "x/jorf/global/texte/version/JORF/TEXT/JORFTEXT3.xml": _texte("JORFTEXT3", t, nature="ARRETE"),
            "x/jorf/global/article/JORF/ARTI/JORFARTI1.xml": ARTICLE.format(
                num="1", cid="JORFTEXT1", nature="DECRET", titre=t, texte="x"
            ),
            "x/jorf/global/article/JORF/ARTI/JORFARTI2.xml": ARTICLE.format(
                num="1", cid="JORFTEXT2", nature="DECRET", titre="Décret relatif aux routes", texte="x"
            ),
        },
    )
    assert [i for i, _ in objets_jorf_dissolutions(tmp_path / "j.tar.gz")] == ["JORFTEXT1", "JORFARTI1"]


@pytest.mark.django_db
def test_fonds_jorf_lu_une_fois_pour_toutes_ses_sources(tmp_path, monkeypatch, settings):
    """Audit du 13/12/2026, A5 : chaque archive du JORF est téléchargée et lue une fois ; chaque source garde
    sa collecte et son brut. Une source qui a déjà le stock ne reçoit que l’incrément."""
    from collecte import service

    settings.DONNEES_BRUTES_DIR = tmp_path
    t = "Décret du 3 avril 2024 portant dissolution d'un groupement de fait"
    stock, increment = "Freemium_jorf_global_20261108-140000.tar.gz", "JORF_20261109-210000.tar.gz"
    Collecte.objects.create(
        source=Source.JORF_ORDONNANCES,
        url=f"https://x/{stock}",
        nom_fichier=stock,
        statut="ok",
        message="intégré : test",
    )
    archives = {
        stock: {"x/texte/version/JORF/TEXT/JORFTEXT1.xml": _texte("JORFTEXT1", t)},
        increment: {
            "x/texte/version/JORF/TEXT/JORFTEXT2.xml": _texte(
                "JORFTEXT2", "Ordonnance relative aux routes", nature="ORDONNANCE"
            ),
        },
    }
    telecharges = []

    def telecharger(source, url):
        nom = url.rsplit("/", 1)[-1]
        telecharges.append(nom)
        chemin = tmp_path / source / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        _tar(chemin, archives[nom])
        c = Collecte.objects.create(
            source=source, url=url, nom_fichier=nom, statut="ok", chemin_local=str(chemin)
        )
        return c, chemin

    monkeypatch.setattr(service, "lister_fichiers_dila", lambda url: [stock, increment])
    monkeypatch.setattr(service, "telecharger", telecharger)
    resultats = service.collecter_fonds_jorf([Source.JORF, Source.JORF_ORDONNANCES])
    assert telecharges == [stock, increment]
    assert sorted((c.source, c.nom_fichier) for c in resultats) == sorted(
        [(Source.JORF, stock), (Source.JORF, increment), (Source.JORF_ORDONNANCES, increment)]
    )
    assert all(c.statut == "ok" and c.message.startswith("intégré") for c in resultats)
    brut = sorted(EnregistrementBrut.objects.values_list("source", "identifiant_source"))
    assert brut == [(Source.JORF, "JORFTEXT1"), (Source.JORF_ORDONNANCES, "JORFTEXT2")]
    assert not list(tmp_path.rglob("*.tar.gz"))  # archives supprimées, seul le filtre est gardé


def test_filtre_jade(tmp_path):
    from collecte.extraction import objets_jade_dissolutions

    ce = "<TEXTE_JURI_ADMIN><JURIDICTION>Conseil d'État</JURIDICTION><CONTENU>dissolution ; article L. 212-1</CONTENU>"
    caa = "<TEXTE_JURI_ADMIN><JURIDICTION>CAA de PARIS</JURIDICTION><CONTENU>dissolution ; article L. 212-1</CONTENU>"
    _tar(
        tmp_path / "j.tar.gz",
        {
            "x/jade/global/CETATEXT1.xml": ce,
            "x/jade/global/CETATEXT2.xml": caa,
            "x/jade/global/CETATEXT3.xml": ce.replace("dissolution", "permis"),
        },
    )
    assert [i for i, _ in objets_jade_dissolutions(tmp_path / "j.tar.gz")] == ["CETATEXT1"]


def test_filtre_ce(tmp_path):
    with zipfile.ZipFile(tmp_path / "CE_202407.zip", "w") as z:
        z.writestr(
            "DCE_494846_20240710.xml",
            _decision("494846", "de suspendre le décret du 3 avril 2024 portant dissolution"),
        )
        z.writestr("DCE_1_20240710.xml", "<Document>permis de construire</Document>")
    assert [i for i, _ in objets_ce_dissolutions(tmp_path / "CE_202407.zip")] == ["DCE_494846_20240710"]


def _brut(source, identifiant, xml):
    c = Collecte.objects.get_or_create(source=source, url="https://x", nom_fichier="x", statut="ok")[0]
    return EnregistrementBrut.objects.create(
        source=source, identifiant_source=identifiant, empreinte=identifiant.ljust(64, "0")[:64],
        contenu={"xml": xml}, premiere_collecte=c, derniere_collecte=c,
    )  # fmt: skip


@pytest.mark.django_db
def test_transformation():
    t1 = "Décret du 3 avril 2024 portant dissolution d'un groupement de fait"
    t2 = "Décret du 26 juin 2024 portant dissolution de trois groupements"
    _brut(Source.JORF, "JORFTEXT1", _texte("JORFTEXT1", t1))
    _brut(Source.JORF, "JORFARTI1", ARTICLE.format(num="1", cid="JORFTEXT1", nature="DECRET", titre=t1,
          texte="Le groupement de fait « Défense collective » est dissout."))  # fmt: skip
    _brut(Source.JORF, "JORFTEXT2", _texte("JORFTEXT2", t2, date="2024-06-26"))
    _brut(Source.JORF, "JORFARTI2", ARTICLE.format(num="1", cid="JORFTEXT2", nature="DECRET", titre=t2,
          texte="Le groupement de fait « Les Remparts » et les associations « La Traboule » et « Top Sport Rhône » "
          "sont dissous."))  # fmt: skip
    # hors série : avant 1990, autre fondement (conseil municipal), supporters (comptés à part)
    _brut(Source.JORF, "JORFTEXT3", _texte("JORFTEXT3", "Décret portant dissolution", date="1987-06-05"))
    _brut(Source.JORF, "JORFTEXT4", _texte("JORFTEXT4", "Décret portant dissolution du conseil municipal",
          visas="Vu le code général des collectivités territoriales"))  # fmt: skip
    _brut(Source.JORF, "JORFTEXT5", _texte("JORFTEXT5", "Décret portant dissolution d'un groupement de fait",
          visas="Vu le code du sport, notamment son article L. 332-18 ;"))  # fmt: skip
    _brut(Source.CE_DECISIONS, "DCE_494846_20240710", _decision(
        "494846", "de suspendre l'exécution du décret du 3 avril 2024 portant dissolution du groupement",
        solution="Satisfaction totale", formation="Juge des référés, formation collégiale", date="2024-07-10"))  # fmt: skip
    _brut(Source.CE_DECISIONS, "DCE_458602_20230420", _decision(
        "458602", "d'annuler le décret du 5 novembre 1963 portant dissolution"))  # fmt: skip

    # considérants dans un article sans numéro, visas sans alinéa (rédaction de novembre 2026)
    t6 = "Décret du 25 novembre 2026 portant dissolution de l'association Siratouna"
    _brut(Source.JORF, "JORFTEXT6", _texte("JORFTEXT6", t6, date="2026-11-25"))
    _brut(Source.JORF, "JORFARTI61", ARTICLE.format(num="", cid="JORFTEXT6", nature="DECRET", titre=t6,
          texte="Considérant qu'aux termes de l'article L. 212-1 du code de la sécurité intérieure : « Sont dissous […] : "
          "[…] 6° […] qui, soit provoquent ; 7° […] qui se livrent » ;"))  # fmt: skip
    _brut(Source.JORF, "JORFARTI62", ARTICLE.format(num="1", cid="JORFTEXT6", nature="DECRET", titre=t6,
          texte="L'association Siratouna est dissoute."))  # fmt: skip
    # adresse Légifrance (fonds JADE), par numéro et date
    _brut(Source.JADE, "CETATEXT000049961808", "<TEXTE_JURI_ADMIN><META_JURI><DATE_DEC>2024-07-10</DATE_DEC>"
          "<JURIDICTION>Conseil d'État</JURIDICTION><NUMERO>494846</NUMERO></META_JURI></TEXTE_JURI_ADMIN>")  # fmt: skip
    t = Transformation()
    t.dissolutions()

    assert list(DecretDissolution.objects.values_list("identifiant_source", "fondement")) == [
        ("JORFTEXT1", "csi"), ("JORFTEXT5", "sport"), ("JORFTEXT2", "csi"), ("JORFTEXT6", "csi"),
    ]  # fmt: skip
    assert DecretDissolution.objects.get(identifiant_source="JORFTEXT5").noms_lus is False
    siratouna = DecretDissolution.objects.get(identifiant_source="JORFTEXT6")
    assert siratouna.alineas == "6,7" and [g.nom for g in siratouna.groupements.all()] == ["Siratouna"]
    assert list(GroupementDissous.objects.filter(decret__identifiant_source="JORFTEXT2").values_list("nom", "nature")) == [
        ("Les Remparts", "groupement de fait"), ("La Traboule", "association"), ("Top Sport Rhône", "association"),
    ]  # fmt: skip
    r = RecoursDissolution.objects.get()
    assert (r.numero, r.refere, r.solution, r.rattachement) == ("494846", True, "Satisfaction totale", "date")
    assert [d.identifiant_source for d in r.decrets.all()] == ["JORFTEXT1"]
    assert r.url_source == "https://www.legifrance.gouv.fr/ceta/id/CETATEXT000049961808"
    assert r.decrets.get().url_source == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT1"
    assert t.rapport.comptes["recours_dissolution_sans_decret"] == 1


def test_index_des_archives_ce():
    from collecte.service import mois_ce

    index = (
        '<a href="/DCE/2021/06/CE_202106.zip">CE_202106.zip</a> <a href="/DCE/2023/11/CE_202311.zip">x</a> '
        * 2
    )
    assert mois_ce(index + '<a href="/DCE/CE_documents_reverses.csv">') == [
        "/DCE/2021/06/CE_202106.zip",
        "/DCE/2023/11/CE_202311.zip",
    ]


@pytest.mark.django_db
def test_indicateur_ds():
    from django.utils import timezone

    from indicateurs import dissolutions as DS

    b = _brut(Source.JORF, "x", "")
    trace = {"enregistrement_brut": b, "date_verification": timezone.now()}

    def decret(cid, jour, fondement="csi", noms=("A",)):
        d = DecretDissolution.objects.create(
            identifiant_source=cid, date=jour, titre=cid, fondement=fondement, **trace
        )
        for i, n in enumerate(noms):
            GroupementDissous.objects.create(decret=d, ordre=i, nom=n, nature="association")
        return d

    def recours(num, d, refere, solution, rattachement="date"):
        r = RecoursDissolution.objects.create(
            identifiant_source=num, numero=num, date_lecture=dt.date(2024, 1, 1), formation="", refere=refere,
            solution=solution, rattachement=rattachement, **trace,
        )  # fmt: skip
        r.decrets.set([d])

    decret("ancien", dt.date(1999, 5, 1))  # avant 2000 : hors série
    a = decret("a", dt.date(2022, 3, 9), noms=("A", "B", "C"))
    b2 = decret("b", dt.date(2022, 5, 1))
    decret("s", dt.date(2022, 6, 1), fondement="sport")
    recours("1", a, True, "Satisfaction totale")
    recours("2", a, False, "Satisfaction partielle")
    recours("3", b2, False, "Rejet")
    recours("4", b2, False, "Satisfaction totale", rattachement="ambigu")  # ignoré
    lignes = DS.resultats(*DS.charger(), dt.date(2026, 11, 29))
    v = {(x["periode"], x["ventilation"]): (x["numerateur"], x["incomplet"]) for x in lignes}
    assert v[("2022", "groupements")] == (4, False) and v[("2022", "decrets")] == (2, False)
    assert v[("2022", "groupements_sport")] == (1, False)
    assert v[("2022", "decrets_attaques")] == (2, False)
    assert (v[("2022", "decrets_suspendus")], v[("2022", "decrets_annules")], v[("2022", "decrets_confirmes")]) == (
        (1, False), (1, False), (1, False),
    )  # fmt: skip
    assert ("1999", "groupements") not in v and ("2019", "decrets_attaques") not in v
    assert v[("2026", "groupements")] == (0, True) and v[("2021", "decrets_attaques")] == (0, True)


@pytest.mark.parametrize(
    ("visas", "attendu"),
    [
        # visas explicites (Soulèvements de la Terre, 21/06/2023)
        (
            "Vu le code de la sécurité intérieure, notamment le 1° de l'article L. 212-1 et l'article L. 212-1-1 ;",
            ["1"],
        ),
        # citation partielle de l'article et conclusion plus complète (Blood and Honour Hexagone, 24/07/2019)
        (
            "Vu le code de la sécurité intérieure, notamment son article L. 212-1 ; Considérant qu'aux termes de "
            "l'article L. 212-1 du code de la sécurité intérieure : « Sont dissous, par décret en conseil des ministres,"
            " toutes les associations ou groupements de fait : […] 2° […] qui présentent, par leur forme et leur "
            "organisation militaires, le caractère de groupes de combat ou de milices privées » ; Considérant [...] "
            "il y a lieu de prononcer la dissolution sur le fondement des 2° et 6° de l'article L. 212-1 du code ;",
            ["2", "6"],
        ),
        # citation seule (Ligue de défense noire africaine, 29/09/2021 : visas sans alinéa)
        (
            "Vu le code de la sécurité intérieure ; Considérant qu'aux termes de l'article L. 212-1 du code de la "
            "sécurité intérieure : « Sont dissous […] : 1° Qui provoquent à des manifestations armées ; 6° […] qui, "
            "soit provoquent ; 7° […] qui se livrent » ;",
            ["1", "6", "7"],
        ),
        ("Vu la loi du 10 janvier 1936 sur les groupes de combat et milices privées ;", []),
        # « L. 212-1-1 » n'est pas un alinéa
        ("Vu le code de la sécurité intérieure, notamment son article L. 212-1-1 ;", []),
    ],
)
def test_alineas_invoques(visas, attendu):
    assert D.alineas(visas) == attendu
