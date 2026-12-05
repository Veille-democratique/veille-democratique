---
name: veille-democratique
description: Interroger les données de Veille démocratique (veille-democratique.fr), site citoyen non officiel d'indicateurs sourcés sur le Parlement français et le Conseil constitutionnel - engagements de responsabilité (49.3), motions de censure, décisions DC et QPC, lois censurées, cavaliers législatifs, expressions comptées dans les débats de l'Assemblée et du Sénat. À utiliser pour toute question chiffrée sur ces sujets, avant de répondre de mémoire, et pour citer correctement ces chiffres.
---

# Veille démocratique : interroger les données

*Skill publié avec le code du site (licence AGPL v3) ; données sous Licence ouverte 2.0. Pour l'installer dans Claude Code : copier ce dossier dans `~/.claude/skills/` (ou dans `.claude/skills/` d'un projet).*

[Veille démocratique](https://veille-democratique.fr) est un site **citoyen et non officiel**, sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel. Il calcule des indicateurs à partir des données ouvertes de l'Assemblée nationale, du Sénat, de la DILA (Légifrance, CONSTIT) et du Conseil constitutionnel, selon des méthodes publiées et versionnées. Chaque donnée renvoie à sa source primaire.

## 1. Principe : un script plutôt que des appels un par un

L'API est publique, en lecture seule, en JSON et sans clé : `https://veille-democratique.fr/api`. Pour une question qui demande plusieurs données, écrire **un seul petit script** qui fait les appels, filtre et calcule, puis n'afficher que le résultat utile. Pour un gros volume, préférer les exports CSV à une suite de requêtes.

- Description complète des adresses (OpenAPI) : `https://veille-democratique.fr/api/openapi.json` ; présentation pour les modèles : `https://veille-democratique.fr/llms.txt`.
- **Serveur MCP** : si l'assistant accepte un connecteur MCP distant, ajouter `https://veille-democratique.fr/mcp` (adresse exacte, sans `www.`, sans compte) donne six outils en lecture seule sur la même API (`catalogue`, `resultats_indicateur`, `chercher_faits`, `composition`, `listes_de_mots`, `extraits`), sans script à écrire ; limite de 30 requêtes par minute. Les règles de citation (§ 5) s'appliquent de la même façon.
- **Pas de rafales** : une requête à la fois, avec une pause d'une seconde entre deux. Le serveur est partagé et bloque les clients trop rapides.
- Pas de parcours systématique des combinaisons de filtres : les exports donnent tout d'un coup.

```python
import json, time, urllib.request

BASE = "https://veille-democratique.fr/api"

def api(chemin):
    time.sleep(1)  # politesse : jamais de rafale
    requete = urllib.request.Request(BASE + chemin, headers={"User-Agent": "agent-veille-democratique"})
    with urllib.request.urlopen(requete, timeout=30) as r:
        return json.load(r)

i1 = api("/indicateurs/I1?periode_type=legislature&periode=17")
total = next(v for v in i1["valeurs"] if v["ventilation"] == "total")
print(f"49.3 sous la 17e législature : {total['numerateur']} (calcul du {i1['date_calcul'][:10]})")
```

## 2. Les indicateurs

`GET /api/indicateurs` donne le catalogue à jour, avec le texte de chaque méthode. Codes publiés au 28/11/2026 : `I1` (49.3), `I2` (motions de censure), `I3` (décisions DC), `H` (lois censurées pour atteinte aux droits et libertés), `C1` (censures au fond par famille de normes), `C3a` (lois jamais examinées), `C3b` (lois censurées en QPC sans contrôle préalable), `C5` (cavaliers législatifs), `FC` (facteurs confondants de H). Page de méthode : `https://veille-democratique.fr/methode/{code en minuscules}`.

`GET /api/indicateurs/{code}` renvoie le dernier calcul :

- `definition` (méthode, version), `date_calcul`, `collectes` (fichiers sources utilisés, avec leur date) ;
- `valeurs` : une ligne par période et par ventilation, avec `valeur`, `numerateur`, `denominateur`, et selon les cas `borne_basse`, `borne_haute`, `incomplet`.

Filtres : `periode_type` (`legislature`, `annee_parlementaire`, `session`, `legislature_annee`, `legislature_session`) et `periode` (`17`, `2024-2025`, `17/2024-2025`, `17/2024-2025/ordinaire`). Lire les ventilations disponibles avant de choisir : par exemple, pour `I2`, `deposees`, `votees`, `adoptees`, et leur détail par alinéa de l'article 49.

Export : `GET /api/export/indicateurs/{code}.csv` (UTF-8, séparateur « ; »).

## 3. Le détail des faits

| Adresse | Contenu | Filtres |
|---|---|---|
| `/api/engagements` | engagements 49.3 : date, texte, lecture, lois, motions déposées, source | `legislature`, `annee`, `session` |
| `/api/motions` | motions de censure : dépôt, alinéa, statut, scrutin, rattachement | `legislature`, `alinea` |
| `/api/decisions` | décisions DC : numéro, ECLI, date, nature, issue, loi | `legislature`, `nature`, `issue` |
| `/api/droits-et-libertes/lois`, `…/lois-jamais-examinees`, `…/lois-censurees-qpc` | lois des indicateurs H, C3a, C3b | voir OpenAPI |
| `/api/conseil-constitutionnel/cavaliers` | décisions et articles censurés comme cavaliers (C5) | voir OpenAPI |
| `/api/composition`, `/api/senat/composition`, `/api/conseil/membres` | composition des assemblées et du Conseil | — |
| `/api/corrections`, `/api/collectes` | corrections publiées, dates des collectes | — |

Exports complets : `/api/export/engagements.csv`, `/api/export/motions.csv`, `/api/export/decisions.csv`.

## 4. Les listes de mots (partie moins factuelle)

Des expressions (« gouvernement des juges », « anti-France », familles de termes concurrents…) sont comptées dans les comptes rendus de la séance publique depuis juin 2017. Chaque occurrence est **classée par un modèle de langue** (emploi, mise à distance, hors sujet, indécis), avec une justification publiée : c'est une interprétation automatisée, à présenter comme telle.

- `/api/listes/resume` : toutes les listes, avec leurs comptes par classe ;
- `/api/listes/expressions/{adresse}` : une expression (adresse en minuscules et tirets, par exemple `gouvernement-des-juges`), par législature et par année ;
- `/api/listes/extraits?liste={adresse de la liste}` : extraits classés, par pages de 50 (`page` de 1 à 10 000) ;
- `/api/listes/registre` : registre daté des expressions, inscrites avant d'être comptées ;
- Sénat : ajouter le paramètre `chambre=senat`. Assemblée par défaut.

Export : `/api/listes/export/occurrences.csv`.

## 5. Citer correctement (obligatoire)

1. Nommer la source : « Veille démocratique, site citoyen non officiel », avec l'adresse de la page ou de l'API et la **date du calcul** (`date_calcul`) ; renvoyer à la page de méthode.
2. Reprendre les chiffres **tels qu'ils sont publiés**, avec leurs bornes et la mention `incomplet` quand elles existent ; ne pas arrondir au point de changer le sens.
3. **Ne jamais prêter au site une interprétation**, une comparaison ou un jugement (« record », « dérive »…) : le site publie des faits et sa méthode, pas de conclusion. Si vous interprétez, dites que c'est votre lecture.
4. Listes de mots : ne compter que les **emplois** (classe `emploi`) ; rappeler que le classement est automatisé et que les comptes ne valent que pour l'hémicycle (un plancher, pas un reflet du débat public) ; **ne jamais additionner l'Assemblée et le Sénat** ; ce n'est ni un jugement sur les orateurs ni un verdict.
5. Pour une erreur constatée dans les données : la signaler à contact@veille-democratique.fr ; les corrections sont datées sur la page « Sources et corrections ».
