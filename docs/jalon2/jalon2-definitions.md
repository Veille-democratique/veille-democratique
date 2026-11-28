# Jalon 2 : question étudiée, hypothèse et définitions a priori (projet)

*Version 0.6 du 11/11/2026 (relecture juridique et décisions du porteur, § 8 ; version 0.5 du 08/11/2026 : réponses du porteur, § 7), à valider par le porteur, puis à reporter au cadrage (section 3.1) et au journal des décisions (section 9) **avant tout calcul**. Orientation décidée le 08/11/2026 : axe C, indicateurs C1, C3 et C5, depuis 2010 (cadrage, section 9). Les règles de lecture sont des propositions : elles seront vérifiées sur les fichiers réels (décisions de 2010 à 2016 comprises) avant d'être figées ; tout écart constaté sera daté et justifié ici avant le calcul, jamais après avoir vu les résultats.*

## 1. Question étudiée et hypothèse

**Question.** Depuis 2010, les lois votées par le Parlement méconnaissent-elles plus souvent les droits et libertés garantis par le bloc constitutionnel, **selon les constats du Conseil constitutionnel** ?

L'observatoire ne qualifie aucune loi d'inconstitutionnelle de lui-même : il compte ce que le juge compétent a jugé, et mesure ce qui a échappé à son contrôle.

**Hypothèse publiée (H).** La part des lois promulguées dont au moins une disposition a été déclarée contraire aux **droits et libertés** (familles 1, 2, 3 et 5 de la liste C1, § 2 : libertés, garanties pénales et procédurales, égalité, droits sociaux et environnement), en DC ou en QPC dans les **5 ans** suivant la promulgation, augmente d'une législature à l'autre entre la 13e (à partir de 2010) et la 17e.

**Hypothèse contraire (H0).** Cette part est stable ou baisse.

**Facteurs confondants, publiés à côté des indicateurs**, parce qu'une variation du nombre de censures peut aussi venir :
- du **taux de saisine** : la part des lois déférées au Conseil dépend de l'opposition (il faut 60 députés ou 60 sénateurs) ;
- de la **jurisprudence** et de la **composition du Conseil** : dates de changement de présidence et de membres, revirements connus, listés avec leur source ;
  - *changements de jurisprudence (décision du porteur du 11/11/2026, § 8)* : seuls sont affichés ceux que le Conseil décrit lui-même dans ses commentaires ou ses bilans, cités avec leur source et leur date ; l'observatoire n'en choisit aucun, et le dit s'il n'en trouve pas ;
  - *composition (décision du porteur du 10/11/2026)* : liste tirée des décisions elles-mêmes (« où siégeaient »), croisée avec la liste officielle des membres (`docs/sources/conseil_composition.md`). La série suit les membres qui ont siégé, la date officielle est donnée à côté. Les revirements de jurisprudence attendent une source extérieure à l'observatoire (commentaires et bilans du Conseil, relecture juridique) ;
- du **volume législatif** : le nombre de lois promulguées par an ;
- de l'**activité QPC** : le nombre de décisions QPC par an.

**Ce que l'observatoire publie et ne publie pas.** La question, H, H0, les définitions, les séries et les facteurs confondants sont publiés avant les résultats. Le site ne tranche pas entre H et H0 et n'écrit aucun critère de verdict : il publie les séries, la lecture revient au lecteur (décision du porteur, § 7).

## 2. C1 : normes du bloc méconnues par les lois censurées

**Ce qui est compté.** Une **disposition censurée au fond** est un article, ou une partie d'article, d'une loi déclaré « contraire à la Constitution » dans le dispositif d'une décision du Conseil, pour un motif autre que la procédure. Sont exclus les cavaliers (comptés en C5), les vices de procédure et les déclassements.
- *Unité* : la disposition, rattachée à **la loi qui l'a créée ou rédigée** (« dans sa rédaction résultant de la loi n° … »).
- *Agrégat principal* : le nombre de **lois** dont au moins une disposition a été censurée au fond, par famille de normes.

