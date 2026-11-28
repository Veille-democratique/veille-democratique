# QPC : rattachement de la disposition censurée à sa loi d'origine (exploration du 08/11/2026)

*Pour C1 (unité « loi ») et C3b. Fichiers CONSTIT de `data/raw/constit/merged`. Rien n'est encore calculé pour le site.*

## 1. Où la décision désigne la loi

Deux passages de la décision servent :
- **la phrase de saisine** : « Elle est relative à la conformité aux droits et libertés que la Constitution garantit de l'article … » ;
- **le premier paragraphe des motifs**, depuis environ 2014 : « le Conseil constitutionnel est saisi de l'article … dans sa rédaction résultant de la loi du … ».

## 2. Résultats

Il y a 338 décisions QPC de 2010 à 2026 avec au moins une censure au fond. La loi d'origine y est désignée ainsi :

| Ce que donne la décision | Décisions |
|---|---|
| Article de code « dans sa rédaction résultant de la loi n° … » (numéro lu) | 130 |
| Article d'une loi désignée par son numéro (« article 54 de la loi n° 2009-1437 ») | 42 |
| Rédaction résultant d'une loi désignée **par sa date seulement**, dans la saisine (6) ou dans les motifs (42) | 48 |
| Ordonnance ou décret seulement | 10 |
| **Article de code sans aucune indication de rédaction** (surtout 2010-2013) | 111 |
| Phrase de saisine non trouvée | 3 |

Trois cas se distinguent :
- **Numéro lu (172 décisions, 51 %)** : le rattachement est direct, avec un contrôle par la liste des lois promulguées du Sénat.
- **Date seulement (48)** : la loi se retrouve dans la liste du Sénat par sa date, et son titre départage quand plusieurs lois ont été promulguées le même jour.
- **Code sans rédaction (111, 33 %)** : la décision ne dit pas quelle loi a écrit la disposition. Il faut l'historique des versions de l'article. Cet historique est publié par la DILA dans le fonds **LEGI** (données ouvertes, sans compte, même producteur que CONSTIT) et par l'API Légifrance (compte PISTE).

**Ordonnances (10).** Une disposition issue d'une ordonnance n'a pas été votée comme telle : faut-il la rattacher à la loi de ratification, à la loi d'habilitation, ou la classer à part ? À trancher avec le porteur.

**Limite.** La version de l'article donne la dernière loi qui a modifié **l'article**, pas forcément les mots censurés. La précision de ce rattachement devra être mesurée sur un échantillon.

**Source retenue** (décision du porteur du 09/11/2026) : API Légifrance (`docs/sources/legifrance_api.md`).

## 3. Premier essai sur l'API (09/11/2026)

Cas : 2011-174 QPC (6 octobre 2011), censure des mots « ou, à défaut, par la notoriété publique » de l'article L. 3213-2 du code de la santé publique ; la décision ne cite pas la loi d'origine.
- L'article a trois versions : 22/06/2000 → 01/08/2011, 01/08/2011 → 08/10/2011, puis depuis le 08/10/2011 (après la censure).
- Les mots censurés figurent **déjà dans la version de 2000**. Celle-ci a été créée par l'**ordonnance n° 2000-548 du 15 juin 2000** (codification à droit constant de la partie législative du code), ratifiée par la **loi n° 2002-303 du 4 mars 2002** (article 92). Les mots viennent eux-mêmes d'une loi antérieure à la codification (loi de 1990), que l'historique de l'article ne donne pas.

**Deux enseignements :**
1. La loi qui a écrit les **mots censurés** n'est pas forcément la dernière qui a modifié l'article : il faut remonter les versions tant que les mots y figurent, et retenir le texte qui a créé la plus ancienne. Le coût reste faible (une requête par version).
2. Une part des cas aboutira à une **ordonnance de codification**, et non à une loi votée ; c'est le même problème que celui des 10 QPC qui portent sur une ordonnance. Décision du porteur du 09/11/2026 : **catégorie « ordonnance » à part**, avec la loi de ratification quand elle existe, hors des séries par législature (`docs/jalon2/jalon2-definitions.md`, C3b).

## 4. Les 111 QPC « code sans rédaction » par l'API (09/11/2026)

Script : `explorations/legifrance_qpc.py` (réponses gardées dans `data/raw/legifrance/`, non versionné ; détail dans `data/raw/legifrance/resultats.csv`). 314 requêtes en tout (310 au premier passage, 4 au second), aucune erreur ; règles de `docs/sources/legifrance_api.md` respectées (1,1 s entre deux requêtes).

