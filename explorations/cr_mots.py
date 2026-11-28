"""Jalon 3, listes de mots : première exploration des comptes rendus intégraux de l'Assemblée nationale.

Usage :
  python3 -I explorations/cr_mots.py <dossier data/raw/an> [<dossier des comptes rendus>] [<occurrences.json>]
  - <dossier data/raw/an> : contient amo30/json (acteurs, organes), pour rattacher un orateur à son groupe ;
  - comptes rendus : XML « syceron » de la législature (par défaut <dossier>/cr17/x/xml/compteRendu) ;
  - occurrences.json (facultatif) : toutes les occurrences avec leur extrait, pour tirer l'échantillon.

Pour chaque expression du jeu d'essai (mots dont on sait qu'ils se sont répandus : sert à vérifier que la
méthode les retrouve, ne mesure rien), le script donne la première couche décidée le 16/11/2026, les faits :
  - le nombre d'occurrences, dont les interruptions (type d'intervention lu dans `code_grammaire`) ;
  - la première occurrence, et la première dans la bouche d'un membre du Gouvernement ;
  - la répartition par groupe de l'orateur à la date de la séance (députés seulement) et par mois.
Il ne dit pas si le mot est employé ou cité pour être dénoncé : c'est la seconde couche (classement
automatisé, à fiabilité mesurée). Une règle simple (guillemets, « prétendu », « ce que vous appelez »),
essayée le 16/11, a été abandonnée : juste dans 35 cas sur 51 seulement.
"""

import collections
import glob
import json
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://schemas.assemblee-nationale.fr/referentiel}"

# Jeu d'essai (16/11/2026) : expressions citées par C. Viktorovitch, O. Mannoni et le « Vocabulaire de
# l'extrême droite » du Grand Continent. Variantes fixées ici, avant de lire les résultats.
JEU_ESSAI = {
    "décivilisation": r"\bdécivilisation",
    "wokisme / woke": r"\bwok(?:isme|istes?|es?)\b",
    "ensauvagement": r"\bensauvagement",
    "islamo-gauchisme": r"\bislamo-?gauchis(?:me|tes?)\b",
    "grand remplacement": r"\bgrand remplacement",
    "théorie du genre": r"\bthéorie du genre",
    "remigration": r"\bremigration",
    "écoterrorisme": r"\bécoterroris(?:me|tes?)\b",
    "gouvernement des juges": r"\bgouvernement des juges",
    "submersion migratoire": r"\bsubmersion migratoire",
    "anti-France": r"\banti-?France\b",
}

CONTEXTE = 400  # caractères gardés de part et d'autre de l'occurrence dans l'extrait


def lire_json(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def texte(p):
    t = p.find(NS + "texte")
    return " ".join("".join(t.itertext()).split()) if t is not None else ""


def membre_gouvernement(qualite):
    q = qualite.lower()
    return "ministre" in q or "secrétaire d’état" in q or "secrétaire d'état" in q


def groupes(base):
    """{acteur : [(debut, fin, abrégé du groupe)]} depuis AMO30.

    Les mandats de qualité « Président » sont écartés : chaque président de groupe a aussi un mandat de membre
    à la même date (86 sur 86, vérifié le 17/11/2026), qui suffit."""
    sigles = {}
    for f in glob.glob(f"{base}/amo30/json/organe/*.json"):
        o = lire_json(f)["organe"]
        if o.get("codeType") == "GP":
            uid = o["uid"]["#text"] if isinstance(o["uid"], dict) else o["uid"]
            sigles[uid] = o.get("libelleAbrev") or o.get("libelle")
    mandats = collections.defaultdict(list)
    for f in glob.glob(f"{base}/amo30/json/acteur/*.json"):
        a = lire_json(f)["acteur"]
        uid = a["uid"]["#text"] if isinstance(a["uid"], dict) else a["uid"]
        ms = a["mandats"]["mandat"]
        for m in ms if isinstance(ms, list) else [ms]:
            qualite = (m.get("infosQualite") or {}).get("codeQualite")
            if m.get("typeOrgane") == "GP" and qualite != "Président":
                org = m["organes"]["organeRef"]
                mandats[uid].append(
                    (m.get("dateDebut") or "", m.get("dateFin") or "9999", sigles.get(org, org))
                )
    return mandats


def groupe_a(mandats, acteur, jour):
    for debut, fin, sigle in mandats.get(acteur, ()):
        if debut <= jour <= fin:
            return sigle
    return None


def main(base, dossier=None, sortie=None):
    dossier = dossier or f"{base}/cr17/x/xml/compteRendu"
    mandats = groupes(base)
    motifs = {k: re.compile(v, re.IGNORECASE) for k, v in JEU_ESSAI.items()}
    res = {k: {"total": 0, "interruption": 0, "premier": None, "premier_gvt": None,
               "groupes": collections.Counter(), "mois": collections.Counter()}
           for k in JEU_ESSAI}  # fmt: skip
    occurrences = []
    for f in sorted(glob.glob(f"{dossier}/*.xml")):
        r = ET.parse(f).getroot()
        d = r.find(NS + "metadonnees").findtext(NS + "dateSeance")
        jour = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        uid = r.findtext(NS + "uid")
        for p in r.iter(NS + "paragraphe"):
            s = texte(p)
            if not s:
                continue
            o = p.find(NS + "orateurs/" + NS + "orateur")
            nom = o.findtext(NS + "nom") if o is not None else ""
            qualite = (o.findtext(NS + "qualite") or "") if o is not None else ""
            interruption = p.get("code_grammaire", "").startswith("INTERRUPTION")
            for k, rx in motifs.items():
                for x in rx.finditer(s):
                    r_ = res[k]
                    r_["total"] += 1
                    r_["interruption"] += interruption
                    r_["mois"][jour[:7]] += 1
                    gvt = membre_gouvernement(qualite)
                    g = "Gouvernement" if gvt else groupe_a(mandats, p.get("id_acteur", ""), jour)
                    if gvt and (r_["premier_gvt"] is None or jour < r_["premier_gvt"][0]):
                        r_["premier_gvt"] = (jour, nom, qualite[:60], uid)
                    r_["groupes"][g or "autre"] += 1
                    if r_["premier"] is None or jour < r_["premier"][0]:
                        r_["premier"] = (jour, nom, g, uid)
                    occurrences.append({
                        "mot": k, "jour": jour, "seance": uid, "orateur": nom, "qualite": qualite,
                        "groupe": g or "autre", "interruption": interruption,
                        "extrait": s[max(0, x.start() - CONTEXTE) : x.end() + CONTEXTE],
                    })  # fmt: skip
    for k, r_ in res.items():
        print(f"\n== {k} : {r_['total']} occurrences, dont {r_['interruption']} en interruption")
        if not r_["total"]:
            continue
        print("   première :", r_["premier"])
        print("   première au banc du Gouvernement :", r_["premier_gvt"])
        print("   par groupe :", dict(r_["groupes"].most_common()))
        print("   par mois :", " ".join(f"{m[2:]}:{n}" for m, n in sorted(r_["mois"].items())))
    if sortie:
        with open(sortie, "w", encoding="utf-8") as f:
            json.dump(occurrences, f, ensure_ascii=False, indent=1)
        print(f"\n{len(occurrences)} occurrences écrites dans {sortie}")


if __name__ == "__main__":
    main(*sys.argv[1:])
