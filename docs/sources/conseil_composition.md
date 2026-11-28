# Composition du Conseil constitutionnel depuis 2010 (facteur confondant de H)

Note d'exploration du 10/11/2026. Script : `explorations/conseil_composition.py` (sur les archives CONSTIT de `data/raw/constit/merged`).

## Pourquoi cette liste

Une variation de la part des lois censurées peut venir d'un changement du Conseil lui-même, et non des lois (`docs/jalon2/jalon2-definitions.md`, § 1, facteurs confondants). La liste des changements de présidence et de membres est donc publiée à côté des séries de C1 et de H, sans commentaire.

**Décision du porteur du 10/11/2026 : la composition d'abord.** Les revirements de jurisprudence attendent une source qui ne dépende pas de notre propre choix : les commentaires et bilans du Conseil, ou la relecture par un juriste. Raison : la composition est un fait daté et sourcé ; décider seul de ce qui compte comme revirement serait déjà une interprétation.

## Deux sources, croisées

1. **Les décisions elles-mêmes (source primaire).** Chaque décision DC et QPC se termine par « où siégeaient : … ». Le script en tire, pour chaque membre, la première et la dernière décision où il siège, et le président de chaque séance. Sur 1 418 décisions DC et QPC rendues depuis 2010, une seule n'a pas ce passage (2011-168 QPC).
2. **La liste officielle des membres** : https://www.conseil-constitutionnel.fr/les-membres-depuis-1959 et https://www.conseil-constitutionnel.fr/les-membres (lues le 10/11/2026). Elle donne les dates officielles de début et de fin de fonctions.

Les deux sources concordent pour tous les membres nommés. Les seuls écarts viennent de membres qui ont cessé de siéger avant la fin officielle de leurs fonctions (voir plus bas). **Ce qui compte pour H, c'est qui a siégé** : la série publiée suivra les décisions, et la date officielle sera donnée à côté.

## Présidents

| Président | Fonctions (site du Conseil) | Décisions présidées (CONSTIT, depuis 2010) |
|---|---|---|
| Jean-Louis Debré | 2007 – 2016 (du 5 mars 2007 au 4 mars 2016) | 21/01/2010 → 03/03/2016 |
| Laurent Fabius | 2016 – 2025 (du 8 mars 2016 au 7 mars 2025) | 23/03/2016 → 28/02/2025 |
| Richard Ferrand | depuis le 8 mars 2025 | 20/03/2025 → 16/10/2026 (dernière décision des archives) |

## Changements de composition

Date officielle d'entrée ou de sortie (site du Conseil), puis première ou dernière décision où le membre siège (CONSTIT).

| Date officielle | Entrées | Sorties | Première / dernière décision |
|---|---|---|---|
| 12/03/2010 (renouvellement) | Jacques Barrot, Michel Charasse, Hubert Haenel | Olivier Dutheillet de Lamothe, Pierre Joxe, Dominique Schnapper | entrées 12 et 20/05/2010 ; sorties 18 et 25/02/2010 |
| 24/07/2010 → 07/09/2010 | Claire Bazy Malaurie | Jean-Louis Pezant | 16/09/2010 ; 24/06/2010 |
| 09/03/2013 → 14/03/2013 (renouvellement) | Nicole Belloubet, Nicole Maestracci | Jacqueline de Guillenchmidt, Pierre Steinmetz ; Claire Bazy Malaurie renommée | 28/03/2013 ; 28/02/2013 |
| 03/12/2014 → 06/01/2015 | Lionel Jospin | Jacques Barrot (décédé) | 15/01/2015 ; 28/11/2014 |
| 10/08/2015 → 12/10/2015 | Jean-Jacques Hyest | Hubert Haenel (décédé) | 20/10/2015 ; 24/04/2015 |
| 04/03/2016 → 08/03/2016 (renouvellement) | Laurent Fabius, Corinne Luquiens, Michel Pinault | Jean-Louis Debré, Guy Canivet, Renaud Denoix de Saint Marc | 23/03/2016 ; 03/03/2016 |
| 22/06/2017 → 06/11/2017 | Dominique Lottin | Nicole Belloubet (nommée au Gouvernement) | 16/11/2017 ; 16/06/2017 |
| 11/03/2019 → 12/03/2019 (renouvellement) | Alain Juppé, Jacques Mézard, François Pillet | Michel Charasse, Lionel Jospin, Jean-Jacques Hyest | 21 et 22/03/2019 ; 29/06/2018 (Charasse), 22/02/2019 |
| 13/03/2022 → 14/03/2022 (renouvellement) | Jacqueline Gourault, Véronique Malbec, François Séners | Claire Bazy Malaurie, Nicole Maestracci, Dominique Lottin | 17/03/2022 ; 11/03/2022 |
| 07/03/2025 → 08/03/2025 (renouvellement) | Richard Ferrand, Philippe Bas, Laurence Vichnievsky | Laurent Fabius, Corinne Luquiens, Michel Pinault | 20/03/2025 ; 28/02 et 05/03/2025 |

