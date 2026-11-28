# ruff: noqa: E501  (expressions copiées à l'identique de l'exploration, pour pouvoir les comparer ligne à ligne)
"""Repérage des censures dans les motifs des décisions du Conseil constitutionnel (jalon 2).

Reprise en code testé de `explorations/axe_c_censures.py` (règles du 10/11/2026, corrigées le 11/11/2026 :
fausses censures et doublons, `docs/sources/censures_reperage.md` ; mesures dans `docs/sources/axe_c_2010.md` et
`docs/sources/c5_articles.md`). Les expressions sont copiées à l'identique : toute
modification d'une règle se fait d'abord dans l'exploration, avec une mesure, puis ici, avec une nouvelle
`REGLES_VERSION`. Un test compare les deux sur des cas réels.
"""

import html
import re
from dataclasses import dataclass

REGLES_VERSION = "2026-11-15"

# Conclusion de censure : « contraire(s) à la Constitution » dans les motifs, sauf négation, conditionnel
# (grief des requérants : « aurait été adoptée selon une procédure contraire… ») ou formule générale.
# « déclaré conforme à la Constitution avant le …, puis contraire à celle-ci à compter de cette date » :
# non-conformité de date à date (règle du 12/11/2026, décision du porteur : comptée comme censure au fond ;
# 2016-595 et 2017-692, seules décisions changées sur 1 397)
CENSURE = re.compile(r"contraires? à la Constitution|contraires? à celle-ci")
NON_CENSURE = re.compile(
    r"non contraires?|pas contraires?|ne sont pas|n'est pas|n'était pas|aurai(?:t|ent)|seraient|serait|"
    r"soutien(?:t|nent)|selon (?:les|eux|lui)|disposition contraire|nonobstant|font valoir|reprochent|"
    r"n'(?:ont|a) pas(?:, [^,]{0,20},)? été adoptée?s?|ni contraires?|dispositions? déclarées? contraires?|(?<!être )déclarée?s? contraires? ?$|"
    r"appartient au Conseil|interprétation contraire|demande(?:nt)? de déclarer|article 62|abrogation|effets de la déclaration|déclaration d'inconstitutionnalité|"
    # règles du 11/11/2026 (censures absentes des tables relues, graine 2040, docs/sources/censures_reperage_lus.csv) :
    # négations (« n'entraîne donc pas de rupture d'égalité contraire », « aucune de ces dispositions n'est contraire »),
    # citation de l'article 11 (« sans être contraire »)
    r"n'entraîn\w* (?:donc |ainsi )?pas\b|\baucune?\b[^.;]{0,80}\bn'(?:est|sont)\b|\bsans être\b|"
    # griefs au conditionnel singulier (« entraînerait une différence de traitement contraire ») et attribués aux
    # requérants (« ils estiment ») : cherchés près de la conclusion seulement, pas dans la phrase entière
    # (« s'il serait loisible au législateur … l'article 52 est contraire », 2025-875 ; « la commission … estime »
    # dans une disposition citée, 2010-611 : vraies censures écartées par la première écriture de la règle)
    r"\w+(?:erait|îtrait)\b|\b(?:[Ii]ls|[Ee]lles|requérant\w*|députés|sénateurs) (?:\w+ )?estiment\b|"
    # même date, mesure sur les 44 autres censures absentes des tables : demandes et conclusions des requérants
    # (« il demande au Conseil constitutionnel de déclarer contraires », « elle en conclut que … est contraire »),
    # négation (« ne doit pas conduire à juger cette contribution … contraire »)
    r"demande(?:nt)? au Conseil (?:constitutionnel )?de déclarer|\ben conclu(?:t|ent)\b|pas conduire à"
)
# Rappel d'une décision antérieure ou formule générale, cherché dans toute la phrase
RAPPEL = re.compile(
    r"\ba déclarée?s?\b|\bles a déclarée?s?\b|\bavait déclarée?s?\b|déclarant|\bVu |aucune de ses dispositions|"
    r"objet analogue|réécrire|déclarées? contraires? à la Constitution par|soutien(?:t|nent)|font valoir|reprochent|"
    r"demandent|\w+(?:eraient|îtraient|iraient)\b|ne porten?t? pas\b[^.;]*atteinte contraire|"
    # règles du 11/11/2026 (graine 2040) : rappels (« le Conseil constitutionnel a donc déclaré »), griefs au
    # subjonctif (« qu'il conviendrait … qu'il le déclare contraire »)
    r"\ba (?:donc |ainsi |alors |déjà )?déclarée?s?\b|\bavait (?:donc |ainsi |déjà )?déclarée?s?\b|"
    r"conviendrait|\bqu'il (?:le|la|les) déclare\b"
)
# Doublons (règle du 11/11/2026, graine 2040) : une phrase seule, sans raisonnement, qui suit immédiatement une
# censure pour un motif de procédure (« Elles ont donc été adoptées selon une procédure contraire à la Constitution.
# Par conséquent, … l'article 30 … est contraire à la Constitution ») ou un récapitulatif bref (« il résulte de ce
# qui précède que … doivent être déclarés contraires ») redit la censure précédente : elle n'est pas comptée.
# Même règle après l'énoncé seul de la méconnaissance (« portent au principe d'impartialité des juridictions une
# atteinte contraire à la Constitution ; que, par suite, l'article L. 251-3 … est contraire », 2011-635).
RECAPITULATIF = re.compile(r"[Ii]l résulte de (?:tout )?ce qui précède")
ENONCE = re.compile(r"(?:atteinte|procédure) contraire à la Constitution$")
# Fin de phrase : un point ou un point-virgule suivi d'une espace, sauf après une initiale (« L. 621-15 »,
# « L.O. 135 ») ; la règle précédente coupait la phrase au milieu d'une référence (2015-513/514/526).
FRONTIERE = re.compile(r"(?<!\b[A-Z])\. |; ")
DOUBLON_LONGUEUR = 300
# Censure par voie de conséquence : reprend le motif et la norme de la censure précédente
CONSEQUENCE = re.compile(
    r"n'(?:en )?(?:est|sont) pas séparables?|inséparables?|par coordination|par voie de conséquence|"
    r"pour les mêmes motifs|pour le même motif|qui en sont indissociables|indissociables?"
)
# « conforme à la Constitution avant le …, puis contraire à celle-ci » : la première moitié de la phrase ne borne
# pas le raisonnement de la censure qui la suit (règle du 12/11/2026)
CONCLUSION = re.compile(
    r"à la Constitution(?! avant le [^.;]{0,40}, puis contraires? à celle-ci)|contraires? à celle-ci"
)
DISPOSITIF = re.compile(
    r"D\s*É\s*C\s*I\s*D\s*E\b|LE CONSEIL CONSTITUTIONNEL DÉCIDE|Le Conseil constitutionnel décide"
)

