# C3b : lois censurées en QPC sans avoir été déférées (exploration du 10/11/2026)

Script : `explorations/c3b_lois.py` (archives CONSTIT, liste des lois promulguées du Sénat, résultats en cache de `legifrance_qpc.py` : aucune requête nouvelle à l'API). Définition : `docs/jalon2/jalon2-definitions.md`, C3b. Calculé en production le 14/11/2026 (`indicateurs/c3.py`, comparaison : `AVANCEMENT.md`, journal du 14/11), non publié.

**Correction du 10/11/2026 (même jour).** Le contrôle par échantillon de C3a (`c3a_lois.md` § 4) a corrigé la lecture des motifs, que les deux scripts partagent. Beaucoup de QPC désignent leur loi dans la phrase « Dès lors, le Conseil constitutionnel est saisi de … », qui n'était pas lue. Les dates de loi sont aussi départagées par les visas, comme dans C3a : une même loi n'est plus comptée deux fois, une fois par son numéro et une fois par sa date. Après correction : 158 lois au lieu de 135, et 45,6 % jamais déférées au lieu de 48,1 %. La définition n'a pas changé.

**Seconde correction du 10/11/2026 (contrôle par le Journal officiel, ci-dessous).** Le script rapprochait aussi les lois déférées par leur seule date de promulgation. Il prenait donc pour déférée une loi promulguée le même jour qu'une loi déférée : la loi de finances pour 2007, par exemple, a la même date que la loi de financement de la sécurité sociale pour 2007, qui avait été déférée. La date ne sert plus qu'aux lois sans numéro. Résultat : **52,5 % jamais déférées** (83 lois sur 158).

**Troisième correction du 10/11/2026 (repérage des censures, `c5_articles.md` § 2).** Le repérage des censures, commun à C1, C3 et C5, lisait parfois le motif dans un grief des requérants. Trois QPC classées « procédure » sont en fait des censures au fond (2021-895/901/902/903, 2021-912/913/914, 2026-1219). Résultat : 341 QPC, 159 lois, **52,8 % jamais déférées** (84 lois sur 159). La seule loi ajoutée, la loi n° 2020-1576 du 14 décembre 2020 de financement de la sécurité sociale pour 2021, est « jamais déférée » : le Journal officiel ne porte pas de mention de décision DC, et ni CONSTIT ni le Sénat n'en citent.

## Méthode

- **QPC retenues** : les 341 décisions QPC depuis 2010 avec au moins une censure au fond.
- **Loi d'origine, mode « citée » (ratio principal)** : la phrase de saisine ou le premier paragraphe des motifs cite la loi, par son numéro ou par sa date. Quand le passage dit « dans sa rédaction résultant de la loi … », seules ces lois sont retenues.
- **Mode « probable » (second chiffre)** : QPC « code seul », rattachées par l'historique de l'article (API Légifrance, `docs/sources/qpc_loi_origine.md`).
- **Déférée** : la loi figure par son numéro dans un élément `LOI_DEF` d'une décision DC depuis 1959, ou la colonne « Décision du CC » du Sénat est remplie. La date de promulgation ne sert qu'aux lois citées sans numéro.
- **Catégories** :
  - jamais déférée ;
  - déférée, disposition non examinée ;
  - déférée, puis censurée après un changement des circonstances. Pour ce dernier cas, le Conseil doit constater lui-même le changement (« constitue un changement des circonstances justifiant le réexamen »). Le simple rappel de la règle (« sauf changement des circonstances ») ne compte pas.

  Une loi déférée dont une disposition est ensuite censurée en QPC tombe forcément dans la deuxième ou la troisième catégorie, car la loi organique interdit de réexaminer une disposition déjà déclarée conforme, sauf changement des circonstances.

## Résultats

| | Ratio principal (lois citées) | Second chiffre (+ rattachements probables) |
|---|---|---|
| Lois censurées en QPC | 159 | 189 |
| Jamais déférées | 84 (52,8 %) | 102 (54,0 %) |
| Déférées, disposition non examinée | 69 | 81 |
| Déférées, puis changement des circonstances | 6 | 6 |

QPC sans loi rattachée : 22 (ni citée ni rattachée par l'API) ; 44 portent seulement sur une ordonnance (catégorie à part, décision du 09/11/2026), rattachées par l'API ou dont la saisine cite « dans sa rédaction issue de l'ordonnance n° … » ou un article d'ordonnance (ordonnance de 1945 sur l'enfance délinquante, code de la nationalité de 1945…).

**Par époque de la loi** (jamais déférées / lois censurées, ratio principal) :

| Époque | Jamais déférées |
|---|---|
| Avant la création du Conseil (1959) | 12 / 12 |
| 1959 – 29 octobre 1974 (saisine réservée au Président de la République, au Premier ministre et aux présidents des assemblées) | 6 / 6 |
| 1974 – 2009 | 28 / 44 (64 %) |
| Depuis 2010 | 38 / 97 (39 %) |

**Ce que montre la ventilation.** Les 18 lois antérieures à 1974 ne pouvaient pas, ou presque pas, être déférées : elles sont toutes « jamais déférées » et relèvent le chiffre global. La part est de 64 % pour les lois de 1974 à 2009 et de 39 % pour celles depuis 2010.

**Changement des circonstances** (6 lois) :
- 2001-539 et 2010-830 (2024-1097) ;
- 2009-669 (2020-841) ;
- 2011-939 et 2014-896 (2017-694, puis d'autres QPC qui citent les mêmes lois) ;
- 2016-1918 (2018-764, 2020-856).

Vérification une à une (10/11/2026) : 5 lois sur 6 sont justes.
- 2009-669 (Hadopi) et 2016-1918 : les dispositions sont déclarées conformes en DC, puis réexaminées après la décision du 5 août 2015 sur les données de connexion.
- 2001-539 et 2010-830 : deux lois organiques, donc examinées d'office, ont modifié l'ordonnance statutaire de 1958. Les dispositions sont réexaminées après la décision du 8 décembre 2023 sur le droit de se taire.
- 2011-939 : l'article 365-1 du code de procédure pénale, déclaré conforme en 2011, est réexaminé en 2017-694.
- **2014-896 est une erreur.** Dans 2017-694, cette loi n'est citée que comme la cause du changement, car elle a modifié l'article 362 et non l'article censuré. Elle relève de « déférée, disposition non examinée », par ses autres QPC (2016-569, 2019-770, 2019-791).

Cause : la mention est portée sur toutes les lois que cite la décision. En production, le rattachement aux mots censurés (API Légifrance) donnera la loi de l'article censuré, ce qui écarte ce cas. Le chiffre corrigé est de 5 lois dans cette catégorie et de 70 « déférées, disposition non examinée ». La part des « jamais déférées » ne change pas.

**En production (14/11/2026).** La cause a été corrigée autrement que prévu. Quand la décision associe chaque article à la loi de sa rédaction, seul l'article censuré compte : 2017-694 rattache l'article 365-1 à la loi 2011-939, et l'article 362 à la loi 2014-896. Le dispositif est lu en premier, puis la saisine (`donnees/qpc.py`, `lois_du_dispositif` et `lois_par_article`). Les 6 lois d'avant 1959 citées par leur seule date sont lues dans le fichier versionné `backend/donnees/referentiels/lois_anciennes.csv`. Trois sont identifiées par Légifrance (1819, 1881, 1927). Les trois autres en sont absentes et sont identifiées par leur date : la loi d'Empire de 1873 et les lois des 30 avril et 23 juin 1941. Résultat en production : 159 lois, 84 jamais déférées (52,8 %), 70 déférées dont la disposition n'avait pas été examinée, 5 après un changement des circonstances. Ce sont les chiffres corrigés ci-dessus. L'ensemble des lois et leur statut sont identiques à l'exploration, à trois écarts près, tous justifiés par le texte des décisions : 2017-664 ajoute 2016-1088, que l'exploration ne voyait pas ; 2018-744 censure les articles 8 et 9 de l'ordonnance de 1945 dans leur rédaction de 1974, et non l'article 10, qui a sa rédaction de 1951 ; la loi 2013-1278 (2020-868) était tronquée en « 2013-127 » dans l'exploration.

2013-331 constate aussi un changement des circonstances. **Correction du 11/11/2026 (relecture juridique)** : la déclaration de conformité antérieure venait de la décision **96-378 DC** du 23 juillet 1996 (loi n° 96-659), et non d'une QPC, comme l'écrivait cette note. Sans effet sur les chiffres : cette QPC ne cite pas sa loi dans la phrase de saisine et n'entre donc pas dans le ratio principal ; rattachée par l'historique des versions, la loi 96-659 sera classée « déférée ».

## Contrôle de vraisemblance

Les 29 lois depuis 2010 classées « jamais déférées » au premier décompte ont été relues par leur titre. On y trouve notamment :
- les lois de prorogation de l'état d'urgence (2015-1501, 2016-987, 2016-1767, 2017-1154) ;
- la loi renforçant la lutte contre le terrorisme de 2014 et la loi renforçant la sécurité intérieure de 2017 ;
- la loi d'urgence covid-19 du 23 mars 2020.

Ces lois sont connues pour ne pas avoir été déférées.

## Contrôle par le Journal officiel (10/11/2026)

Source indépendante (décision du porteur du 10/11/2026) : le texte de la loi au Journal officiel, lu par l'API Légifrance. Script : `explorations/c3b_jorf.py`, règles de `legifrance_api.md` respectées. 270 requêtes en tout, sur deux exécutions, réponses gardées en cache.
- **Chemin d'accès** : d'abord l'alias ELI (`/consult/eliAndAliasRedirectionTexte`). Il est refusé pour environ un tiers des lois, surtout les grosses (« L'expression à valider est fausse »). Repli : liste des lois signées ce jour-là (`/list/loda`), puis texte par son identifiant (`/consult/jorf`).
- **Critère** : une loi déférée porte, dans ses travaux préparatoires (note « (1) »), la mention « Conseil constitutionnel : Décision n° … DC ».
- **Lois contrôlées** : les 80 lois postérieures au 29 octobre 1974 classées « jamais déférées » (ratio principal et rattachements probables), plus 80 lois classées « déférées », tirées au sort comme témoins.

| | Depuis 1999 | Avant 1999 |
|---|---|---|
| Témoins déférés portant la mention | 72 / 72 | 2 / 6 lus (1 non trouvé) |
| « Jamais déférées » sans mention | 67 / 67 | 13 / 13 |

**Lecture.** Depuis 1999, la mention figure sur toutes les lois déférées contrôlées. Le critère est donc fiable, et les 67 lois « jamais déférées » de cette période sont **confirmées**. Avant 1999, le Journal officiel ne reprend pas toujours la décision dans ses travaux préparatoires : pour ces 13 lois, le contrôle ne tranche pas, et elles restent classées d'après CONSTIT et le Sénat.

C'est ce contrôle qui a fait trouver la confusion par la date (seconde correction, en tête de note).

## Limites et suites

- Les passages lus peuvent citer une loi qui n'a pas écrit la disposition censurée, quand la décision ne dit pas « dans sa rédaction résultant de » : le mode de rattachement sera conservé pour chaque cas.
- Six dates de loi anciennes (1819 à 1941) n'ont pas de numéro et comptent par leur date.
- Repérage « ordonnance seulement » vérifié le 10/11/2026 sur les 28 cas lus dans le texte : un seul faux positif (2011-200, « rédaction antérieure à l'ordonnance »), corrigé. L'écart avec les 24 cas de `qpc_loi_origine.md` vient des 19 témoins qui citent une ordonnance, que cette note ne comptait pas.
- Les décisions DC sans numéro de loi dans `LOI_DEF` (surtout avant 1974, et les règlements des assemblées) ne servent qu'aux lois citées sans numéro, par la date. Avant 1999, une loi déférée sans numéro dans `LOI_DEF` ni décision dans la liste du Sénat serait comptée « jamais déférée » : c'est le cas des 13 lois que le Journal officiel ne permet pas de trancher.
