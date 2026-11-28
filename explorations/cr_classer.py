"""Jalon 3 : classement automatisé des occurrences (seconde couche, jalon3-definitions.md, § 7).

Usage, depuis le poste du porteur (python = ~/.local/share/observatoire-classement/venv/bin/python -I) :
  python explorations/cr_classer.py <occurrences.jsonl> <classement.jsonl> [<nombre maximal>]
      requête par requête, résultat immédiat (échantillons de référence) ;
  python explorations/cr_classer.py lot-envoyer <occurrences.jsonl> <lot.json> [<nombre maximal>]
      envoie les occurrences à l'API Batch (moitié prix, résultats en général en moins d'une heure, 24 h au plus) ;
      <lot.json> garde l'identifiant du lot, le modèle, l'effort et l'empreinte des consignes ;
  python explorations/cr_classer.py lot-recuperer <lot.json> <classement.jsonl>
      affiche l'état du lot ; s'il est terminé, ajoute ses résultats à <classement.jsonl> (même format).

- Consignes : docs/jalon3/consignes-classement-v4.txt (ou OBSERVATOIRE_CONSIGNES), publiées telles quelles. Leur empreinte
  SHA-256 est écrite avec chaque résultat : un classement est figé pour une version des consignes, du modèle et de l'effort.
- Effort : « medium » (ou OBSERVATOIRE_EFFORT) ; « low » plafonne vers 89 % sur les références v3 et v4.
- Le modèle reçoit l'extrait, l'expression, sa liste, la qualité de l'orateur et le fait que ce soit une
  interruption. Jamais le nom ni le groupe de l'orateur.
- Clé : ~/.config/observatoire/anthropic.env (ANTHROPIC_API_KEY=…), lue ici seulement ; jamais dans le dépôt ni
  dans l'environnement (Claude Code l'utiliserait à la place de l'abonnement).
- Mode direct : une requête à la fois. Reprise possible : les occurrences déjà présentes dans <classement.jsonl>
  sont sautées (à l'envoi d'un lot, donner le classement existant par OBSERVATOIRE_DEJA).
- Coût : jetons lus et produits écrits pour chaque occurrence, total estimé affiché à la fin.
"""

import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

MODELE = os.environ.get("OBSERVATOIRE_MODELE", "claude-haiku-5-5")  # décision du 17/11
EFFORT = os.environ.get(
    "OBSERVATOIRE_EFFORT", "medium"
)  # 17/11, après les références v3 et v4
NOM_CONSIGNES = os.environ.get("OBSERVATOIRE_CONSIGNES", "consignes-classement-v4.txt")
CONSIGNES = Path(__file__).resolve().parent.parent / "docs/jalon3" / NOM_CONSIGNES
CLE = Path.home() / ".config/observatoire/anthropic.env"
# Classes des consignes v1 à v4, puis des consignes v5 (option A, décision du porteur du 18/11 :
# docs/jalon3/options-classement-v5.md).
CLASSES_V4 = [
    "premier_degre",
    "denonciation_ou_citation",
    "nom_propre",
    "autre_sens_ou_ambigu",
]
CLASSES_V5 = ["emploi", "mise_a_distance", "hors_sujet", "indecis"]
CLASSES = (
    CLASSES_V4
    if NOM_CONSIGNES.startswith(
        tuple(f"consignes-classement-v{i}." for i in range(1, 5))
    )
    else CLASSES_V5
)
SCHEMA = {
    "type": "object",
    "properties": {
        "classe": {"type": "string", "enum": CLASSES},
        "justification": {"type": "string"},
    },
    "required": ["classe", "justification"],
    "additionalProperties": False,
}
# Tarifs publiés au 03/11/2026, en dollars par million de jetons (entrée, sortie), pour estimer le coût.
# L'API Batch facture la moitié.
TARIFS = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0),
}


def lire_cle():
    for ligne in CLE.read_text(encoding="utf-8").splitlines():
        if ligne.startswith("ANTHROPIC_API_KEY="):
            return ligne.split("=", 1)[1].strip()
    raise SystemExit(f"Pas de ANTHROPIC_API_KEY dans {CLE}")


def client():
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit(
            "ANTHROPIC_API_KEY est dans l'environnement : la retirer (elle détournerait Claude Code)."
        )
    return anthropic.Anthropic(api_key=lire_cle())


def consignes():
    texte = CONSIGNES.read_text(encoding="utf-8")
    return texte, hashlib.sha256(texte.encode()).hexdigest()[:12]


def message(o):
    a, b = o["position"]
    e = o["extrait"]
    return (
        f"Liste ou famille : {', '.join(o['listes'])}\n"
        f"Expression repérée : {o['expressions'][0]}\n"
        f"Qualité de l'orateur : {o['qualite'] or o['categorie']}\n"
        f"Interruption : {'oui' if o['interruption'] else 'non'}\n\n"
        f"Passage :\n{e[:a]}[[{e[a:b]}]]{e[b:]}"
    )


def parametres(o, texte):
    return {
        "model": MODELE,
        "max_tokens": 2000,
        "system": texte,
        "messages": [{"role": "user", "content": message(o)}],
        "output_config": {
            "effort": EFFORT,
            "format": {"type": "json_schema", "schema": SCHEMA},
        },
    }