**Décisions prises en compte.**
- *DC* (contrôle avant promulgation) : lois ordinaires et organiques, mêmes règles de périmètre que l'indicateur 3 (traités, règlements des assemblées et décisions annexes exclus).
- *QPC* (contrôle après promulgation, depuis le 1er mars 2010) : non-conformités totales ou partielles, effet différé compris, et **non-conformités de date à date** (disposition déclarée contraire à la Constitution pour une période seulement ; précision du 12/11/2026, décision du porteur, avant tout calcul : le Conseil les compte parmi ses non-conformités, et le repérage en manquait 2 sur 7, `docs/sources/censures_reperage.md`, § 5). **Issue** (décision du porteur du 13/11/2026) : non-conformité **partielle** si le dispositif déclare conforme une autre disposition sans borne de date, sinon **totale** ; la même disposition déclarée conforme pour l'autre période ne compte pas (`donnees/qpc.py`, `date_a_date_partielle`). Au 15/05/2026 : 6 totales, 1 partielle (2026-1190), 344 non-conformités comme le bilan du Conseil et Z. Brémond.
- Les deux sont présentées **séparément et ensemble**.

**Norme méconnue.** Elle est lue dans les motifs qui précèdent la censure : formule « aux termes de l'article N de la Déclaration de 1789 / de la Constitution / de la Charte de l'environnement / du N-ième alinéa du Préambule de 1946 », ou grief nommé (« méconnaît le droit au respect de la vie privée »). Elle est rattachée à une **liste fermée** :

| Famille | Normes (liste à compléter sur fichiers réels, puis figer) |
|---|---|
| 1. Libertés personnelles et publiques | respect de la vie privée ; liberté individuelle (art. 66 C) ; liberté d'aller et venir ; liberté d'expression et de communication ; liberté d'association ; liberté de conscience ; droit de mener une vie familiale normale ; inviolabilité du domicile |
| 2. Garanties pénales et procédurales | légalité des délits et des peines ; nécessité et proportionnalité des peines ; non-rétroactivité de la loi pénale plus sévère ; présomption d'innocence ; droits de la défense ; droit à un recours juridictionnel effectif (art. 16 DDHC) ; individualisation des peines |
| 3. Égalité | égalité devant la loi ; égalité devant les charges publiques ; égalité devant la justice ; égal accès aux emplois publics |
| 4. Droits économiques | droit de propriété ; liberté d'entreprendre ; liberté contractuelle ; garantie des droits (sécurité juridique, art. 16 DDHC) |
| 5. Droits sociaux et environnement | alinéas du Préambule de 1946 (santé, protection sociale, participation des travailleurs, droit de grève…) ; Charte de l'environnement |
| 6. Organisation des pouvoirs | incompétence négative (art. 34) ; séparation des pouvoirs, dont l'indépendance de la justice et le statut des magistrats (11/11/2026, § 8) ; libre administration des collectivités ; organisation des élections ; autres règles de compétence |
| 7. Norme non identifiée | censure dont la norme n'est pas lue par les règles : **affichée comme telle**, jamais répartie entre les autres familles |