**Méthode.**
- Articles et mots censurés lus dans le **dispositif** (« Article 1er.- … contraires à la Constitution »).
- Version de l'article en vigueur à la date de la décision : `/consult/getArticleWithIdAndNum`, ou, pour un article abrogé depuis (que cette méthode ne trouve pas), la table des matières du code à la date de la décision (`/consult/legi/tableMatieres`, une requête par code et par date). `/search` a répondu 500 deux fois : non utilisé.
- Mots cités : on remonte les versions tant qu'ils y figurent. Article ou alinéa entier : on retient la version en vigueur (dernière modification de l'article).
- Texte retenu : celui dont le lien de création ou de modification prend effet à la date de début de la version. L'API présente ce lien de deux façons (« source » : MODIFICATION, CREATION ; « cible » : MODIFIE, CREE) ; à défaut, les liens sans date d'effet (codifications).
- Catégories : loi ; **loi de codification** (code adopté par une loi, comme le code de procédure pénale par la loi n° 57-1426) ; ordonnance (avec la loi de ratification quand l'API la donne) ; autre (décret de codification) ; non résolu.

**Résultats par décision (111).**

| Rattachement | Décisions |
|---|---|
| Au moins une loi (dont loi de codification) | 61 |
| Ordonnance seulement | 14 |
| Article d'une loi désignée par sa date (loi de 1881 sur la presse, lois de 1941…), pas un code : à traiter comme les « date seulement » (liste du Sénat) | 11 |
| Non résolu : liens de modification absents de la version (10), décret de codification (2), mots censurés absents de la version en vigueur (3), article ou code non trouvé (5), dispositif non lu (5 : code de Nouvelle-Calédonie, dispositif de forme inhabituelle, ou décision sans censure dans le dispositif) | 25 |

Par article (138 lignes) : 86 résolus, dont 67 vers une loi et 19 vers une ordonnance.

**Limites, avant toute mesure de précision.**
- Sans mots cités, la version en vigueur donne la **dernière loi qui a modifié l'article**, pas forcément celle qui a écrit la disposition censurée.
- Quand le dispositif censure des mots « par voie de conséquence », ce sont eux que l'on remonte, et non la disposition principale (cas de 2010-110).
- Ne rien publier sur cette base : voir la mesure ci-dessous.

**Correction du 09/11/2026 (avant la mesure).** Le lien de modification prend souvent effet à l'entrée en vigueur du texte, avant le début de la version quand le texte a différé son application (« (V) ») : la règle « date d'effet = début de la version » laissait 34 articles sans texte. Tous les liens de la version sont désormais gardés (ils lui sont propres), la date exacte d'abord, puis la plus récente. Après correction (sans nouvelle requête) : 97 articles résolus sur 138 (73 vers une loi, 23 vers une ordonnance).

## 5. Mesure sur les QPC témoins (09/11/2026)

**Témoins** : les 111 QPC dont la saisine cite elle-même la loi (« dans sa rédaction résultant de la loi n° … » ; les 19 autres des 130 du § 2 ne citent qu'une ordonnance ou un décret). On applique la même chaîne (dispositif → article → version en vigueur à la date de la décision → texte créateur) et on compare à la loi citée. 245 requêtes, aucune erreur. Commande : `python3 -I explorations/legifrance_qpc.py data/raw/constit/merged --temoins` (détail dans `data/raw/legifrance/temoins.csv`).

| Par décision (111) | |
|---|---|
| Concorde (au moins un article renvoie à la loi citée) | 52 |
| Diffère | 27 |
| Non résolu (surtout des articles de loi, pas de code : 20) | 30 |
| Dispositif non lu | 2 |

**Précision sur les décisions résolues : 52 / 79, soit 66 %.** C'est insuffisant pour publier.

**Cause principale.** Pour 30 des 36 articles qui diffèrent, la version en vigueur à la date de la décision est **postérieure** à la loi citée : l'article a été modifié entre la rédaction examinée par le Conseil (celle applicable au litige) et la décision. « Version en vigueur à la date de la décision » n'est donc pas la version examinée.

**Ce que la mesure ne dit pas.** La loi citée par le Conseil est celle qui a donné à l'article sa rédaction examinée, pas forcément celle qui a écrit les mots censurés (cas 2011-174, § 3). La remontée des mots, qui vise ce second objet, n'est pas mesurée par ces témoins.

## 6. Règle du porteur (09/11/2026) : version à la date de saisine, puis remontée des mots

**Décision du porteur du 09/11/2026** : la version examinée est celle en vigueur à la **date de saisine du Conseil** (lue dans « Le Conseil constitutionnel a été saisi le … »), et non au jour de la décision ; quand le dispositif cite les mots censurés, on remonte ensuite les versions tant qu'ils y figurent.

**Mesure sur les témoins** (même protocole qu'au § 5, 13 requêtes de plus). La règle n'ayant aucun paramètre à régler, elle a été fixée avant la mesure et mesurée sur tous les témoins (le partage en deux moitiés prévu n'était pas utile).

| | Jour de la décision | Date de saisine |
|---|---|---|
| Concorde | 52 | **60** |
| Diffère | 27 | 23 |
| Non résolu | 30 | 26 |
| Précision sur les décisions résolues | 66 % | **72 %** |

Dans 27 des 33 articles qui diffèrent encore, la version retenue reste postérieure à la loi citée : le Conseil juge la rédaction **applicable au litige**, souvent antérieure de plusieurs années à la saisine (77 jours en médiane entre saisine et décision). La date du litige n'est pas lisible dans la décision.

**Application aux 111 QPC** (7 requêtes de plus). Par décision : **68 vers une loi, 19 vers une ordonnance**, 11 articles de loi datée, 13 sans résultat. Par article : 98 résolus sur 138, dont 21 par remontée des mots et 77 par la version en vigueur à la date de saisine (article ou alinéa entier, sans mots cités).

**Lecture des 21 remontées de mots** (toutes, faute d'en avoir davantage ; lecture par l'agent, donc moins indépendante que les témoins) :
- **17 justes** au sens de la règle : les mots apparaissent bien dans la version retenue et pas dans la précédente, et le texte retenu est celui qui a créé cette version (par exemple 2011-192 : loi n° 2009-928 de programmation militaire ; 2012-286 et 2013-368 : loi de sauvegarde n° 2005-845 ; 2014-417 : loi de financement de la sécurité sociale pour 2014).
- **1 partielle** (2012-250) : trois passages censurés, dont un existe déjà en 2002 ; la règle « tous les mots présents » s'arrête à la loi de 2004 qui a ajouté les deux autres.
- **3 fausses** :
  - 2010-110 : seuls les mots censurés « par voie de conséquence » sont cités, la censure principale (deux alinéas entiers) n'est pas remontée ;
  - 2013-343 : version de 1982 issue d'un décret de codification validé par une loi de 1991, classée à tort « loi de codification » ;
  - 2015-506 : les mots cités ne sont pas les mots censurés (citation d'un autre passage) ; la loi trouvée n'a fait que remplacer « l'article précédent » par « l'article 56 ».
- Dans 5 des 17 cas justes, le texte trouvé est une **ordonnance de codification à droit constant** : la règle les classe à part, mais les mots viennent d'une loi plus ancienne que l'historique de l'article ne donne pas.

**Bilan.** Environ 72 % de justesse pour la version à la date de saisine (témoins) et environ 80 % pour la remontée des mots (21 cas lus). Ces rattachements restent nettement moins sûrs que ceux où la décision cite la loi.

**Usage décidé par le porteur le 09/11/2026** : ratio principal de C3b sur les seules QPC qui citent la loi ; second chiffre, à côté, avec ces rattachements marqués « rattachement probable » et leur précision (`docs/jalon2/jalon2-definitions.md`, C3b).

## 7. Production (12/11/2026)

Les règles des § 1 et 2 (loi citée par son numéro ou par sa date) sont reprises dans `backend/donnees/qpc.py` et appliquées à chaque transformation : une `DispositionCensuree` par article du dispositif et par loi citée (`decision_numero` ou `decision_date`), rangée sous la censure au fond dont le raisonnement cite l'article, à défaut sous la première (décision du porteur du 12/11/2026). Sans loi citée : `non_rattache`, en attendant le rattachement par l'historique (§ 4 à 6). Sans article lu dans le dispositif (6 décisions) : une ligne « dispositif non lu » garde la loi. Résultat identique à `explorations/c3b_lois.py`, sauf un numéro tronqué par la borne de la phrase de saisine (2020-868, « 2013-127 » : loi inexistante, refusée par la production).

**Collecte de l'historique (12/11/2026)** : les articles laissés `non_rattache` sont demandés à l'API Légifrance chaque nuit (`docs/sources/legifrance_api.md`, § 9). Mesure locale, avec les réponses déjà obtenues par l'exploration : 159 articles de code à rattacher ; 93 résolus, 12 dont les mots censurés manquent à la version en vigueur, 6 dont le code n'est pas reconnu, 7 non trouvés ou non résolus, 41 qui attendent des questions nouvelles. L'usage de ces réponses par la transformation (« rattachement probable ») vient ensuite.

**Rattachement probable en production (12/11/2026)** : la transformation relit hors ligne les réponses gardées (`donnees/legifrance.py`, mêmes règles que l'exploration) pour chaque article de code d'une QPC qui ne cite aucune loi. Texte créateur classé « loi » ou « loi (codification) » : `historique_legifrance`, avec la loi d'origine (connue, sinon créée depuis le Sénat, sinon depuis le titre, la date de signature et l'identifiant JORFTEXT donnés par Légifrance) et la réponse qui le justifie (`brut_legifrance`). Ordonnance : `historique_legifrance`, drapeau `ordonnance`, loi de ratification si l'historique en donne une. Sinon (texte « autre », code non reconnu, mots absents, réponse pas encore collectée) : `non_rattache`. Une loi citée par la décision passe toujours avant l'historique.

Mesure locale (159 articles de code) : 73 vers une loi, 30 vers une ordonnance, 20 non résolus, 6 codes non reconnus, 30 en attente de réponses. **Comparaison avec `explorations/legifrance_qpc.py`** sur les 93 articles résolus des deux côtés : 89 identiques ; les 4 autres désignent la même loi, que Légifrance titre sans numéro (« Loi - art. 44 (V) JORF 31 décembre 2002 », JORFTEXT000000781906) : la production la garde par son identifiant, sans numéro. 5 articles résolus par l'exploration sont désormais rattachés par la date que cite la décision. 14 lois ajoutées (47 lois créées pour les QPC en tout) ; indicateurs du jalon 1 identiques (938 résultats).
