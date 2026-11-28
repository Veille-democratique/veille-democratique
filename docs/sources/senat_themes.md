# Thèmes des lois (Sénat, data.senat.fr) : exploration du 06/11/2026

*Objectif (porteur, 06/11/2026) : classer les lois par sujet **automatiquement**, sans tâche manuelle, à partir d'une source sourcée. Point de départ : leurs-votes.fr (Bon Pote) classe les votes en 11 sujets, mais **à la main** (journalistes, plusieurs mois) et avec un cadrage éditorial (« Taxer les ultra-riches »…), contraire au principe de neutralité.*

## Constats

- **Assemblée nationale** : le champ `indexation.themes` des dossiers législatifs n'est rempli pour **aucun** des 11 209 dossiers des 15e à 17e législatures (quelques dossiers anciens seulement).
- **Sénat, `promulguees.csv`** (https://data.senat.fr/data/dosleg/promulguees.csv ; 1,3 Mo, ISO-8859-1, séparateur `;`, mis à jour chaque nuit : `Last-Modified` du 06/11/2026 à 02:28 UTC ; pas de MD5 publié) : une ligne par loi promulguée (4 339), avec **numéro de la loi** (rattachement exact à notre table `Loi`), titre, adresse du dossier au Sénat, décision du Conseil constitutionnel, et **thèmes**.
- **Couverture : 617 de nos 618 lois** promulguées pendant les 15e à 17e législatures (la seule absente, 2026-975, venait d'être promulguée) ; toutes natures (ordinaires, organiques, finances, financement de la sécurité sociale, traités).
- **Vocabulaire** : une trentaine de thèmes institutionnels et neutres (« Société », « Justice », « Environnement », « Police et sécurité », « Budget », « Économie et finances, fiscalité »…) ; 515 lois sur 618 ont plusieurs thèmes. Exemples : loi RIPOST (2026-798) : « Police et sécurité, Société » ; loi Climat et résilience (2021-1104) : « Environnement » ; loi immigration (2024-42) : « Affaires étrangères et coopération, Famille, Police et sécurité, Société, Travail ».
- **Piège de lecture** : les thèmes sont séparés par « , » mais trois thèmes contiennent eux-mêmes une virgule (« Économie et finances, fiscalité », « PME, commerce et artisanat », « Recherche, sciences et techniques ») ; règle : un morceau qui commence par une minuscule prolonge le thème précédent.
- **Licence** : licence de data.senat.fr reprenant les termes de la Licence ouverte (réutilisation libre avec mention de la source).

## Ce que cela permettrait (sans tâche manuelle)

- Collecte quotidienne du fichier (petite, avec date de publication et empreinte calculée), thèmes rattachés par numéro de loi, affichés comme « thèmes attribués par le Sénat » (source citée).
- **Filtre par thème** des lois et des décisions du Conseil constitutionnel (et des 49.3 par le texte concerné), et une **entrée par thème** dans la recherche.
- Lien vers le dossier du Sénat pour chaque loi (traçabilité supplémentaire).
