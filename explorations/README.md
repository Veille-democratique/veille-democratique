# Explorations

Scripts autonomes, lancés sur le poste avec les archives de `data/` (jamais sur le VPS). Ils ont servi à
étudier une source ou à fixer une règle avant sa reprise par le serveur (`backend/donnees/`, `backend/listes/`).
Les documents de méthode les citent pour que chaque chiffre reste reproductible : **aucun n'est supprimé**,
même quand sa règle est passée en production. Lancer avec `python3 -I` ; style : `ruff` à 110 caractères.

Inventaire du 11/12/2026 (lot 3 du jalon 5, tri des explorations).

## 1. Encore en service

| Script | Rôle |
|---|---|
| `cr_an_html.py` | Comptes rendus de l'Assemblée des 13e et 14e législatures (pages HTML), débats depuis 2010 |
| `cr_senat.py` | Occurrences des listes dans les comptes rendus du Sénat |
| `cr_listes.py` | Occurrences des listes et familles à l'Assemblée, échantillon de référence |
| `cr_classer.py` | Classement automatisé des occurrences (API Batch) |
| `cr_reception.py` | Taux de base de la réception en séance (D4) |
| `cr_indicateurs.py` | Calculs I1, I3, I4 sur le corpus classé |
| `cr_sources.py` | Liste et empreintes des archives utilisées (`sources.json`) |
| `cr_fusionner.py` | Réunion des fichiers de l'Assemblée et du Sénat avant l'envoi |
| `cr_propositions.py` | Propositions du formulaire « Proposer un mot », lues par la revue de nuit |

Les huit premiers sont appelés par la chaîne hebdomadaire `deploiement/poste/jalon3-hebdo.sh`.

## 2. Règle reprise en production (script gardé comme référence)

| Script | Repris dans | Document |
|---|---|---|
| `axe_c_censures.py` | `donnees/censures.py` | `docs/sources/` (axe C) |
| `censures_reperage_mesure.py` | mesure du repérage des censures | `docs/sources/censures_reperage.md` |
| `c3a_lois.py` | C3a | `docs/sources/c3a_lois.md` |
| `c3b_lois.py`, `c3b_jorf.py` | C3b et son contrôle par le JO | `docs/sources/c3b_lois.md` |
| `c5_articles.py` | `donnees/c5.py` | `docs/sources/c5_articles.md` |
| `legifrance_qpc.py` | `donnees/qpc.py` | `docs/sources/legifrance_api.md` |
| `tables_cc.py`, `correspondance_tables_cc.py` | `donnees/tables_cc.py` (C1) | `docs/sources/` |
| `conseil_composition.py` | composition du Conseil | `docs/sources/` |
| `lois_promulguees.py`, `sessions_composition.py` | lois promulguées, sessions, composition de l'Assemblée | `docs/sources/` |
| `an_historique_49.py` | historique du 49.3 depuis 1958 | `docs/synthese/sources.md`, fiche 5 |
| `ce_dissolutions.py`, `jorf_dissolutions.py` | dissolutions administratives | `docs/synthese/sources.md`, fiche 1 |
| `jorf_ordonnances.py` | ordonnances de l'article 38 | `docs/synthese/sources.md` |
| `jorf_regimes_exception.py` | régimes d'exception | `docs/synthese/sources.md`, fiche 3 |

## 3. Études ponctuelles (résultat consigné dans un document)

| Script | Objet |
|---|---|
| `an_engagements_motions.py`, `an_motions_scrutins.py` | premiers essais sur le 49.3 et les motions de censure (jalon 1) |
| `constit_decisions_dc.py` | premier essai sur les décisions DC (jalon 1) |
| `constit_chose_jugee.py` | dispositions censurées puis adoptées de nouveau (`docs/synthese/sources.md`, fiche 4) |
| `cr_mots.py` | première exploration des comptes rendus (jalon 3) |
| `jorf_profondeur.py` | profondeur du fonds JORF (`docs/synthese/sources.md`, fiche 6) |
| `jorf_actes_structurants.py` | volume des actes structurants (`docs/synthese/refonte-analyse.md`, § 8) |
| `cedh_violations_par_etat.py` | ligne d'un État dans les tableaux annuels de la Cour européenne des droits de l'homme (`docs/synthese/etude-sources-europeennes.md`, § 6 ter) |
