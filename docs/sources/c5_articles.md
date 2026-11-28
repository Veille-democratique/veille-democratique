# C5 : décompte des cavaliers par article de la loi déférée (exploration du 09/11/2026)

*Définition : `docs/jalon2/jalon2-definitions.md`, § 4 (unité : l'article de la loi déférée visé par la censure). Script : `explorations/c5_articles.py`. Décisions DC 2010-2026 (lois ordinaires et organiques). Rien n'est encore calculé pour le site.*

**Correction du 11/11/2026 (revue de nuit n° 9, puis correction le jour même) : sous-comptage.** Quand la conclusion ne cite aucun article, la désignation n'était lue que dans les 3 000 derniers caractères avant le motif. Or certaines décisions enchaînent jusqu'à quinze cavaliers avant une seule conclusion, et les premiers articles n'étaient pas comptés : 2026-903 DC en compte 25 au dispositif et selon le cabinet Robert & Associés, nous 11 ; 2025-896 DC en compte 12, nous 6. Les échantillons n'affichaient que les 2 500 derniers caractères de chaque paragraphe : ils jugeaient la justesse des articles retenus, **pas la complétude**, et la mesure de la graine 2036 (30/30) n'est pas valable. **Corrigé** : la désignation est lue dans tout le passage depuis la fin de la censure précédente (§ 2, « Lecture complète du passage »). C5 passe à **755 articles distincts au lieu de 677**, et la graine 2037, lue en entier, donne 28 paragraphes justes et complets sur 29.

## 1. Méthode

- Paragraphes de censure classés « cavalier », « cavalier financier » ou « entonnoir » par `axe_c_censures.py` : **236** (235 avant le 10/11/2026).
- Articles lus d'abord dans la **conclusion** (« il s'ensuit que les articles 7 et 10 ont été adoptés… »), à défaut dans toute la désignation qui précède le dernier énoncé du motif, puis aussi dans les 3 000 caractères qui précèdent le paragraphe découpé (lecture complète depuis le 11/11/2026, § 2).
- **Borne** (correction du 10/11/2026, revue n° 7) : ces deux lectures s'arrêtent à la fin de la censure précédente (« adoptées selon une procédure contraire à la Constitution », « sont donc contraires… »). Sans cette borne, un paragraphe dont la conclusion ne cite aucun article reprenait les articles du paragraphe de censure d'avant.
- Sont écartés : les citations entre guillemets (dont l'article 45 de la Constitution), les numéros suivis d'un autre texte (« de la Constitution », « du code », « du projet de loi »…), les phrases qui résument les griefs des requérants ou décrivent le projet initial.
- Ne sont gardés que les articles que le **dispositif** déclare contraires à la Constitution.
- Le motif est relu dans le dernier énoncé, quand il est proche de la conclusion : un paragraphe peut écarter un cavalier puis censurer pour l'entonnoir (5 paragraphes reclassés en « entonnoir », tous à raison).
- Compte final : couples (décision, article) distincts.

## 2. Échantillons de contrôle (lecture par l'agent)

Les règles ont été écrites sur un premier échantillon, puis mesurées sur des échantillons tirés hors de ceux déjà lus, pour ne pas régler la méthode sur ce qui la mesure.

| Échantillon | Usage | Paragraphes justes |
|---|---|---|
| graine 2030 (30) | écriture des règles | 27 / 30 |
| graine 2031 (30, hors des précédents) | première mesure | **26 / 30 (87 %)** |
| graine 2032 (30, hors des 60 précédents) | mesure après corrections | **environ 25 / 30 (83 %)** |
| graine 2033 (30, hors des 90 précédents : 10 entonnoirs, 20 autres) | mesure après la borne du 10/11/2026 | **27 / 30 (90 %)**, dont 10 entonnoirs sur 10 |
| graine 2034 (30, hors des 120 précédents) | mesure de la règle « article cité pour comparaison » | **26 / 30 (87 %, marge de Wilson 70 – 95 %)** |
| graine 2035 (30, hors des 150 précédents) | mesure de la borne « elles lui sont donc contraires » | **27 / 30 (90 %, marge de Wilson 74 – 97 %)** |
| graine 2036 (30, hors des 180 précédents) | mesure du repérage corrigé en amont | ~~30 / 30~~ **non valable** (revue n° 9 du 11/11/2026) : au plus 29 / 30, car le paragraphe de 2025-896 manque 6 cavaliers sur 12 ; la complétude n'était pas jugée |
| graine 2037 (les 29 jamais lus, **lus en entier**) | mesure de la lecture complète du passage : justesse **et complétude** | **28 / 29 (97 %, marge de Wilson 83 – 99 %)** |

**Erreurs restantes** (graine 2032) :
- **numéros d'articles du projet initial** pris pour des articles de la loi : « avec celles … de son article 14 … et de son article 17 » (2023-854, 2023-863). Le recoupement avec le dispositif ne les écarte pas quand la loi déférée a aussi un article censuré sous ce numéro ;
- **paragraphes qui ne sont pas des censures pour cavalier** : une censure pour incompétence négative (2011-642) et un considérant de principe sur la sincérité des débats (2016-745), classés à tort par le repérage en amont ;
- un article de trop venu de la lecture en amont (2018-769).

**Erreurs restantes** (graine 2033), toutes du même type : un **article cité pour comparaison** pris pour un article censuré, quand le dispositif censure aussi un article de ce numéro :
- article du texte initial (« ni avec l'article 1er du texte initial … ni avec son article 3 », 2020-801) ;
- autre article de la loi elle-même (« avec celles précitées de l'article 14 de la loi », 2023-863) ;
- article de code introduit par la loi (« un nouvel article 59 duovicies au sein du code des douanes », 2026-901).

**Erreur trouvée par la revue n° 7 (10/11/2026)** : la lecture en amont débordait sur la censure précédente, si bien que 43 articles étaient comptés dans deux catégories (surtout « cavalier » et « entonnoir »). La ligne de contrôle ne comptait que les articles présents dans les trois catégories à la fois ; elle compte désormais les intersections deux à deux. Ces erreurs n'étaient pas visibles dans les échantillons, où l'entonnoir était rare : d'où le tirage de 10 entonnoirs dans la graine 2033.

**Règle « article cité pour comparaison » (10/11/2026).** Écrite sur les trois erreurs de la graine 2033, puis mesurée sur la graine 2034, jamais lue. Un numéro d'article n'est pas compté :
- quand il suit « avec » dans la même proposition (« ne présentent pas de lien, même indirect, avec celles de l'article 4 du projet de loi initial », « ni avec son article 3 ») ;
- quand il désigne un article de code introduit par la loi (« un nouvel article 59 duovicies au sein du code des douanes ») ou un article du texte initial ;
- quand la phrase décrit le texte initial à l'imparfait (« Son article 1er instaurait … »).

Effet sur les 235 paragraphes : 24 paragraphes lisent moins d'articles, et 8 changent d'articles retenus. Le plus souvent, l'article retiré est compté par un autre paragraphe, où il est lui-même un cavalier, et le total ne bouge pas (2023-863 : 33 articles avant comme après, et 32 chez B. Fargeaud). Deux paragraphes étaient faux dans un sens qui comptait : 2025-886 retenait l'article 4 au lieu de l'article 15, et 2020-801 retenait les articles 1er et 3. Les articles retenus à tort sont censurés au fond par la même décision, mais ce ne sont pas des cavaliers. Dans la graine 2034, la règle s'applique à 5 paragraphes, chaque fois à raison.

**Erreurs restantes** (graine 2034), aucune du type « comparaison » :
- **borne de la censure précédente** : la formule « elles lui sont donc contraires », ou « lui est donc contraire », n'est pas reconnue comme fin de censure. Le paragraphe reprend alors l'article de la censure d'avant (2016-732, articles 48 et 50 ; 2023-855, article 49, qui est lui-même un cavalier) ;
- **paragraphe qui n'est pas une censure** : grief tiré de l'article 45 rejeté (2011-635). Les articles 38 et 49, censurés au fond, sont alors comptés comme des cavaliers ;
- **article manqué** : 2025-874, article 177 (procédure et place en loi de finances), où aucun article n'est retenu.

**Borne complétée (10/11/2026).** Elle a été écrite sur les deux erreurs de borne de la graine 2034, puis mesurée sur la graine 2035, jamais lue. Deux formules ferment désormais la censure précédente : « elles lui sont donc contraires » (ou « il lui est donc contraire »), et la phrase « Il en va de même, par voie de conséquence, … » qui la prolonge. Effet : 661 articles distincts au lieu de 662, car l'article 50 de 2016-732 n'est plus compté comme cavalier. Dans la graine 2035, la borne joue dans 3 paragraphes, chaque fois à raison.

**Erreurs restantes** (graine 2035) :
- **liste de comparaison coupée par une virgule** : « avec celles précitées de l'article 9 du projet de loi initial, celles de l'article 11 qui … et celles de l'article 14 » (2023-863). La règle « avec » s'arrête à la virgule, et les articles 11 et 14 du texte initial sont retenus ;
- **numéro d'article de code collé à un tiret** : « l'article 11-4 de la loi n° 88 227 » est lu comme l'article 11 de la loi déférée (2012-662) ;
- **paragraphe qui n'est pas une censure pour cavalier** : une censure au fond pour atteinte au droit à un procès équitable (2022-846, article 10), comme 2011-635 dans la graine 2034.

Le dernier type d'erreur vient du repérage en amont (`axe_c_censures.py`), et non du décompte par article. Il est commun à toutes les mesures depuis la graine 2032.

**Repérage corrigé en amont (10/11/2026).** Les règles ont été écrites sur les erreurs de repérage des graines 2034 et 2035 (2011-635, 2022-846), puis mesurées sur la graine 2036, jamais lue. Le motif d'une censure est désormais lu sans trois sortes de passages :
- la citation de l'article 45 de la Constitution (« … dès lors qu'il présente un lien, même indirect, avec le texte déposé ») ;
- le lien reconnu (« ne peuvent être regardées comme dépourvues de lien, même indirect ») ;
- les griefs des requérants (« soutiennent que cet article aurait été introduit … selon une procédure contraire ») et les griefs écartés (« le grief tiré de ce que … doit être écarté »).

La formule « ne présente(nt) pas de lien avec », sans « même indirect », compte aussi comme cavalier. Elle était employée jusqu'en 2014 et n'était reconnue jusqu'ici que par la citation de l'article 45. « ne trouvent donc pas leur place » et « ne relèvent pas davantage d'une des autres catégories » comptent comme cavalier financier.

Effet, relu décision par décision sur les 18 censures qui changent :
- 4 censures passent de « procédure » à « cavalier » (2011-640, 2011-641, 2013-665, 2014-691). Au solde, 398 articles sont comptés comme cavaliers législatifs au lieu de 382 ;
- 4 fausses censures disparaissent, car le grief était écarté : 2011-635 et 2016-739, classées « cavalier », et deux en 2014-708, classées « procédure » ;
- 9 censures passent à « fond » : 2016-745 (deux), 2019-796, 2020-801, 2021-895/901/902/903 QPC, 2021-912/913/914 QPC, 2022-846 (article 10), 2024-866 et 2026-1219 QPC. Elles entrent dans C1 et sortent de C5 ou de « procédure » ;
- 1 censure passe de « cavalier » à « entonnoir » (2016-741, paragraphe III de l'article 82).

Une première version de la règle perdait deux cavaliers financiers, dont la formule passait par un grief retiré (2021-832, 2021-833) : la liste des formules a été complétée avant la mesure.

Le contrôle externe tient : 36 cavaliers législatifs pour 2016-745 DC, 23 pour 2018-771 DC, 33 pour 2023-863 DC (36, 23 et 32 chez B. Fargeaud).

**Paragraphes déjà lus.** Les tirages se faisaient par position dans la liste des paragraphes, qui change dès que le repérage est corrigé. Les 180 paragraphes lus (graines 2030 à 2035) sont donc listés, avec la fin de leur segment, dans `docs/sources/c5_paragraphes_lus.csv`. La clé de 150 caractères prévue d'abord confondait des paragraphes d'une même décision, qui finissent par la même formule ; elle est de 500 caractères. Après la correction, 177 des 180 paragraphes lus sont retrouvés par leur clé ; les 3 autres sont les fausses censures retirées (2016-739, 2011-635, 2022-846). Les 59 paragraphes sans clé lue sont les 55 jamais lus et les 4 cavaliers retrouvés : aucun paragraphe déjà lu n'a été relu dans la graine 2036.

Le décompte de chaque paragraphe a ensuite peu d'effet sur le total, qui compte chaque article une seule fois : un article cité à tort dans un paragraphe peut être un vrai cavalier relevé dans un autre.

**Lecture complète du passage (11/11/2026).** Trois changements, écrits sur des erreurs trouvées par le contrôle externe et par la relecture des articles ajoutés, puis mesurés sur la graine 2037 :
- la désignation est lue dans **tout le passage** qui précède le dernier énoncé du motif, depuis la fin de la censure précédente, et non plus dans ses 3 000 derniers caractères ; de même pour la lecture en amont ;
- cette lecture plus longue atteint la description du projet initial. Elle retenait les articles 33 et 44 de 2019-794 DC, censurés au fond, à cause de « Enfin, les articles 31 à 50, composant le titre V, rassemblaient … ». La règle de description du texte initial couvre donc aussi une phrase dont l'article est le sujet d'un verbe à l'imparfait, avec ou sans apposition ;
- la lecture en amont retrouvait le début du paragraphe par ses 200 premiers caractères. Or ce début peut être une formule répétée (« les dispositions adoptées en méconnaissance de la règle de procédure relative au contenu des lois de finances »), et le script lisait alors l'amont du premier paragraphe de ce type. Le paragraphe est désormais cherché en entier. C'est la cause de l'article 177 de 2025-874 manqué (graine 2034), et d'un article de 2023-862 (199).

Effet : **78 articles ajoutés, aucun retiré**. Chacun a été relu dans la phrase qui le désigne (« L'article 9 de la loi déférée vise à … », « Considérant que l'article 16 … ») ; tous sont des cavaliers du paragraphe qui les compte. Décisions les plus touchées : 2020-807 (+19, soit 26 : tout le dispositif), 2026-903 (+14, soit 25 comme publié), 2011-640 (+11), 2019-796 (+7), 2021-825 (+7), 2025-896 (+6, soit 12 comme dans la décision), 2021-832 (+5), 2023-848 (+4). Un article de plus est compté dans deux catégories : l'article 47 de 2011-640, dont certains alinéas sont des cavaliers et d'autres des entonnoirs, ce qui est juste.

**Graine 2037** : tirée parmi les 29 paragraphes jamais lus (les 30 de la graine 2036 sont ajoutés à la liste des paragraphes lus, puis les 29 de la graine 2037 : les 236 paragraphes actuels ont désormais tous été lus (239 lignes, dont 3 fausses censures retirées depuis)), affichés **en entier**, avec les articles du dispositif et ceux que retiennent les autres paragraphes de la décision, pour juger aussi que rien ne manque. 28 sont justes et complets. Le faux reprend une erreur déjà connue (liste de comparaison coupée par une virgule) : 2023-863 retient l'article 6, cité comme article du projet initial (« de son article 6 relatif à la carte de séjour “talent” »). L'article 6 de la loi est un cavalier relevé par un autre paragraphe, et le total ne change pas. **Limite** : la plupart de ces 29 paragraphes ne citent qu'un ou deux articles ; six seulement en enchaînent plusieurs (2017-758, 2021-832, 2016-741, 2018-772, 2026-904, 2026-915), là où l'erreur corrigée jouait. Le contrôle externe complète donc la mesure.

**Contrôle externe automatique** (`TEMOINS` dans le script, lancé à chaque exécution) : décomptes publiés comparés aux nôtres. Les 8 concordent depuis le 15/11/2026 (avant : 7 sur 8, 2023-863 comptait 33 articles, et 32 chez B. Fargeaud ; voir « Liste de comparaison » plus bas). Sur l'ancienne version du script, il signale bien 2026-903 (11 au lieu de 25) et l'article 177 de 2025-874.

| Décision | Source | Publié | Nous |
|---|---|---|---|
| 2016-745 DC | B. Fargeaud, JP blog, 12/02/2024 | 36 cavaliers législatifs | 36 |
| 2018-771 DC | B. Fargeaud | 23 | 23 |
| 2023-863 DC | B. Fargeaud | 32 | 32 (33 avant le 15/11/2026) |
| 2025-874 DC | LCP, 13/02/2025 | 9 cavaliers financiers (liste) et l'article 108 (entonnoir) | les mêmes |
| 2025-876 DC | résultat de recherche, non lu en entier | 11 | 11 |
| 2026-903 DC | Robert & Associés | 25 | 25 |
| 2026-915 DC | résultat de recherche, non lu en entier | articles 10, 18, 26, 41, 65 | les mêmes |

## 3. Résultats provisoires (après la lecture complète du passage, 11/11/2026)

| Catégorie | Articles distincts (décision, article) | Avant la lecture complète | Avant le repérage corrigé | Avant la borne complétée | Avant la règle « comparaison » | Avant la première borne |
|---|---|---|---|---|---|---|
| Cavaliers législatifs | 463 | 398 | 382 | 383 | 389 | 409 |
| Cavaliers financiers ou sociaux | 232 | 218 | 218 | 218 | 218 | 229 |
| Entonnoir | 69 | 69 | 69 | 69 | 69 | 100 |
| **Toutes catégories** | **755** | 677 | 661 | 662 | 668 | 695 |

**9 articles restent comptés dans deux catégories** : 7 dans 2016-741 DC, où la phrase des requérants qui cite tous les articles contestés énonce le motif et est donc gardée, 1 dans 2019-795 DC, et l'article 47 de 2011-640 DC, à raison (voir plus haut).

**Contrôle externe** : 8 décomptes publiés sur 8 retrouvés (tableau au § 2).

**Liste de comparaison coupée par des virgules (15/11/2026, revue de nuit n° 13).** Cette erreur était connue depuis les graines 2035 et 2037. Elle est devenue visible en ligne avec la mise en ligne du jalon 2 : le site affichait 33 cavaliers pour la loi « immigration », et le Conseil en annonce 32. Au paragraphe 85 de 2023-863, le texte dit « pas de lien, même indirect, avec celles précitées de l'article 9 du projet de loi initial, celles de l'article 11 … et celles de l'article 14 ». La règle « avec » s'arrêtait à la virgule, si bien que l'article 14 du projet initial était lu comme l'article 14 de la loi, censuré au fond par la même décision. **Règle** : dans la même phrase, tout article cité après « lien … avec » est un terme de la comparaison (exploration, puis production, `REGLES_VERSION` 2026-11-15). **Mesure** sur les 236 paragraphes : 5 paragraphes lisent moins d'articles, et 3 changent d'articles retenus.
- 2023-863 perd l'article 14, qui n'est pas un cavalier.
- 2023-854 perd l'article 14, cité comme article du projet initial.
- Deux autres paragraphes de 2023-863 cessent de retenir les articles 6 et 11 du projet initial ; ce sont des cavaliers relevés par d'autres paragraphes, et ils restent comptés.

Total : 462 cavaliers législatifs au lieu de 463, 754 articles distincts au lieu de 755. Indicateur C5 : un article de moins en 2023-2024 (16e législature : 120 au lieu de 121).

**Chiffres provisoires** : environ 3 % de paragraphes faux dans la dernière mesure (marge de Wilson 1 – 17 %), avec un effet presque nul sur le total ; les mesures précédentes, qui ne jugeaient pas la complétude, donnaient 10 à 15 %. Ne rien publier avant la relecture juridique et la production du jalon 2.
