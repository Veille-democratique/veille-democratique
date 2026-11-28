# Repérage des censures : correction du 11/11/2026

*Correction des règles de lecture qui repèrent les censures dans les motifs des décisions du Conseil constitutionnel (`explorations/axe_c_censures.py`, repris à l'identique dans `backend/donnees/censures.py`, `REGLES_VERSION = "2026-11-11"`). Ce sont des règles de lecture, pas une définition d'indicateur : la définition d'une censure reste celle de `docs/jalon2/jalon2-definitions.md`. Mesure reproductible : `python3 -I explorations/censures_reperage_mesure.py data/raw/constit/merged --tirage 2041 40`. Verdicts de lecture : `docs/sources/censures_reperage_lus.csv`.*

## 1. D'où vient le problème

En préparant C1, 74 censures au fond repérées dans des décisions couvertes par les tables du Conseil n'apparaissaient pas dans ces tables. L'agent en a lu 30, tirées au hasard (graine 2040). Seules 13 étaient de vraies censures. Les 17 autres se partageaient en deux groupes :
- **8 fausses censures**, des phrases qui contiennent « contraire à la Constitution » sans être une censure :
  - négations (« elle n'entraîne donc pas de rupture d'égalité contraire à la Constitution », « aucune de ces dispositions n'est contraire ») ;
  - griefs des requérants (« ils estiment également contraire », « selon la requérante, … entraînerait une différence de traitement contraire ») ;
  - rappels d'une décision antérieure (« le Conseil constitutionnel a donc déclaré ») ;
  - citation de l'article 11 de la Constitution (« sans être contraire à la Constitution ») ;
- **9 doublons**, des phrases qui redisent la censure précédente :
  - après un cavalier ou une irrégularité de procédure (« Elles ont donc été adoptées selon une procédure contraire à la Constitution. Par conséquent, … l'article 30 … est contraire à la Constitution ») ;
  - récapitulatifs brefs (« il résulte de ce qui précède que … doivent être déclarés contraires »).

Ces erreurs gonflaient C1 : elles comptaient comme des censures au fond, en famille 7 (« aucune famille », la norme n'étant pas lisible) pour la plupart.

## 2. Méthode : écrire sur un lot, mesurer sur d'autres

Pour ne pas régler la règle sur l'échantillon qui la mesure :
1. **Règles écrites sur les 30 cas lus** (graine 2040).
2. **Mesure sur les 44 autres**, lus en entier sans avoir servi à écrire les règles. Résultat de cette première version : les 27 vraies censures sont toutes gardées, et 10 des 17 erreurs sont écartées. Les 7 erreurs restantes sont surtout d'autres formes de griefs (« il demande au Conseil constitutionnel de déclarer contraires », « elle en conclut que », « les requérants soutiennent que » coupé par la référence « L. 621-15 »).
3. **Deuxième version** écrite à partir de ces 7 cas, plus générale :
   - formules de demande et de conclusion des requérants ;
   - négation « ne doit pas conduire à juger … contraire » ;
   - fin de phrase qui ne coupe plus après une initiale (« L. », « L.O. ») ;
   - doublon après l'énoncé seul de la méconnaissance (« une atteinte contraire à la Constitution ; que, par suite, l'article … est contraire »).
4. **Toutes les censures que la règle écarte sur le corpus entier ont été lues** (38 sur 1 397 décisions) : les 33 déjà lues et les 5 autres. La lecture a montré que deux règles de la première écriture étaient trop larges. Elles écartaient deux vraies censures : « s'il serait loisible au législateur » (2025-875) et « la commission … estime » dans une disposition citée (2010-611). Ces règles ont été resserrées : le conditionnel n'est plus cherché que près de la conclusion, et « estiment » seulement avec un sujet du côté des requérants. Après correction, les 38 censures écartées sont toutes de fausses censures ou des doublons.
5. **Mesure finale sur un échantillon neuf** : 40 censures tirées parmi les 918 de la nouvelle règle (graine 2041), lues en entier.

## 3. Résultats

| Lot | Lu | Juste après correction |
|---|---|---|
| Graine 2040 (règles écrites sur ce lot) | 30 | 30 |
| 44 autres censures absentes des tables (première mesure, puis 2e version) | 44 | 43 |
| Censures écartées sur tout le corpus | 38 | 38 (toutes fausses ou doublons) |
| **Échantillon neuf, graine 2041** | **40** | **39 (Wilson 95 % : 87 – 99,6 %)** |

L'erreur restante est la même dans les deux lots, et elle est connue : un récapitulatif placé après un long raisonnement redit une censure déjà comptée (2012-282 QPC, « il résulte de tout ce qui précède que l'article L. 120-1 … doit être déclaré contraire »). La règle des doublons ne regarde que les récapitulatifs brefs (moins de 300 caractères depuis la conclusion précédente). L'étendre demanderait de comparer les dispositions désignées, ce qui n'est pas fait.

**Effet sur le corpus** (lois ordinaires et organiques, QPC, depuis 2010) :

| Motif | Règles du 10/11 | Règles du 11/11 |
|---|---|---|
| Fond | 699 | 661 |
| Cavalier | 121 | 121 |
| Cavalier financier | 84 | 84 |
| Procédure : entonnoir | 31 | 31 |
| Procédure | 21 | 21 |

Seules les censures au fond changent (38 de moins). C5, qui compte les articles des cavaliers, n'est pas touché. Le code de production donne exactement le même résultat que l'exploration sur les 1 417 décisions lues (0 écart).

## 4. Limites connues

- **Récapitulatif long** : voir ci-dessus (1 cas sur 40 dans l'échantillon neuf).
- **Complétude** : cette correction ne fait qu'écarter des censures, elle n'en ajoute aucune. Une censure manquée reste manquée. Par exemple, dans 2014-703 DC, la phrase « ces dispositions sont contraires à la Constitution » est écartée parce que « une telle participation n'est pas prévue » figure juste avant. La censure est retrouvée à la phrase suivante (« les mots … doivent être déclarés contraires »), mais le cas montre que la négation proche peut faire manquer une censure. La comparaison avec les tables du Conseil, prévue pour C1, mesurera ce manque.

## 5. Contrôle par le bilan statistique du Conseil (12/11/2026)

Le bilan statistique du Conseil au 30/06/2026 compte 1 091 décisions QPC depuis le 1er mars 2010 (conformité 697, non-conformité partielle 79, non-conformité totale 269, autres 46) ; la base de l'observatoire en comptait 1 086. Comparaison année par année : seules 2017 (−6) et 2022 (+1) diffèrent. L'écart s'explique entièrement :

- **6 décisions absentes du fonds CONSTIT de la DILA** (fonds global du 13/07/2025 et tous les incréments collectés) : 2016-613 QPC (conformité), 2017-663 QPC (non-conformité totale), 2017-664 QPC (non-conformité partielle), 2017-665 QPC (conformité sous réserve), 2017-666 QPC (conformité), 2017-670 QPC (non-conformité totale, effet différé). Elles sont publiées sur le site du Conseil. **3 censures au fond manquaient donc à C1.** Décision du porteur du 12/11/2026 : collecter chaque nuit, depuis le site du Conseil, les décisions de sa liste absentes de CONSTIT ; fait le même jour (`docs/sources/site_cc.md`), avec en plus la décision 2022-847 DC (loi de finances pour 2023), absente elle aussi : la base compte alors 1 091 QPC jusqu'au 30/06/2026, comme le bilan.
- **1 décision publiée deux fois dans CONSTIT** : 2022-5813 AN QPC (CONSTEXT000046216504 et CONSTEXT000047955984, ECLI écrits différemment). La transformation n'en garde plus qu'une, le plus ancien identifiant (compteur `decisions_doublons_constit`).
- **Catégories** : le Conseil range les 7 « non-conformités de date à date » parmi les non-conformités, et les autres solutions (non-lieu, rejet, rectification…) en « autres » : 54 − 7 − 1 doublon = 46, comme le bilan.

**Non-conformité de date à date** (décision du porteur du 12/11/2026 : comptée comme censure au fond dans C1). Le repérage en manquait 2 sur 7 : 2016-595 et 2017-692 écrivent « déclaré conforme à la Constitution avant le …, puis contraire à celle-ci à compter de cette date ». Règle ajoutée le 12/11/2026 (exploration, puis production, `REGLES_VERSION` 2026-11-12) : « contraire à celle-ci » conclut une censure, et la moitié « conforme » de la même phrase ne borne pas son raisonnement. Mesure sur les 1 397 décisions DC et QPC depuis 2010 : seules ces 2 décisions changent. Classement : 2017-692 par les tables (famille 3, égalité devant la loi) ; 2016-595 reste en classement provisoire, son passage le plus proche dans les tables concluant à la conformité, et les règles de lecture la rangent en famille 6 alors que les tables placent la méconnaissance sous la Charte de l'environnement (famille 5) : **erreur connue**, laissée telle quelle (corriger la règle pour un seul cas reviendrait à l'ajuster au résultat). Indicateurs du jalon 1 inchangés (938 résultats identiques).

## 6. Le mot « irrecevable » (15/11/2026, revue de nuit n° 13)

**Erreur.** La règle du motif « procédure » contenait `irrecevab`, cherché dans tout le raisonnement de la censure. Or ce raisonnement décrit d'abord la disposition examinée, ou la procédure suivie devant le Conseil :
- « toute nouvelle demande … est déclarée irrecevable » (2023-863 DC, article 14) ;
- « rend irrecevable … l'exception de nullité » (2021-900 QPC) ;
- « les conclusions aux fins d'irrecevabilité de cette intervention sont rejetées » (2019-774 et 2024-1105 QPC).

Ces censures au fond étaient donc classées « procédure ». Elles manquaient à C1, à H et à C3b, ainsi qu'aux listes en ligne.

**Mesure** sur les 1 418 décisions DC et QPC depuis 2010 : 9 censures étaient classées « procédure » par ce seul mot. Elles ont toutes été relues, et toutes sont des censures au fond :
- 2010-611 DC (plainte des justiciables contre un magistrat) ;
- 2010-15/23 QPC et 2011-190 QPC (droits de la partie civile, procès équitable) ;
- 2019-774 QPC ;
- 2021-900 QPC (purge des nullités, droit à un recours effectif) ;
- 2023-863 DC (article 14) ;
- 2024-1105 QPC ;
- 2025-1149 QPC (exceptions de nullité, droits de la défense).

Aucune vraie censure pour un motif de procédure ne dépendait de ce mot : l'irrecevabilité financière reste reconnue par « article 40 de la Constitution ».

**Règle** : `irrecevab` est retiré (exploration, puis production, `REGLES_VERSION` 2026-11-15). Les 9 censures passent au fond, et aucune autre ne change. Le code de production donne le même résultat que l'exploration sur les 1 418 décisions (0 écart).

**Effet sur les indicateurs** (calcul complet en local) :
- C1 et H sont inchangés : les lois visées par ces QPC sont antérieures à la 13e législature, ou n'ont pas été retrouvées ;
- C3b gagne une loi censurée (époque 1974-2009) et deux QPC sans loi rattachée ;
- les listes « lois censurées en QPC » gagnent ces décisions.
