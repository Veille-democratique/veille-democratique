# Site du Conseil constitutionnel : plan du site, tables et décisions absentes de CONSTIT

*Note du 12/11/2026. Code : `backend/collecte/site_cc.py` (collecte), `backend/donnees/site_cc.py` (lecture d'une page de décision) ; tests : `backend/tests/test_site_cc.py`.*

## 1. Pourquoi

Le contrôle par le bilan statistique du Conseil (`censures_reperage.md`, § 5) a montré que le fonds CONSTIT de la DILA ne contient pas toutes les décisions : 6 QPC de 2016-2017 (dont 3 censures au fond) et la décision **2022-847 DC du 29 décembre 2022 (loi de finances pour 2023)**, aucune présente dans le fonds global ni dans les incréments. Décision du porteur du 12/11/2026 : collecter ces décisions sur le site du Conseil, automatiquement, et laisser CONSTIT faire foi dès qu'il les publie.

## 2. robots.txt du Conseil (lu le 12/11/2026)

Il interdit aux robots, notamment, `/les-decisions/annee/`, `/les-decisions/type/`, `/les-decisions/tables-analytiques/`, `/recherche/` et les paramètres `page=` et `items_per_page=` des pages de recherche ; il désigne son plan du site (`Sitemap: https://www.conseil-constitutionnel.fr/sitemap.xml`). La collecte des tables lisait jusqu'ici, une fois par nuit, la page `/les-decisions/tables-analytiques`.

**Décision du porteur du 12/11/2026** : passer par le plan du site, que le robots.txt désigne lui-même aux robots ; si le résultat n'est pas satisfaisant, écrire au Conseil. Les pages lues sont toutes autorisées : plan du site (index et ses 9 pages, adresses `sitemap.xml?page=N` données par l'index), pages « actualités » des tables, pages `/decision/…`, fichiers PDF.

## 3. Règles de la collecte

- **Plan du site** : lu chaque nuit (10 requêtes), une requête à la fois, au moins 2 s d'intervalle, client identifié (adresse de l'observatoire).
- **Décisions** : les pages `/decision/AAAA/…(QPC|DC).htm` depuis 2010 sont comparées aux décisions de la base (numéros des décisions jointes compris) ; chaque page absente est lue une seule fois (au plus 50 par nuit) et gardée comme brut (source `CC_DECISIONS`). Une page illisible n'est pas gardée : la collecte passe en échec (courriel) et la page est redemandée la nuit suivante. Le plan liste aussi les décisions récentes que la DILA n'a pas encore publiées : elles sont lues de même, et remplacées par CONSTIT quand il les publie.
- **Tables** : adresses des tables 2010-2024 déjà intégrées, gardées dans le code (`TABLES_CONNUES` : les pages « actualités » ne remontent qu'à 2018) ; tables nouvelles repérées par les pages « actualités » du plan du site dont l'adresse contient « tables-analytiques », lues une fois chacune ; pour une même année, l'adresse du dépôt le plus récent (`files/AAAA-MM`) l'emporte.

## 4. Lecture d'une page de décision

Champs lus dans le bloc principal de la page (les décisions affichées en marge ont leur propre solution) : titre (`<h1>` : numéro, nature, date), « solution normalisée », titre complet, texte de la décision (bloc « contenu original »), ECLI (fin du texte). Une DC reçoit la nature qualifiée de CONSTIT d'après le titre du texte (DC03 loi organique, DC04 loi, DC02 résolution, DC01 traité). La page ne donne pas le numéro de la loi déférée : il est cherché par le titre, parmi les lois promulguées dans le mois qui suit (loi unique exigée, correction publiée dans « Sources et corrections »).

**Contrôle** (12/11/2026) : sur trois décisions présentes dans CONSTIT et sur le site (2011-635 DC, 2012-280 QPC, 2020-843 QPC), mêmes numéro, date, solution et ECLI, et mêmes censures repérées. Les titres récents écrivent la date avec des espaces insécables (2026-1228 QPC), pris en compte.

## 5. Effet (base locale, 12/11/2026)

- 10 pages gardées : les 6 QPC de 2016-2017, 2022-847 DC et 3 QPC d'octobre 2026 pas encore dans CONSTIT.
- QPC rendues du 1er mars 2010 au 30 juin 2026 : **1 091, comme le bilan du Conseil**.
- Censures au fond : 666 (dont 2017-663 et 2017-664, famille 3 par les tables, et 2017-670, famille 1). 2022-847 DC : 1 conclusion de cavalier financier (7 articles), loi déférée 2022-1726 retrouvée par son titre.
- **Jalon 1, indicateur 3 corrigé** : la 16e législature compte une loi déférée de plus (29 au lieu de 28) et une non-conformité partielle de plus (19 au lieu de 18) ; part des censures : 65,5 % des lois déférées (au lieu de 64,3 %), 19,4 % des lois promulguées (au lieu de 18,4 %). Mêmes changements pour l'année 2022-2023 et la session ordinaire 2022-2023. Aucun autre résultat du jalon 1 ne change.

## Membres depuis 1959 (05/12/2026)

Étude des nominations (`docs/synthese/etude-nominations-conseil.md`). Source `CC_MEMBRES` :
- page « Les membres depuis 1959 » (`/les-membres-depuis-1959`, non interdite par le robots.txt), lue **chaque nuit** (une requête, environ 226 Ko) : un bloc par membre (« En fonction du … au … », « Nommé le … par … », observation) ;
- fiche de chaque membre (`/membres/…`, adresses lues dans le plan du site), lue **une seule fois**, au même rythme que les décisions (une requête toutes les 2 s, au plus 100 par nuit). Lecture du 05/12/2026 : 92 fiches (3,8 Mo), toutes avec un parcours ;
- rubriques gardées telles que le Conseil les écrit : « Formation », « Carrière », « Décorations et distinctions », « Œuvres »… ; seules **10 fiches sur 92** découpent la carrière en sous-rubriques (« Mandats parlementaires », « Fonctions gouvernementales »…), les autres ont une seule liste « Carrière » ;
- une seule ligne par membre : un membre nommé deux fois (Louis Joxe : 1977 en remplacement, 1980 pour un mandat complet) garde la première date ; le texte de la page (« puis le 12 février 1980 ») est conservé tel quel ;
- personne qui exerçait l'autorité : `backend/donnees/referentiels/autorites_nomination.csv` (années des pages de l'Élysée, du Sénat et de l'Assemblée, lues le 05/12/2026). Recoupé avec les 41 fiches qui nomment elles-mêmes l'autorité : aucun écart (deux lignes portent sur une autre nomination : présidence du Conseil d'Yves Guéna en 2000, second mandat de Louis Joxe en 1980).