CAVALIER = re.compile(r"lien,? même indirect|ne présenten?t? pas de lien avec")
# lien reconnu (« ne peuvent être regardées comme dépourvues de lien, même indirect ») et citation de l'article 45 :
# pas un cavalier (règle du 10/11/2026, erreurs des graines 2034 et 2035 de c5_articles.py : 2011-635, 2022-846)
LIEN_RECONNU = re.compile(r"«[^»]*»|dépourvue?s? de (?:tout )?lien,? (?:même|au moins) indirect")
# grief écarté juste après la conclusion : « le grief tiré de ce que cet article a été adopté selon une procédure
# contraire à la Constitution doit être écarté » (même règle, 2011-635)
# griefs des requérants (« soutiennent que cet article aurait été introduit … selon une procédure contraire ») et
# griefs écartés : ils ne disent pas le motif de la censure (même règle, 2022-846)
GRIEFS = re.compile(
    r"[^.;]*(?:soutien(?:t|nent)|font valoir|reprochent|estiment|aurai(?:t|ent)|serai(?:t|ent)|grief tiré de ce que)[^.;]*[.;]"
)
GRIEF_ECARTE = re.compile(
    r"^\s*(?:doi(?:t|vent) être (?:écartés?|rejetés?)|ne (?:peut|peuvent) qu'être écartés?|manquent? en fait)"
)
FINANCIER = re.compile(
    r"(?:n'(?:a|ont)|ne trouven?t?)(?: donc| ainsi)? pas (?:sa|leur) place dans (?:une|la) loi de (?:finances|financement)|"
    r"ne rel[eè]v(?:e|ent) pas davantage d'une des autres catégories|"
    r"ne rel[eè]v(?:e|ent) pas (?:du domaine|de la catégorie)|domaine des lois de (?:finances|financement)|"
    r"étrangères? au domaine des lois de"
)
ENTONNOIR = re.compile(
    r"entonnoir|relation directe avec une disposition restant en discussion|après la première lecture"
)
# « irrecevab » retiré le 15/11/2026 (revue de nuit n° 13) : le mot vient presque toujours de la disposition
# examinée ou de la procédure devant le Conseil (« toute nouvelle demande … est déclarée irrecevable », « les
# conclusions aux fins d'irrecevabilité de cette intervention sont rejetées »), pas du motif de la censure. Mesure :
# les 9 censures classées « procédure » par ce seul mot depuis 2010 étaient toutes des censures au fond
# (2010-611 DC, 2010-15/23, 2011-190, 2019-774, 2021-900, 2023-863 DC, 2024-1105, 2025-1149 QPC), aucune autre ne change
PROCEDURE = re.compile(
    r"selon une procédure contraire|adoptée?s? selon une procédure|article 40 de la Constitution|"
    r"au terme d'une procédure contraire|entonnoir|en nouvelle lecture|après la réunion de la commission mixte paritaire"
)


