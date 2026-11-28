# Tables analytiques du Conseil constitutionnel (exploration du 08/11/2026)

*Source retenue pour la norme méconnue de C1 (décision du porteur du 08/11/2026, `docs/jalon2/jalon2-definitions.md`, v0.5). Script : `explorations/tables_cc.py` (`python3 -I explorations/tables_cc.py data/raw/tables_cc data/raw/constit/merged`). Rien n'est encore calculé pour le site.*

## 1. Fichiers

- Page : https://www.conseil-constitutionnel.fr/les-decisions/tables-analytiques (interdite aux robots par le robots.txt du Conseil : la collecte ne la lit plus depuis le 12/11/2026, `docs/sources/site_cc.md`). Un PDF par année (2009 à 2024 ; celui de 2018 est nommé `201810_tables.pdf`) et un PDF cumulé 1958-2024 (40 Mo), à jour au 31/12/2024.
- Téléchargés le 08/11/2026 dans `data/raw/tables_cc/` (non versionné, 1 à 7 Mo par année), convertis par `pdftotext -layout` : le texte s'extrait proprement.
- **Réutilisation** (mentions légales du site) : textes « librement reproductibles », sous réserve de la « citation explicite du site http://www.conseil-constitutionnel.fr comme source des données reproduites » et de ne pas les altérer. Pas de licence ouverte nommée : compatible avec notre principe de traçabilité (lien et mention de la source à chaque fait).

## 2. Forme d'une entrée

Chaque entrée reproduit **le texte du raisonnement** du Conseil, rangé sous une rubrique de son plan de classement, et se termine par sa référence. Exemple (2024, rubrique « 4.14.6.1 Droit de se taire ») :

> « … les dispositions contestées méconnaissent les exigences de l'article 9 de la Déclaration de 1789. Par conséquent, elles doivent être déclarées contraires à la Constitution. (2024-1108 QPC, 18 octobre 2024, paragr. 7 à 12, JORF n°0249 du 19 octobre 2024, texte n° 68) »

