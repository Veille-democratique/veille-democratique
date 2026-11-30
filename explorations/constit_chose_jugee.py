"""Dispositions censurées puis adoptées de nouveau (phase D, fiche 4 de docs/synthese/sources.md, 30/11/2026) :
décisions du fonds CONSTIT qui invoquent l'« autorité qui s'attache » aux décisions du Conseil constitutionnel ou
l'« autorité de (la) chose jugée ». Exploration, lancée dans le shell Django :

    .venv/bin/python manage.py shell < ../explorations/constit_chose_jugee.py
"""

import collections
import html
import re

from collecte.models import EnregistrementBrut as B

BAL = re.compile(r"<[^>]+>")
MOTIF = re.compile(
    r"[^.;]{0,260}autorité\s+(?:qui\s+s.attache|de\s+(?:la\s+)?chose\s+jugée)[^.]{0,200}",
    re.IGNORECASE,
)
res = []
for b in B.objects.filter(source="CONSTIT", est_courant=True).iterator(chunk_size=500):
    x = b.contenu["xml"]
    nat = re.search(r"<NATURE>([^<]*)", x)
    num = re.search(r"<NUMERO>([^<]*)", x)
    d = re.search(r"<DATE_DEC>([^<]*)", x)
    t = " ".join(html.unescape(BAL.sub(" ", x)).split())
    ms = [m.group(0) for m in MOTIF.finditer(t)]
    if ms:
        res.append(
            (
                d.group(1) if d else "",
                nat.group(1) if nat else "",
                num.group(1) if num else b.identifiant_source,
                len(ms),
                ms[0][:420],
            )
        )
print(len(res))
print(collections.Counter(r[1] for r in res))
print(collections.Counter(r[0][:4] for r in res if r[1] == "DC"))
for r in sorted(res):
    if r[1] == "DC":
        print(r[0], r[2], "|", r[4][:420])