def deja_faites(chemin):
    if not chemin or not os.path.exists(chemin):
        return set()
    with open(chemin, encoding="utf-8") as f:
        return {json.loads(x)["id"] for x in f}


def a_faire(entree, faites, maximum):
    with open(entree, encoding="utf-8") as f:
        occs = [json.loads(x) for x in f]
    return [o for o in occs if o["id"] not in faites][
        : int(maximum) if maximum else None
    ]


def resultat(ident, r, version, effort, lot=False):
    """Une ligne de résultat, ou None si la réponse n'est pas complète."""
    if r.stop_reason != "end_turn":
        print(f"{ident} : arrêt « {r.stop_reason} », non classé")
        return None
    res = json.loads(next(b.text for b in r.content if b.type == "text"))
    return {
        "id": ident, "classe": res["classe"], "justification": res["justification"],
        "modele": r.model, "effort": effort, "consignes": version, "lot": lot,
        "jetons_entree": r.usage.input_tokens, "jetons_sortie": r.usage.output_tokens,
    }  # fmt: skip


def cout(modele, entree, sortie, lot):
    pe, ps = TARIFS.get(modele, (0, 0))
    return (entree * pe + sortie * ps) / 1e6 * (0.5 if lot else 1)


def direct(entree, sortie, maximum=None):
    texte, version = consignes()
    c = client()
    liste = a_faire(entree, deja_faites(sortie), maximum)
    entree_tot = sortie_tot = 0
    with open(sortie, "a", encoding="utf-8") as out:
        for n, o in enumerate(liste, 1):
            res = resultat(
                o["id"], c.messages.create(**parametres(o, texte)), version, EFFORT
            )
            if res:
                entree_tot += res["jetons_entree"]
                sortie_tot += res["jetons_sortie"]
                out.write(json.dumps(res, ensure_ascii=False) + "\n")
                out.flush()
            if n % 10 == 0:
                print(f"{n}/{len(liste)}")
    print(
        f"{len(liste)} occurrences ; jetons : {entree_tot} en entrée, {sortie_tot} en sortie ; "
        f"coût estimé {cout(MODELE, entree_tot, sortie_tot, False):.4f} $"
    )


def lot_envoyer(entree, etat, maximum=None):
    if os.path.exists(etat):
        raise SystemExit(
            f"{etat} existe déjà : un lot est peut-être en cours (lot-recuperer)."
        )
    texte, version = consignes()
    liste = a_faire(entree, deja_faites(os.environ.get("OBSERVATOIRE_DEJA")), maximum)
    if len({o["id"] for o in liste}) != len(liste):
        raise SystemExit(
            "Identifiants en double dans les occurrences : refaire l'extraction."
        )
    requetes = [
        Request(
            custom_id=o["id"],
            params=MessageCreateParamsNonStreaming(**parametres(o, texte)),
        )
        for o in liste
    ]
    lot = client().messages.batches.create(requests=requetes)
    with open(etat, "w", encoding="utf-8") as f:
        json.dump({
            "lot": lot.id, "modele": MODELE, "effort": EFFORT, "consignes": version,
            "fichier_consignes": NOM_CONSIGNES, "occurrences": len(liste),
            "envoye": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        }, f, ensure_ascii=False, indent=1)  # fmt: skip
    print(
        f"Lot {lot.id} envoyé : {len(liste)} occurrences ({lot.processing_status}). État dans {etat}."
    )


def lot_recuperer(etat, sortie):
    with open(etat, encoding="utf-8") as f:
        e = json.load(f)
    c = client()
    lot = c.messages.batches.retrieve(e["lot"])
    n = lot.request_counts
    print(
        f"Lot {lot.id} : {lot.processing_status} ; en cours {n.processing}, réussies {n.succeeded}, "
        f"erreurs {n.errored}, annulées {n.canceled}, expirées {n.expired}"
    )
    if lot.processing_status != "ended":
        return
    faites = deja_faites(sortie)
    entree_tot = sortie_tot = ecrites = 0
    echecs = []
    with open(sortie, "a", encoding="utf-8") as out:
        for r in c.messages.batches.results(lot.id):
            if r.custom_id in faites:
                continue
            if r.result.type != "succeeded":
                echecs.append(f"{r.custom_id} ({r.result.type})")
                continue
            res = resultat(
                r.custom_id, r.result.message, e["consignes"], e["effort"], lot=True
            )
            if res:
                entree_tot += res["jetons_entree"]
                sortie_tot += res["jetons_sortie"]
                out.write(json.dumps(res, ensure_ascii=False) + "\n")
                ecrites += 1
    print(
        f"{ecrites} résultats ajoutés à {sortie} ; {len(echecs)} échecs (à renvoyer avec OBSERVATOIRE_DEJA) ; "
        f"jetons : {entree_tot} en entrée, {sortie_tot} en sortie ; "
        f"coût estimé {cout(e['modele'], entree_tot, sortie_tot, True):.4f} $"
    )
    for x in echecs[:20]:
        print("  échec :", x)


if __name__ == "__main__":
    if sys.argv[1] == "lot-envoyer":
        lot_envoyer(*sys.argv[2:])
    elif sys.argv[1] == "lot-recuperer":
        lot_recuperer(*sys.argv[2:])
    else:
        direct(*sys.argv[1:])