Le motif d'une sortie en cours de mandat (décès, nomination au Gouvernement) est indiqué quand le site du Conseil le donne. Pour Nicole Belloubet, le motif vient de la date de sortie (22/06/2017) et reste à citer avec une source.

## Membres de droit (anciens présidents de la République)

| Membre | Fonctions (site du Conseil) | A siégé (CONSTIT, depuis 2010) |
|---|---|---|
| Valéry Giscard d'Estaing | de mai 1981 au 2 décembre 2020 | 110 décisions, jusqu'au 18/06/2020 |
| Jacques Chirac | de mai 2007 au 26 septembre 2019 | 15 décisions, du 04/02/2010 au 09/12/2010 |
| Nicolas Sarkozy | depuis mai 2012 ; « ne siège plus depuis janvier 2013 » | 8 décisions, du 29/06/2012 au 07/12/2012 |

## Écarts entre « membre » et « a siégé »

- **Michel Charasse** : membre jusqu'au 11/03/2019, dernière décision le 29/06/2018.
- **Jacques Chirac** : membre jusqu'en 2019, dernière décision en décembre 2010.
- **Valéry Giscard d'Estaing** : membre jusqu'en décembre 2020, dernière décision en juin 2020.
- **Nicolas Sarkozy** : dernière décision en décembre 2012 ; ne siège plus depuis janvier 2013.

Ces écarts changent le nombre de membres qui siègent (de 9 à 12 selon les périodes). C'est pourquoi la série suivra les décisions.

## Limites et suites

- Les revirements de jurisprudence ne sont pas listés (décision du porteur ci-dessus).
- Les noms sont rapprochés sans accents ni tirets (« François SENERS » / « SÉNERS », « BAZY MALAURIE » / « BAZY-MALAURIE »).
- **En production (14/11/2026)** : décision du porteur, les dates officielles viennent d'un fichier versionné, `backend/donnees/referentiels/membres_conseil.csv` (33 membres qui ont siégé depuis 2010, page « Les membres depuis 1959 » lue le 14/11/2026), plutôt que d'une collecte nocturne de la page. La transformation lit « où siégeaient » dans toutes les décisions DC et QPC depuis 2010 (traités et règlements compris) : table `PresenceDecision`, avec le président de la séance. Un nom absent du fichier déclenche une alerte ; l'agent met alors le fichier à jour par une PR.
- **Contrôle de la production** : 1 427 décisions depuis 2010, 1 426 avec leurs membres (12 003 présences ; seule 2011-168 QPC n'a pas le passage). Premières et dernières décisions de chaque membre identiques à l'exploration ; présidents : Debré (578 séances), Fabius (658), Ferrand (134) ; « exerçant les fonctions de Président » : Barrot (10), Jospin (31), Juppé (14). Une décision n'a pas de président de séance : 2024-1089 QPC, dont la formule omet le mot « Président » (non déduit). Les séances à 5 ou 6 membres sont réelles (17 mars 2022 : 5 membres).
