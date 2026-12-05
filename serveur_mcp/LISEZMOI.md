# Serveur MCP de Veille démocratique

Ce serveur [MCP](https://modelcontextprotocol.io) expose les données de [Veille démocratique](https://veille-democratique.fr) aux assistants d'IA qui acceptent un connecteur MCP distant. Il fonctionne en lecture seule et sans compte. C'est une décision du porteur du 02/12/2026.

- **Adresse** : `https://veille-democratique.fr/mcp` (HTTP « streamable », POST JSON), exactement : sans `www.`, qui redirige.
- **Claude** : Paramètres → Connecteurs → Ajouter un connecteur personnalisé → coller l'adresse.
- **Données** : celles de l'API publique (`/api`), lues en local par le serveur. Il n'a accès ni à la base, ni aux secrets, ni aux fichiers de données.

## Outils

| Outil | Contenu | Adresse de l'API lue |
|---|---|---|
| `catalogue` | indicateurs publiés et jeux de faits disponibles | `/indicateurs` |
| `resultats_indicateur` | dernier calcul d'un indicateur, par période | `/indicateurs/{code}` |
| `chercher_faits` | faits sourcés d'un jeu (engagements 49.3, motions, décisions, cavaliers, ordonnances…) | liste blanche `JEUX` de `veille_mcp/serveur.py` |
| `composition` | composition de l'Assemblée ou du Sénat à une date | `/composition`, `/senat/composition` |
| `listes_de_mots` | expressions comptées dans les débats, et leurs comptes par classe | `/listes/resume`, `/listes/expressions/{adresse}` |
| `extraits` | extraits classés, par pages de 50 | `/listes/extraits` |

Chaque réponse porte :
- la source publique, l'heure de lecture et les règles de citation du skill (`skill/veille-democratique/SKILL.md`, § 5) ;
- pour les listes de mots, le rappel que le classement est automatisé.

Au-delà de 60 000 caractères, les plus longues listes sont raccourcies, et la réponse le dit (`reponse_raccourcie`).

## Sécurité

Le serveur ne fait que lire :
- aucune adresse qui écrit (propositions de mots), aucun export ;
- tout filtre est vérifié avant l'appel à l'API.

Les requêtes HTTP sont filtrées :
- en mode sans état, aucune session n'est gardée en mémoire ;
- seule la méthode POST est admise (GET ouvrirait un flux sans fin) ;
- les en-têtes `Host` et `Origin` sont contrôlés ;
- un corps de requête dépassant 64 Ko est refusé.

Une limite de débit s'ajoute à fail2ban : 30 requêtes par minute et par adresse, 240 en tout (`veille_mcp/debit.py`).

Le service systemd est très cloisonné :
- compte dédié `obs-mcp` ;
- réseau limité à 127.0.0.1 ;
- mémoire plafonnée à 150 Mo (57 Mo mesurés) ;
- filtre d'appels système et mémoire non exécutable.

## Développement

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install --no-deps -e '.[dev]'
.venv/bin/pip install pytest ruff pip-audit
.venv/bin/pytest -q && .venv/bin/ruff check . && .venv/bin/ruff format --check .
VEILLE_API_LOCALE=http://127.0.0.1:8000/api .venv/bin/python -m veille_mcp   # écoute 127.0.0.1:8100/mcp
```

Mise en service sur le VPS : `deploiement/checklist-mcp.md`.
