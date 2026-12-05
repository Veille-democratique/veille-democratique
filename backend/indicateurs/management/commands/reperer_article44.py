# ruff: noqa: E501
"""Repère dans les comptes rendus de l'AN (archives Syceron ou dossiers de XML) les passages qui peuvent signaler
un recours à l'article 44, alinéa 2 ou 3, de la Constitution, dans les séances postérieures au corpus déjà lu
(G8, indicateurs/article44.py). Chaque candidat est lu par la revue de nuit avant d'entrer au registre : une
mention de l'article par un orateur n'est pas un recours.

    python manage.py reperer_article44 ../data/raw/an/cr17/syceron17.zip [--depuis AAAA-MM-JJ]
"""

import re
import zipfile
from pathlib import Path

from django.core.management.base import BaseCommand

from indicateurs import article44

USAGE = re.compile(
    r"(en application (de l.article 44|du (deuxième|troisième) alinéa de l.article 44)"
    r"|(se prononcer|statuer|mets? aux voix)[^.]{0,80}par un seul vote"
    r"|(oppose|s.oppose|m.oppose)[^.]{0,80}(article 44, alinéa 2|44\.2|examen[^.]{0,120}amendements?[^.]{0,120}commission)"
    r"|demande[^.]{0,20}(l.application|d.appliquer) (de )?l.article 44)",
    re.I,
)


def comptes_rendus(chemin):
    p = Path(chemin)
    if p.suffix == ".zip":
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith(".xml") and "compteRendu" in n:
                    yield Path(n).stem, z.read(n).decode("utf-8", "replace")
    else:
        for f in sorted(p.rglob("*.xml")):
            yield f.stem, f.read_text("utf-8", "replace")


def candidats(chemins, depuis):
    connues = {u for r in article44.REGISTRE for u in r["seances"]}
    for chemin in chemins:
        for uid, xml in comptes_rendus(chemin):
            d = re.search(r"<dateSeance>(\d{4})(\d{2})(\d{2})", xml)
            jour = f"{d.group(1)}-{d.group(2)}-{d.group(3)}" if d else ""
            if uid in connues or not jour or jour <= depuis:
                continue
            texte = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", xml))
            extraits = [texte[max(0, m.start() - 200) : m.end() + 200] for m in USAGE.finditer(texte)]
            if extraits:
                yield {"uid": uid, "jour": jour, "extraits": extraits}


class Command(BaseCommand):
    help = "Repère les séances à lire pour le registre de l'article 44 (G8)."

    def add_arguments(self, parser):
        parser.add_argument("chemins", nargs="+")
        parser.add_argument("--depuis", default=article44.CORPUS_JUSQUAU)

    def handle(self, chemins, depuis, **_):
        n = 0
        for c in candidats(chemins, depuis):
            n += 1
            self.stdout.write(f"=== {c['jour']} {c['uid']} ({len(c['extraits'])} passage(s))")
            for e in c["extraits"][:5]:
                self.stdout.write(f"  … {e}")
        self.stdout.write(f"{n} séance(s) à lire, postérieures au {depuis}.")
