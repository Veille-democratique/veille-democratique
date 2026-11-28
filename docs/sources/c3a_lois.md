# C3a : lois jamais examinées par le Conseil (exploration du 10/11/2026)

*Définition : `docs/jalon2/jalon2-definitions.md`, § 3 (C3a). Script : `explorations/c3a_lois.py` (`python3 -I explorations/c3a_lois.py data/raw/constit/merged data/collecte/SENAT_PROMULGUEES/promulguees.csv`). Calculé en production le 14/11/2026 (`indicateurs/c3.py`) : 59,4 % ; l'écart vient de 8 lois de traités aux titres abrégés que l'exploration gardait (`AVANCEMENT.md`, journal du 14/11). Non publié.*

## 1. Méthode

- **Dénominateur** : liste des lois promulguées du Sénat depuis le 01/01/2010, soit 1 355 lois. On en retire :
  - 475 lois autorisant un traité, repérées par le titre (« autorisant la ratification / l'approbation / l'adhésion / l'accession », ou titres abrégés du Sénat : « Accord France-Allemagne… », « approbation de l'avenant… ») ; les 18 titres abrégés ont été ajoutés après le contrôle par échantillon du 10/11/2026 (§ 4) ;
  - 74 lois organiques ;
  - 1 loi constitutionnelle.

  Il reste **805 lois ordinaires**.
- **Examen en DC** : la loi figure dans l'élément `LOI_DEF` d'une décision DC de CONSTIT, **ou** la colonne « Décision du CC » du Sénat est remplie.
  - CONSTIT en donne 216, le Sénat 199, et 194 sont communes.
  - Les deux sources se complètent : 22 lois déférées ne sont signalées que par CONSTIT, comme 2010-1192 (dissimulation du visage), et 5 que par le Sénat. On retient l'union, soit 221 lois.
- **Examen en QPC** : la phrase de saisine ou le début des motifs cite la loi. On lit les trois premières phrases « est saisi de » / « porte sur » / « doit être considérée comme portant sur », car la première est souvent une phrase type, suivie de « Dès lors, le Conseil constitutionnel est saisi de … ».
  - Par son numéro (« loi n° … »).
  - Ou par sa date (« loi du … ») : la date est rattachée à la liste du Sénat. Quand plusieurs lois ont été promulguées le même jour, on départage par les mots du titre, puis par les visas de la décision (« la loi n° … du <date> »). 1 date reste non rattachée.

## 2. Résultats provisoires

| | Lois |
|---|---|
| Lois ordinaires promulguées depuis 2010 | 805 |
| Déférées en DC | 221 |
| Examinées en QPC seulement (loi citée) | 104 |
| **Jamais examinées** | **480 (59,6 %)** |

**Par année de promulgation**, la part varie de 41 % (2017) à 79 % (2024). Les années récentes sont tronquées : une loi a besoin de temps pour faire l'objet d'une QPC. L'horizon de 5 ans des définitions s'applique : seules 1 QPC pour 2024, 1 pour 2025 et 0 pour 2026.

**Par type de dossier** (jamais examinées sur lois promulguées) :

| Type | Jamais / lois |
|---|---|
| Propositions de loi | 316 / 407 (78 %) |
| Projets de loi | 143 / 320 (45 %) |
| Lois de finances rectificatives | 11 / 28 |
| Lois de règlement | 9 / 9 |
| Lois de programmation | 1 / 6 |
| Lois de finances initiales, de financement de la sécurité sociale (et rectificatives) | 0 / 35 |

## 3. Limite : les QPC qui ne citent qu'un article de code

- **Constat :** 392 des 1 099 QPC rendues depuis 2010 ne désignent aucune loi. Elles citent seulement un article de code, sans la loi qui lui a donné sa rédaction.
- **Effet :** si cet article a été écrit par une loi de 2010 ou plus tard, cette loi a bien été examinée, mais le script ne le voit pas. **59,6 % est donc une borne haute.**
- **Ordre de grandeur de l'écart :** les visas de ces décisions (« Vu la loi n° … ») citent souvent les lois qui ont modifié l'article examiné, mais aussi des lois de simple contexte. Si l'on comptait comme examinée toute loi visée par une QPC, 19 lois de plus le seraient, dont 9 par une QPC « code seul ». La part tomberait à **57,3 %**.
- **Conséquence :** le rattachement complet par l'historique des articles (API Légifrance, comme pour C3b) ne déplacerait vraisemblablement le chiffre que de quelques points. Il coûterait environ 2 000 à 3 000 requêtes, réparties sur plusieurs nuits.

## 4. Contrôle par échantillon (10/11/2026)

Méthode : 20 lois tirées au sort parmi les « jamais examinées » (`--echantillon --graine N`). Chaque loi est cherchée dans le texte intégral de toutes les décisions DC et QPC depuis 2010, par son numéro, ou par sa date quand aucune autre loi n'a été promulguée le même jour. Puis on lit chaque passage trouvé.

**Les deux premiers tirages ont trouvé des défauts de lecture, corrigés aussitôt.** Les chiffres du § 2 et ceux de C3b (`c3b_lois.md`) tiennent compte de ces corrections. Chaque tirage qui a servi à corriger a été écarté de la mesure.

| Tirage | Défaut trouvé | Correction |
|---|---|---|
| graine 2034 | 2016-597 cite la loi de 2011 sur la Corse dans le premier motif, mais la lecture s'arrêtait au point de « L. 4424-9 » | fin de phrase = point suivi d'un numéro de paragraphe ou d'une majuscule ; dates départagées aussi par les visas |
| graine 2035 | 2024-1104 : la première phrase « doit être considérée comme portant sur les dispositions applicables au litige » est une phrase type ; la loi est dans la phrase suivante (« Dès lors, le Conseil constitutionnel est saisi de … ») | lecture des trois premières phrases de ce type |
| graine 2036 | deux traités dans le périmètre (2011-2 « Accord France-Allemagne… », 2016-482 « autorisant l'accession… ») | 18 titres abrégés de traités exclus, comme le veut la définition |

**Mesure (graine 2037, règles figées) :**
- 19 lois sur 20 n'ont été examinées par aucune décision. Elles n'apparaissent nulle part, ou seulement dans les visas, ou dans une décision qui porte sur une autre loi ;
- 1 loi, celle de 2011 sur la bioéthique, a vraisemblablement été examinée par la QPC 2012-249, qui ne cite qu'un article du code de la santé publique. C'est l'effet « code seul » déjà décrit au § 3 : il confirme que le chiffre est une borne haute.

Soit 19/20, intervalle de Wilson à 95 % : 76 % à 99 %.

Un cas voisin a été vu dans le tirage 2036 : 2013-303 et 2013-315 examinent l'article 60 d'une loi de 2010 « tel que modifié par » la loi n° 2012-281. La règle de la définition ne compte que la loi citée, si bien que la loi de 2012 reste « jamais examinée ». Le rattachement par l'API en production traitera ce cas.

## 5. Points de contrôle restants

- Loi de ratification d'ordonnance quand une QPC porte sur l'ordonnance : chemin d'examen non compté, à vérifier.
- Écart de numéro du Sénat (« 2026-95 » pour 2026-975), déjà signalé (`axe_c_2010.md`, § 1).