Un même passage peut figurer sous plusieurs rubriques. Les tables classent aussi les points de procédure et les effets de la décision (« Abrogation reportée dans le temps », « Contrôle de l'erreur manifeste »…) : ces rubriques ne désignent pas une norme et seront ignorées.

## 3. Rattachement aux censures

11 137 entrées découpées pour 2010-2024. Pour les 609 censures au fond repérées par `axe_c_censures.py` (DC des lois ordinaires et organiques, et QPC, jusqu'au 31/12/2024) :

| | Censures |
|---|---|
| Décision présente dans les tables | 607 |
| Texte de la censure retrouvé dans au moins une entrée | 534 (88 %) |
| … sous 1 rubrique | 337 |
| … sous 2 rubriques ou plus | 197 |

**Méthode.** Comparaison par suites de 6 mots, dans les deux sens : la fin du raisonnement se retrouve dans l'entrée, ou la fin de l'entrée dans le raisonnement. Les tables s'arrêtent souvent sur la phrase qui nomme la norme et omettent « par suite… contraire à la Constitution ». Les numéros de paragraphe et « Considérant que » sont ignorés.

**Non retrouvées (75).** Ce sont surtout des censures par voie de conséquence (« par coordination… »), qui n'ont pas de texte propre et reprendront la rubrique de la censure dont elles découlent, et des passages que les tables ne reprennent pas.

## 4. Plan de classement

- Les **numéros** des rubriques changent d'une année à l'autre : chaque table annuelle ne garde que les rubriques utilisées. Par exemple, « Liberté individuelle » est 4.13 en 2010 et 4.14 en 2017. Les **intitulés** sont stables.
- La table de correspondance doit donc se faire **par intitulé** (chemin d'intitulés de la rubrique), pas par numéro. Certains PDF espacent les lettres des intitulés (« POUV OI R R É G L E M E NT A I R E ») : la comparaison se fait sans espaces et en majuscules. Le titre de premier niveau n'est pas lu de façon régulière selon les années ; la correspondance s'appuie sur les niveaux 2 et suivants.
- Titres de premier niveau : normes constitutionnelles ; normes organiques ; normes législatives et réglementaires ; droits et libertés ; égalité ; finances publiques ; élections ; Président de la République et Gouvernement ; Parlement ; Conseil constitutionnel et contentieux des normes ; juridictions et autorité judiciaire ; organisation décentralisée de la République ; autorités indépendantes ; réserves d'interprétation.
- Le titre « Droits et libertés » se divise par droit : dignité, vie familiale normale, propriété, droits des travailleurs, autres droits sociaux, environnement, étrangers et asile, liberté individuelle, liberté personnelle, expression et communication, association, conscience, enseignement, libertés économiques, principes de droit pénal et de procédure pénale, laïcité, fraternité, intérêt supérieur de l'enfant, etc.

**Projet de correspondance** (à arrêter avec le porteur, et relecture par un juriste souhaitée) :

| Intitulés du Conseil | Famille |
|---|---|
| Droits et libertés : dignité, vie privée, vie familiale normale, liberté individuelle, liberté personnelle, expression et communication, association, conscience et opinion, enseignement, étrangers et droit d'asile, laïcité, fraternité | 1 |
| Droits et libertés : principes de droit pénal et de procédure pénale ; garanties juridictionnelles (droits de la défense, recours, procès équitable) ; juridictions et autorité judiciaire (impartialité, indépendance) | 2 |
| Égalité (devant la loi, la justice, les charges publiques, les emplois publics) | 3 |
| Droits et libertés : propriété, libertés économiques ; garantie des droits au sens de la sécurité juridique | 4 |
| Droits et libertés : droits des travailleurs, autres droits sociaux, environnement, intérêt supérieur de l'enfant | 5 |
| Normes législatives et réglementaires (incompétence négative, intelligibilité, portée normative) ; normes organiques ; finances publiques ; Parlement ; Président et Gouvernement ; organisation décentralisée ; autorités indépendantes | 6 |
| Conseil constitutionnel et contentieux des normes ; réserves d'interprétation ; effets des décisions | ignorées (ce ne sont pas des normes) |

Points à trancher :
- ~~les élections~~ : décision du porteur du 08/11/2026, classement selon ce qui est protégé (égalité entre électeurs ou candidats en 3, droit de suffrage en 1, organisation des élections en 6) ; 15 censures sur 534 concernées ;
- le titre « **Normes constitutionnelles** », qui range parfois un passage par article (Déclaration, Préambule) : article par article, avec la même table que les règles ;
- l'**incompétence négative** affectant un droit : le Conseil range souvent le passage à la fois sous « Normes législatives » et sous le droit affecté. Les deux rubriques donnent la famille principale et une famille secondaire, ce qui rejoint la règle du 08/11/2026.

## 5. Projet de table de correspondance (08/11/2026)

Fichier : `backend/donnees/referentiels/correspondance_tables_cc.csv`, une ligne par chemin d'intitulés, du niveau 2 vers le bas. La ligne la plus précise l'emporte. Mesure : `explorations/correspondance_tables_cc.py`. Le projet doit être validé par le porteur ; rien n'est calculé pour le site. Choix confirmés par le porteur le 08/11/2026 : indépendance de la justice et statut des magistrats en famille 2 (garanties pour le justiciable, dans H) ; qualité de la loi en famille 6, comme l'incompétence négative ; objectifs de valeur constitutionnelle ignorés (ils justifient une limite aux droits), sauf l'intelligibilité de la loi.

| Censures rattachées aux tables (2010-2024) | Nombre |
|---|---|
| Une seule famille de droit (1 à 5) | 409 |
| Organisation seule (famille 6) | 84 |
| **Deux familles de droit différentes** | **21 (4 %)** |
| Rubriques toutes ignorées (procédure, effets de la décision) | 20 |

Le fichier couvre toutes les rubriques rencontrées. Pour les 21 censures à deux familles de droit, la famille principale des règles de lecture est l'une des deux dans 16 cas.

**Accord avec les échantillons étiquetés par l'agent.** Le champ couvre les censures de 2010 à 2024 rattachées aux tables, hors cas « ? » et fausses censures. La famille des tables figure parmi les familles de l'agent :
- échantillon 1 : 69 cas sur 74, avec 1 désaccord et 4 censures à deux familles de droit ;
- échantillon 2 : 61 cas sur 70, avec 3 désaccords, 3 censures à deux familles de droit et 3 sans famille dans les tables.

**Relecture des désaccords (08/11/2026).** Une erreur du fichier a été corrigée : « Examen de la constitutionnalité » (méthode de contrôle du Conseil) était rangé en famille 6 par un intitulé tronqué ; la rubrique est désormais ignorée, sans effet sur les comptes. Sur les 4 désaccords :
- 3 donnent raison aux tables :
  - 2016-543 QPC : le Conseil range la censure sous le droit au recours, alors que l'agent l'avait lue comme vie privée ;
  - 2021-910 QPC : l'équilibre des droits des parties relève de l'égalité devant la justice (famille 3), selon les définitions ;
  - 2013-685 DC, article 96 : liberté d'entreprendre et précision de la loi, selon le Conseil ;
- 1 donne raison à l'agent. En 2012-282 QPC, la censure est conclue par « il résulte de tout ce qui précède », et le rattachement a retenu un passage voisin qui ne censure pas (« ne portent aucune atteinte à la liberté d'expression ») au lieu de l'article 7 de la Charte de l'environnement ;

**Point à corriger avant le calcul** : écarter du rattachement les entrées des tables qui concluent à l'absence de méconnaissance (« ne méconnaît pas », « n'a pas méconnu », « ne portent aucune atteinte »). La règle sera écrite, puis mesurée sur un nouvel échantillon tiré au hasard, et non sur ces deux échantillons.

### Troisième mesure : classement par les tables (08/11/2026)

**Règle ajoutée**, commitée avant le tirage : les entrées des tables dont la dernière phrase conclut à l'absence de méconnaissance (« ne méconnaît pas », « n'a pas méconnu », « ne portent aucune atteinte », « doit être écarté »…) sont écartées du rattachement. Censures rattachées : 525 au lieu de 534.