**Règles.**
- **Source de la norme** (décision du porteur du 08/11/2026, § 7) : les **tables analytiques du Conseil constitutionnel**, où le Conseil range lui-même chaque passage de ses décisions sous une rubrique de son plan de classement (texte du raisonnement, numéro de décision et de paragraphe). Une **table de correspondance publiée** relie chaque rubrique à une famille ; elle est écrite une fois, avant tout calcul, et peut être relue par un juriste. Les décisions que les tables ne couvrent pas encore (environ un an de retard) sont classées par les règles de lecture ci-dessous, avec la mention « classement provisoire », jusqu'à la mise à jour suivante des tables. Les deux échantillons de référence servent à mesurer l'écart entre les règles et le classement du Conseil.
- **Table de correspondance** (décision du porteur du 08/11/2026) : fichier de données versionné, lu par le code, testé et publié sur le site ; une ligne par **chemin complet d'intitulés** (les numéros de rubrique changent chaque année, pas les intitulés). À chaque nouvelle table annuelle, une rubrique absente du fichier prend automatiquement la famille de sa rubrique parente, marquée « correspondance déduite du niveau supérieur » et signalée par courriel ; sans parent connu, la censure reste en « classement provisoire ». Aucune validation manuelle annuelle.
- **Plusieurs rubriques** (décision du porteur du 08/11/2026, complétée le 11/11/2026, § 8) : quand le Conseil range une censure à la fois sous une rubrique de droit (familles 1 à 5) et sous une rubrique d'organisation ou de compétence (famille 6), la **famille du droit** compte ; la famille 6 est publiée comme information. C'est l'application aux tables de la règle « incompétence négative → droit affecté ». Quand la censure relève de **deux droits de familles différentes** (19 censures sur 532, 2010-2024), **elle compte dans chacune** (11/11/2026 ; remplace le départage par la dernière norme nommée) : les séries par famille ne s'additionnent alors plus, et la page le dit ; la censure entre dans H dès qu'une de ses familles en fait partie.
- **Rubriques électorales** (décision du porteur du 08/11/2026, modifiée le 11/11/2026, § 8) : égalité entre électeurs ou entre candidats (équilibre démographique, égalité devant le suffrage) en famille 3 ; tout le reste, y compris l'exercice du droit de suffrage et le droit d'éligibilité, en famille 6 (organisation des élections). Effet mesuré : 2 censures sur 532 changent de famille, aucune ne sort de H.
- **Famille principale** (décision du porteur du 08/11/2026, § 7, qui remplace la règle v0.2 « chaque famille nommée compte ») : chaque censure a une famille principale, celle de la dernière norme nommée dans la conclusion du Conseil ; à défaut, celle de la première norme rappelée dans le raisonnement ; à défaut, la famille 7. Pour une **incompétence négative « dans des conditions affectant »** un droit ou une liberté, la famille principale est celle du droit affecté. Les séries et H utilisent la famille principale : les familles s'additionnent.
- **Familles secondaires** : les autres familles nommées dans la conclusion sont publiées à part, comme information complémentaire, sans entrer dans les séries ni dans H.
- **Censures absentes des tables** (décision du porteur du 11/11/2026, § 8) : une censure au fond que les tables ne reprennent pas, alors que sa décision y figure, est classée par les règles de lecture, marquée comme telle et comptée à part ; seule sa **famille principale** compte. Raison : sur 30 de ces censures relues, les familles secondaires lues dans la conclusion étaient fausses dans les 2 cas où elles apparaissaient. La même relecture a montré qu'environ la moitié de ces 74 censures n'en sont pas (rappels, griefs, négations, doublons) : le repérage est corrigé avant tout calcul.
- *Raison du changement* : mesure sur un échantillon de référence de 100 censures (`docs/sources/axe_c_2010.md`, § 3), avant tout calcul des séries. La règle v0.2 attribuait des familles en trop dans 19 % des cas, faute de distinguer une norme citée dans le raisonnement d'une norme appliquée ; la famille principale était juste dans 90 % des cas. 1 censure sur 9 repose réellement sur deux familles : les familles secondaires évitent de perdre cette information.
- La liste et le classement de chaque norme sont publiés. Une relecture par un juriste est souhaitée avant la publication.
- Pas d'extraction par LLM dans le jalon 2 : le reste non identifié est publié avec sa part (environ 20 % des censures au fond de 2017 à 2026, exploration du 07/11).

**Dénominateurs, publiés côte à côte comme pour l'indicateur 3** :
- **lois promulguées** de la période : hors traités et lois constitutionnelles, liste du Sénat (`promulguees.csv`) contrôlée par DOLE et les dossiers de l'AN quand ils existent ;
- **lois déférées** au Conseil : pour la partie DC seulement.

**Biais de troncature (QPC).** Une loi récente a eu moins de temps pour être contestée en QPC.
- La série par législature du vote ne compare donc les QPC qu'**à âge égal** : censures intervenues dans les N années suivant la promulgation, avec **N = 5 ans** (décision du porteur, § 7 ; délai médian constaté de 5,2 ans). Une législature dont les lois n'ont pas toutes atteint 5 ans est signalée comme incomplète pour sa partie QPC.
- La série complète est donnée en plus, avec l'avertissement.

**QPC qui ne citent qu'un article de code** (décision du porteur du 10/11/2026). Un tiers des décisions QPC avec censure au fond ne désigne pas la loi qui a écrit la disposition (`docs/sources/qpc_loi_origine.md`). Leur loi est retrouvée par l'historique des versions de l'article (API Légifrance), avec une justesse mesurée de 72 à 80 % : c'est un « rattachement probable ».
- **Deux séries côte à côte, sans série principale**, pour C1 et pour H : l'une avec les seules QPC dont la décision cite la loi, l'autre qui y ajoute les rattachements probables, marqués comme tels avec leur précision.
- *Raison* : ces décisions datent surtout de 2010-2013. Les écarter réduirait les censures des lois des premières législatures observées et ferait pencher la série vers une hausse, c'est-à-dire vers H ; les inclure introduit 20 à 28 % d'erreurs sur ces cas. La page l'explique, pour que le lecteur voie si la tendance résiste aux deux séries.
- C3b garde la règle décidée le 09/11/2026 (ratio principal sur les QPC qui citent la loi, second chiffre à côté) : la question y porte sur une part de lois, sans comparaison entre législatures.