def normaliser(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = t.replace("’", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", t)


@dataclass
class CensureLue:
    motif: str  # fond, cavalier, cavalier financier, procédure : entonnoir, procédure (libellés de l'exploration)
    par_consequence: bool
    segment: str  # raisonnement depuis la conclusion précédente


MOTIFS_MODELE = {
    "fond": "fond",
    "cavalier": "cavalier",
    "cavalier financier": "cavalier_financier",
    "procédure : entonnoir": "entonnoir",
    "procédure": "procedure",
}


def censures(texte: str) -> list[CensureLue]:
    """Conclusions de censure des motifs, dans l'ordre (même algorithme que `axe_c_censures.censures`)."""
    m = DISPOSITIF.search(texte)
    motifs = texte[: m.start()] if m else texte
    res: list[CensureLue] = []
    fin_prec = 0
    fin_censure = -1  # fin de la dernière censure retenue
    for c in CONCLUSION.finditer(motifs):
        segment = motifs[fin_prec : c.end()]
        debut = c.start()
        borne = max(fin_prec, debut - 120)
        fin_prec_avant, fin_prec = fin_prec, c.end()
        if not CENSURE.search(motifs[borne : c.end()]):
            continue
        if GRIEF_ECARTE.match(motifs[c.end() : c.end() + 60]):
            continue
        frontiere = max(
            (f.start() for f in FRONTIERE.finditer(motifs, max(0, fin_prec_avant - 1), debut)), default=-1
        )
        phrase = motifs[max(borne, frontiere) : debut]
        if NON_CENSURE.search(phrase):
            continue
        phrase_entiere = motifs[max(fin_prec_avant, frontiere) : debut]
        if RAPPEL.search(phrase_entiere):
            continue
        if res and CONSEQUENCE.search(phrase_entiere):
            res.append(CensureLue(res[-1].motif, True, segment))
            fin_censure = c.end()
            continue
        if res and fin_prec_avant == fin_censure and len(segment) < DOUBLON_LONGUEUR:
            corps = re.sub(r"^[\s.;,]*(?:\d+\.\s*)?", "", motifs[fin_prec_avant:debut])
            enonce = res[-1].motif != "fond" or ENONCE.search(motifs[:fin_censure])
            if enonce and not FRONTIERE.search(corps):
                continue
            if RECAPITULATIF.search(FRONTIERE.split(corps)[-1]):
                continue
        texte_motif = GRIEFS.sub(" ", LIEN_RECONNU.sub(" ", segment))
        if CAVALIER.search(texte_motif):
            motif = "cavalier"
        elif FINANCIER.search(texte_motif):
            motif = "cavalier financier"
        elif ENTONNOIR.search(texte_motif):
            motif = "procédure : entonnoir"
        elif PROCEDURE.search(texte_motif):
            motif = "procédure"
        else:
            motif = "fond"
        res.append(CensureLue(motif, False, segment))
        fin_censure = c.end()
    return res