**Tirage.** 100 censures de 2010-2024 rattachées aux tables (graine 2028, toutes celles déjà vues exclues : il en restait 181), classées par l'agent à l'aveugle sur l'extrait, sans voir le classement des tables. Fichier : `docs/sources/axe_c_echantillon_c1_v3.csv`.

| Résultat | Nombre |
|---|---|
| Fausses censures (cavalier financier, effets dans le temps) | 2 |
| Indéterminables sur l'extrait (« exigences précitées ») | 8 |
| **Censures évaluables** | **90** |
| Famille principale des tables identique à celle de l'agent | **85 (94 %, marge d'environ ± 5 points)** |
| Famille des tables parmi les secondaires de l'agent | 2 |
| Désaccord | 3 |
| Appartenance à H identique | 88 (98 %) |

**Écarts.**
- 2023-1065 QPC : les tables ne rangent la censure que sous l'incompétence négative (famille 6), alors que la conclusion la dit « affectant le droit au maintien des conventions » (famille 4). La règle « incompétence négative affectant un droit » pourrait être lue dans le texte quand les tables ne donnent que la famille 6 ; c'est sans effet sur H ici. Vérification faite, la formule « incompétence… dans des conditions affectant » ne figure que dans 4 conclusions de 2010-2024 ; les tables donnent déjà le droit affecté dans 3 d'entre elles. Pas de règle ajoutée : seul 2023-1065 est concerné, et sa formule (« droit au maintien des conventions légalement conclues ») manque à la liste des règles de lecture, lacune déjà relevée lors de la deuxième mesure.
- 2023-1071 QPC : les tables donnent la sécurité juridique (famille 4), l'agent le droit au recours (famille 2). Le Conseil fait foi.
- 2013-675 DC et 2014-432 QPC (incompatibilités électorales) : les tables donnent 6 et 3, l'agent 1 (droit d'éligibilité). Ce sont des cas limites de la règle électorale.
- 2010-81 QPC : trois familles de droit dans les tables ; les règles retiennent 3, l'agent 2 avec 3 en secondaire.

**Reproductibilité** (revue n° 6, 09/11/2026) : les règles de départage (deux droits, aucune famille) sont dans `principale_departagee()` d'`explorations/correspondance_tables_cc.py`, qui refait aussi le tirage (graine 2028, censures déjà vues listées dans `docs/sources/axe_c_censures_deja_vues.csv`) : tirage identique au fichier, 85 sur 90 et 88 sur 90 retrouvés.

**Conclusion.** La famille principale lue dans les tables atteint 94 %, contre 85 à 90 % pour les règles de lecture seules, et l'appartenance à H 98 %. La méthode tables + correspondance dépasse le seuil fixé ; les décisions de 2025-2026 restent en « classement provisoire » par les règles.

## 6. Suite

1. Écrire la table de correspondance par intitulé (chemin complet), la publier et la faire valider par le porteur avant tout calcul. Forme décidée le 08/11/2026 : fichier de données versionné, lu par le code et publié ; nouvelles rubriques rattachées automatiquement à la famille de leur parente, avec marque et alerte par courriel (`docs/jalon2/jalon2-definitions.md`, § 2) ; une courte section à ajouter dans `docs/exploitation.md` lors de la mise en production.
2. **Famille principale** quand une censure relève de plusieurs rubriques : décision du porteur du 08/11/2026, la rubrique de droit l'emporte sur la rubrique d'organisation ou de compétence (famille 6 en secondaire). Deux rubriques de droit de familles différentes : décision du porteur du 08/11/2026, les règles de lecture départagent (dernière norme nommée dans la conclusion, parmi les familles des tables) ; à défaut, ordre 1 à 5, avec la mention « départage par défaut ».
3. Mesurer l'accord entre les tables et les deux échantillons étiquetés par l'agent (`axe_c_echantillon_c1.csv`, `axe_c_echantillon_c1_v2.csv`). Les désaccords désigneront des erreurs de l'agent ou des cas limites de la correspondance.
4. Décisions de 2025 et 2026 : règles de lecture en « classement provisoire », jusqu'à la publication des tables suivantes.