**Effectifs et marge d'incertitude** (décision du porteur du 10/11/2026). Chaque part des séries de C1 et de H est publiée avec ses **effectifs** (par exemple « 12 lois sur 150 ») et une **marge à 95 %** calculée par la méthode de Wilson, adaptée aux petits effectifs. La marge est tracée sur les graphiques et expliquée en une phrase dans la méthodologie : quand les marges de deux législatures se recouvrent largement, l'écart peut venir du seul hasard. Elle n'est pas un critère de verdict (§ 7, décision 1). Elle est distincte de la précision des règles de lecture (norme, rattachement), publiée à part.
- *Raison* : par législature, les lois censurées pour atteinte aux droits se comptent en dizaines ; un écart de quelques lois peut faire varier la part de plusieurs points.

**Ventilation.** Par législature (la 13e à partir de 2010), par année parlementaire, par famille, par type de contrôle (DC / QPC).

## 3. C3a et C3b : deux indicateurs distincts

*Séparés le 11/11/2026 (§ 8) : C3a mesure la part des lois qu'aucun contrôle n'a examinées ; C3b, parmi les lois censurées plus tard en QPC, celles qui n'avaient pas été déférées avant leur promulgation. L'intitulé commun « angle mort du contrôle » ne convenait pas à C3b, la QPC étant elle-même un contrôle.*

**C3a. Lois jamais examinées par le Conseil.**
- *Définition* : part des lois promulguées dont **aucune disposition** n'a été examinée par le Conseil, ni en DC ni en QPC, à la date du calcul.
- *Périmètre* : lois ordinaires. Les lois organiques sont exclues, parce que leur contrôle est obligatoire ; traités et lois constitutionnelles sont exclus aussi.
- *Ventilation* : par année de promulgation, avec le même avertissement de troncature que C1 (une loi ancienne a eu plus d'occasions d'être contestée).
- *Examen en DC* : la loi est déférée (CONSTIT) ou signalée comme telle par la liste du Sénat ; les deux sources se complètent (`docs/sources/c3a_lois.md`).
- *Examen en QPC* (décision du porteur du 10/11/2026) : la loi compte comme examinée quand la décision QPC la cite (phrase de saisine ou début des motifs, par son numéro ou sa date). Plus d'un tiers des QPC (392 sur 1 099) ne citent qu'un article de code : le chiffre obtenu est une **borne haute**, publiée avec l'écart mesuré par les visas des décisions (exploration du 10/11/2026, après correction de la lecture le même jour : 59,6 % au plus, 57,3 % si toute loi visée comptait ; d'abord 62,1 % et 57,7 % avant correction ; la règle n'a pas changé, seule sa lecture du texte a été corrigée, `docs/sources/c3a_lois.md` § 4). **En production**, quand le rattachement par l'historique des articles (API Légifrance) existera pour C1 et H, il sera étendu à toutes les QPC, et le chiffre obtenu sera ajouté à côté de la fourchette, marqué « rattachement probable » avec sa précision. *Raison* : l'écart attendu est de quelques points, et ce rattachement a ses propres erreurs (72 à 80 % de justesse) ; il ne coûtera presque rien une fois la chaîne construite pour H.

