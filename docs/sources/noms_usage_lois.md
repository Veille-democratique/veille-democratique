# Noms d'usage des lois (« loi RIPOST », « loi immigration ») : exploration du 06/11/2026

*Objectif (porteur, 06/11/2026) : permettre de chercher une loi par son nom d'usage, qui ne figure dans aucune source primaire. Exploration avant décision ; aucun code dans le site.*

## Constats

| Source | Ce qu'elle apporte | Limites constatées |
|---|---|---|
| **Wikidata** (CC0) | Propriété **P464 (NOR)** : rattachement sûr avec notre table `Loi` (champ `nor`) ; alias en français (ex. « loi Sempastous », « loi Perben II ») | **Couverture très faible** : 946 éléments avec un NOR, dont 96 avec un alias ; **41 de nos 608 lois** promulguées depuis 2017 retrouvées ; la loi Climat et résilience (2021-1104) n'a pas d'alias |
| **Wikipédia (fr)** | Les **pages de redirection** sont des alias de fait : « Loi Climat et résilience », « Loi Darmanin », « Projet de loi française sur l'immigration »… | Recherche par numéro peu fiable (« loi n° 2021-1104 » renvoie à l'article « Zéro artificialisation nette ») ; rattachement à vérifier (numéro de la loi cité dans l'article) ; redirections parfois parasites (page de brouillon d'un utilisateur) ; licence CC BY-SA (citer la source) |
| **GDELT** (index d'actualités) | Titres, liens et dates d'articles de presse, sans récupérer le contenu des sites | API d'articles limitée aux **3 derniers mois** (l'historique demande BigQuery, payant au-delà d'un quota) ; **limite d'une requête toutes les 5 secondes**, refus immédiat constaté |
| **Presse (sites)** | Source naturelle des noms d'usage | Récupération automatique du contenu exclue (droit voisin des éditeurs de presse, conditions d'utilisation, articles payants) ; Google Actualités interdit l'interrogation automatique ; ambiguïtés (« loi immigration » de 2018 et de 2024) |

## Recommandation de l'agent

1. **Proposition automatique depuis Wikipédia** : pour chaque loi, chercher l'article par son titre officiel, **ne retenir que si l'article cite le numéro de la loi**, puis relever ses redirections (filtrer les pages d'utilisateur) ; Wikidata en complément quand le NOR correspond.
2. **Ajout manuel** par le porteur, avec un lien de preuve (article de presse, vie-publique.fr), pour les noms absents de Wikipédia (ex. « loi RIPOST », récente).
3. **File de validation** dans l'administration Django : chaque nom proposé avec sa source ; seuls les noms validés deviennent cherchables, affichés comme « nom d'usage (source) », séparés du titre officiel (traçabilité, cadrage).
4. **Moteur de recherche dans PostgreSQL** (plein texte en français, insensible aux accents, tolérant aux fautes) sur titres officiels, numéros de loi et de décision, noms d'usage validés.
5. Presse automatisée (GDELT) : **non retenue pour l'historique** ; éventuellement plus tard pour détecter les noms d'usage des **nouvelles** lois (fenêtre de 3 mois), à faible débit.