**C3b. Lois censurées en QPC sans contrôle préalable.**
- *Définition* : parmi les lois dont au moins une disposition a été déclarée contraire à la Constitution en QPC, part de celles qui n'avaient **pas été déférées** au Conseil avant leur promulgation.
- *Catégories* :
  1. **jamais déférée** ;
  2. **déférée, disposition non examinée** : la loi a été contrôlée, mais pas la disposition censurée ensuite ;
  3. **déférée, disposition déclarée conforme, puis censurée après un changement des circonstances** : la déclaration de conformité rend une QPC irrecevable, sauf changement des circonstances de droit ou de fait (article 23-2, 2°, de l'ordonnance du 7 novembre 1958) ; ce changement rend la QPC **recevable** et permet un réexamen complet, qui peut aboutir à une censure. Repéré par la formule « changement des circonstances ».
- *Présentation (décision du porteur du 11/11/2026, § 8)* : un seul chiffre en tête, la part des lois **jamais déférées**, toujours avec sa ventilation par époque ; les catégories 2 et 3 sont données dans la méthode.
- *Rattachement* : la disposition censurée est rattachée à la loi qui lui a donné sa rédaction (« dans sa rédaction résultant de la loi n° … »), à défaut à la loi citée. Le mode de rattachement est conservé pour chaque cas. Les décisions qui ne citent qu'un article de code, sans la loi qui lui a donné sa rédaction (111 décisions QPC avec censure au fond sur 338, soit 33 %, surtout en 2010-2013 ; exploration du 09/11/2026, `docs/sources/qpc_loi_origine.md`, qui corrige l'estimation initiale d'environ 4 %), sont rattachées par l'historique des versions de l'article, lu dans l'**API Légifrance** (décision du porteur du 09/11/2026 : PISTE plutôt que le fonds LEGI, pour la bande passante et le stockage ; règles d'usage dans `docs/sources/legifrance_api.md`). Le mode de rattachement est conservé ; les dispositions restant sans loi après cette étape sont signalées et exclues du ratio. **Ordonnances** (décision du porteur du 09/11/2026) : quand les mots censurés viennent d'une ordonnance, qu'il s'agisse d'une codification « à droit constant » ou d'une ordonnance de l'article 38, la censure est classée dans une **catégorie « ordonnance » publiée à part** (dispositions de nature législative, écrites par le Gouvernement et ratifiées sans vote article par article ; une ordonnance ratifiée a valeur législative depuis sa publication, et seule sa procédure d'adoption la distingue d'une loi, relecture juridique du 11/11/2026), avec la loi de ratification quand elle existe, et comptée en dehors des séries par législature : le texte n'a pas été voté article par article. La loi d'origine est celle qui a écrit les **mots censurés** : on remonte les versions de l'article tant qu'ils y figurent, et l'on retient le texte qui a créé la plus ancienne. **Version de départ** (décision du porteur du 09/11/2026) : la version en vigueur à la **date de saisine** du Conseil, et non au jour de la décision, l'article ayant pu être modifié entre-temps ; sans mots cités, c'est cette version qui est retenue. Précision mesurée (`docs/sources/qpc_loi_origine.md` § 5 et 6) : 72 % sur les QPC qui citent la loi, environ 80 % sur 21 remontées de mots lues ; **Usage** (décision du porteur du 09/11/2026) : le **ratio principal** de C3b ne compte que les QPC dont la décision cite la loi ; un **second chiffre**, publié à côté, y ajoute les rattachements par l'historique des versions, marqués « rattachement probable » avec leur précision mesurée, pour que le lecteur voie l'écart.
- *Présentation par époque de la loi (décision du porteur du 10/11/2026)* : la définition reste celle-ci, sur toutes les lois censurées ; le chiffre est toujours publié avec sa **ventilation par époque de la loi** (avant 1959, 1959 – 29 octobre 1974, 1974-2009, depuis 2010). Raison : avant la révision du 29 octobre 1974, l'opposition ne pouvait pas saisir le Conseil, et avant 1959 il n'existait pas ; ces lois sont « jamais déférées » par construction. La définition n'est pas modifiée après avoir vu les chiffres (`docs/sources/c3b_lois.md`).
- *Lecture* (formulation du 11/11/2026, § 8) : « Une loi jamais déférée n'est pas pour autant inconstitutionnelle ni illégitime : elle tient sa légitimité de la Constitution et de son adoption par le Parlement, composé d'élus. » C3b mesure ce que le contrôle avant promulgation n'a pas vu.

## 4. C5 : cavaliers législatifs et financiers

**Ce qui est compté** : les dispositions censurées dans une décision DC parce qu'elles n'avaient pas leur place dans la loi.
- **Cavalier législatif** (article 45, alinéa 1, de la Constitution) : formule « ne présente(nt) pas de lien, même indirect, avec … » suivie d'une censure pour procédure contraire à la Constitution.
- **Cavalier financier ou social** : disposition étrangère au domaine des lois de finances ou de financement de la sécurité sociale (« n'a pas sa place dans une loi de financement », « ne relève pas du domaine »).
- **Règle de l'entonnoir** (article 45, alinéa 1, de la Constitution), en **catégorie séparée** (décision du porteur du 08/11/2026, § 7) : disposition ajoutée après la première lecture sans être « en relation directe avec une disposition restant en discussion ». Le motif est voisin du cavalier mais juridiquement distinct ; les trois catégories sont publiées séparément et ne sont jamais additionnées sans le dire.
- *Unité* : l'**article de la loi déférée** visé par la censure (et non le paragraphe de la décision, qui peut en viser plusieurs).

**Séries** :
- en tête (décision du porteur du 11/11/2026, § 8), le **total** des dispositions censurées parce qu'elles n'avaient pas leur place dans la loi ou y avaient été introduites trop tard, les trois catégories réunies et dites comme telles ;
- nombre de dispositions censurées dans chaque catégorie (cavalier législatif, cavalier financier ou social, entonnoir), par loi et par législature ;
- part des lois déférées avec au moins un cavalier ;
- part des cavaliers dans l'ensemble des dispositions censurées : **reportée** (décision du porteur du 14/11/2026, au calcul, avant toute publication). Les cavaliers sont comptés par article, mais les censures au fond ne le sont encore que par conclusion (une conclusion peut viser 25 articles, 2026-903 DC) : le rapport mélangerait deux unités et sous-estimerait de plus en plus la part des cavaliers, que le Conseil regroupe davantage. La série sera calculée quand les articles des censures au fond seront lus (règle mesurée sur échantillon), sans changer sa définition.

**Présentation.** C5 est un indicateur de **qualité de la procédure législative** (amendements sans lien avec le texte), pas un signe d'atteinte aux libertés : il n'entre pas dans H. La jurisprudence sur les cavaliers s'est durcie et le Conseil les relève souvent de lui-même : c'est un facteur confondant à afficher.

**Périmètre.** Décisions DC seulement : en QPC, un vice de procédure ne peut pas être invoqué.

## 5. Sources et traçabilité

- **CONSTIT (DILA)** : texte intégral des décisions DC et QPC (`CONTENU`), nature, solution ; déjà collecté et complet depuis 1959. Chaque fait extrait garde la décision, le paragraphe, la formule reconnue et la règle appliquée (version).
- **Sénat, `promulguees.csv`** : liste des lois promulguées, pour les dénominateurs avant la 15e législature. Sa complétude est à vérifier (comparaison avec DOLE et les dossiers de l'AN sur la période où ils se recouvrent).
- **Tables analytiques du Conseil constitutionnel** (PDF annuels, conseil-constitutionnel.fr) : classement des passages de chaque décision par le Conseil ; textes « librement reproductibles » avec citation explicite du site comme source et sans altération (mentions légales du site). À vérifier sur fichiers réels : extraction du texte, rattachement aux paragraphes, stabilité du plan de classement d'une année à l'autre.
- **Règles de lecture** : versionnées, testées sur des cas réels, avec leur précision mesurée sur un échantillon relu et publiée.

## 6. Croisement des sources (décision du porteur du 08/11/2026)

**Principe.** Aucun indicateur ne prouve quelque chose à lui seul. L'hypothèse est éprouvée en **croisant des mesures dont les biais diffèrent** : un même sens d'évolution renforce le constat, une divergence est publiée comme telle.

| Mesure | Qui déclenche le contrôle | Biais principal | Ce qu'elle neutralise |
|---|---|---|---|
| C1, partie DC, rapportée aux **lois déférées** | l'opposition (60 députés ou 60 sénateurs), le Premier ministre, les présidents des assemblées | jurisprudence et composition du Conseil | le taux de saisine |
| C1, partie QPC | des justiciables, à l'occasion d'un procès (filtre du Conseil d'État et de la Cour de cassation) | délai (troncature), filtre des cours suprêmes, même juge | le comportement de l'opposition |
| **CEDH** (suite prévue, après le jalon 2) | des requérants, après épuisement des recours internes | délai de plusieurs années ; juge des faits, pas seulement des lois | **le juge lui-même** (juge extérieur, autre texte : Convention européenne des droits de l'homme) |

**Suite prévue.** Premier élargissement après le jalon 2 : les arrêts de la Cour européenne des droits de l'homme concluant à une violation par la France, par article de la Convention (vie privée, art. 8 ; liberté d'expression, art. 10 ; procès équitable, art. 6…), rattachés aux familles de C1 quand c'est possible. Source : base HUDOC (conditions de réutilisation et possibilité d'automatiser la collecte à vérifier). La Cour pénale internationale n'est pas pertinente : elle juge des personnes pour les crimes internationaux, pas le respect des droits par un État au moyen de ses lois.

## 7. Décisions du porteur (08/11/2026)

1. **Lecture de H** : le site publie seulement les séries, avec H, H0 et les facteurs confondants ; aucun critère chiffré ni verdict.
2. **Familles comptées dans H** : 1, 2, 3 et 5 (libertés, garanties pénales et procédurales, égalité, droits sociaux et environnement, droit de grève compris). Hors de H mais publiées : 4 (droits économiques), 6 (organisation des pouvoirs), 7 (norme non identifiée).
3. **Horizon d'observation des QPC** : 5 ans après la promulgation (C1 et C3a). Les lois de la 17e législature ne seront comparables, pour leur partie QPC, qu'à partir de 2029-2031 ; la partie DC est disponible immédiatement.
4. **QPC dans H** : H porte sur les DC et les QPC réunies (QPC à 5 ans) ; les deux séries sont aussi publiées séparément.
5. **Règle de l'entonnoir dans C5** : en catégorie séparée, à côté des cavaliers législatifs et des cavaliers financiers ou sociaux (§ 4).
6. **Censures à plusieurs normes (C1)** : une famille principale pour les séries et H (règle « incompétence négative → droit affecté » comprise), familles secondaires publiées à part (§ 2).
7. **Source de la norme (C1)** : les tables analytiques du Conseil constitutionnel, avec une table de correspondance rubriques → familles publiée ; les règles de lecture seulement pour les décisions pas encore couvertes, en « classement provisoire » (§ 2). Raison : deux mesures situent la précision des règles autour de 85 à 90 %, sous le seuil fixé, alors que le Conseil publie son propre classement ; lecture par LLM écartée pour le jalon 2.

## 8. Relecture juridique et décisions du porteur (11/11/2026)

Relecture du dossier `docs/jalon2/relecture-juridique-jalon2.md` par un juriste (réponses en commentaires dans un document conservé par le porteur, hors dépôt), puis décisions du porteur, prises avant tout calcul publié :

1. **Q1 a. Indépendance de la justice et statut des magistrats → famille 6** (séparation des pouvoirs), sur l'avis du juriste ; le « droit au recours juridictionnel », que les tables rangent sous le même titre, reste en famille 2 (droit du justiciable). Effet mesuré : 9 censures sur 532 sortent de H.
2. **Q1 b, c et l'ensemble des familles** : approuvés par le juriste (découpage proche de ceux de G. Drago et de L. Favoreu et al.).
3. **Q2 a** : approuvé (un droit l'emporte sur la famille 6).
4. **Q2 b. Censure rangée sous deux droits : elle compte dans chacune de ses familles** (§ 2), sur la remarque du juriste ; la règle de la dernière norme nommée est abandonnée pour les tables. Raison : le classement vient du Conseil lui-même ; la règle du 08/11 visait les familles ajoutées à tort par nos règles de lecture.
5. **Q2 c. Exercice du droit de suffrage et droit d'éligibilité → famille 6** (organisation des élections), sur l'avis du juriste ; l'égalité électorale reste en 3.
6. **Censures absentes des tables** : famille principale seule, par les règles de lecture (§ 2) ; repérage des censures corrigé avant tout calcul.
7. **Q3. C5 : total en tête**, puis la ventilation en trois catégories (§ 4). Le juriste relève que les trois règles, juridiquement distinctes, poursuivent le même objectif (cohérence du texte, sincérité du débat) ; la ventilation garde ce qui distingue les acteurs (ajouts tardifs) et les types de lois (lois de finances).
8. **Q3 c et Q6. Changements de jurisprudence** : seulement ceux que le Conseil décrit lui-même dans ses commentaires et ses bilans (§ 1).
9. **Q4. C3b** : formulation corrigée sur le changement des circonstances (il rend la QPC recevable) et sur les ordonnances ratifiées (valeur législative) ; catégorie « ordonnance » maintenue à part. L'exemple 2013-331 QPC donné dans le dossier était faux : la conformité antérieure venait de la décision 96-378 DC ; sans effet sur les chiffres (cette QPC ne cite pas sa loi).
10. **C3a et C3b séparés** en deux indicateurs ; C3b présenté par un seul chiffre en tête (§ 3).
11. **Q5** : rattachement aux mots censurés approuvé. **Q7** : formulations approuvées ; phrase sur la légitimité complétée (§ 3).

Le juriste n'a pas eu accès aux documents de la section 4 du dossier ; la table de correspondance elle-même n'a donc pas été relue ligne à ligne.
