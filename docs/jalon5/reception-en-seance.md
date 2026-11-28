# Réception en séance : règle d'attribution et épreuve (étape 2 a)

*Écrit le 26/11/2026, avant toute lecture de l'échantillon. Décision du porteur du 26/11/2026 : étape 2 du plan du rapport d'étude du 25/11 (`rapport-enrichissement-liste-de-mots.md`, § 5.5 a et § 7.1).*

## But

Mesurer, pour chaque liste, la part des emplois qui suscitent dans l'hémicycle des applaudissements, ou des protestations et exclamations. Ces réactions sont décrites par les didascalies du compte rendu, écrites par les services de l'Assemblée : ce n'est ni un choix ni un classement de l'observatoire. Une baisse de la part des protestations pour un terme serait un indice de banalisation (schéma de Forti : un mot transgressif, puis banal, puis inscrit dans la loi).

## Règle d'attribution (fixée avant la lecture)

1. **Occurrences retenues** : les emplois (classement v7, après corrections de relecture) des comptes rendus de l'Assemblée nationale. Le Sénat est hors de l'épreuve : une didascalie de réaction ne suit que 2 % de ses occurrences extraites (10 % à l'Assemblée), ce qui laisse penser que son format diffère ; il sera examiné à part.
2. **Zone lue** : le texte qui suit l'expression, jusqu'à la fin de la deuxième phrase qui suit (point, point d'exclamation, point d'interrogation ou points de suspension), et au plus 300 caractères.
3. **Didascalie** : le premier passage entre parenthèses de la zone, de 3 à 200 caractères, qui commence par l'un de ces mots : Applaudissements, Protestations, Exclamations, Huées, Murmures, Vives, Mouvements, Rires, Sourires, Brouhaha. Un passage entre parenthèses qui ne commence pas ainsi (un sigle, une précision de l'orateur) est sauté.
4. **Classes** : « applaudissements » si la didascalie contient « applaudi » ; « protestations ou exclamations » si elle contient « protestations », « exclamations », « huées », « murmures » ou « mouvements ». Une didascalie peut porter les deux. Rires et sourires ne sont pas comptés.
5. **Nombre de groupes qui applaudissent** : sigles de groupes nommés dans la partie de la didascalie qui décrit les applaudissements.

## Épreuve

- **Échantillon** : 100 emplois de l'Assemblée suivis d'une didascalie retenue par la règle, tirés au sort (graine 2026112601).
- **Jugement de l'agent**, pour chacun : la réaction répond-elle au passage qui contient l'expression ? L'attribution est **juste** si la didascalie suit la phrase de l'expression, ou la phrase suivante dans le même propos, sans changement de sujet ni intervention d'un autre orateur entre les deux. Elle est **fausse** si un autre propos ou un autre orateur s'intercale, si la réaction vise manifestement autre chose (un nom cité, un incident de séance, l'arrivée d'une personne), ou si la classe déduite de la didascalie est fausse.
- **Critère de réussite, fixé a priori** : au moins 90 attributions justes sur 100. Sinon, la mesure est écartée, ou limitée aux applaudissements si ce sont les protestations qui échouent (critère d'échec du § 7.1 du rapport).
- Les résultats, positifs ou négatifs, seront ajoutés à ce document.

## Résultats de l'épreuve (26/11/2026)

- **Couverture** : 13 234 emplois à l'Assemblée (classement v7 et corrections) ; 915 sont suivis d'une didascalie retenue par la règle (6,9 %).
- **Échantillon** : 100 emplois tirés au sort parmi les 915 (graine 2026112601), lus un à un par l'agent (`data/jalon5/reception/`, hors Git).
- **Résultat** : **100 attributions justes sur 100** selon la règle écrite ci-dessus ; **97 sur 100** en lecture stricte. Trois cas sont limites : la réaction suit bien la phrase suivante du même propos, comme le prévoit la règle, mais elle répond plutôt à une pique de cette phrase qu'au passage de l'expression (« quelques pudeurs de gazelle », un appel à réformer le modèle social, « expulser les délinquants étrangers »). Le critère (au moins 90) est atteint dans les deux lectures.
- **Limite constatée** : « exclamations » ne dit pas toujours la désapprobation ; une exclamation peut venir des bancs qui approuvent. La classe « protestations ou exclamations » mesure donc l'agitation, pas le désaccord. Elle sera publiée sous ce nom, sans en dire plus.
- **Parts sur toute la période** (emplois suivis d'une didascalie, Assemblée) :

| Liste | Emplois | Applaudissements | Protestations ou exclamations |
|---|---:|---:|---:|
| I7 disqualifier les arbitres | 30 | 6,7 % | 23,3 % |
| I8 a hors de la communauté politique | 357 | 15,1 % | 5,6 % |
| famille insécurité | 4 305 | 3,7 % | 1,6 % |
| famille migrations | 1 108 | 3,9 % | 2,3 % |
| famille militants écologistes | 176 | 11,4 % | 6,8 % |
| famille mondialisation | 843 | 4,5 % | 0,9 % |
| famille renvoi des étrangers | 3 171 | 3,3 % | 1,3 % |
| famille étrangers sans titre de séjour | 2 553 | 4,6 % | 3,1 % |

- **Stabilité d'une législature à l'autre : non.** La part des emplois suivis d'une didascalie passe de 4,4 % (15e) à 8,1 % (16e) et 9,2 % (17e). Le taux de base suit le même mouvement dans **tous** les comptes rendus : 15,8 réactions pour 10 000 mots dans la 15e législature, 28,5 dans la 16e, 27,0 dans la 17e (applaudissements : 11,3, 22,0, 21,1 ; protestations ou exclamations : 3,4, 6,4, 5,9 ; `data/jalon5/reception/base.py`). La hausse ne vient donc pas des mots suivis : l'hémicycle réagit, ou les rédacteurs notent les réactions, presque deux fois plus souvent depuis 2022. Une série brute dans le temps mesurerait surtout ce changement de fond.
- **Conséquence** : la mesure ne peut être publiée qu'**rapportée au taux de base** de la même législature (par exemple : part des emplois suivis d'une réaction, divisée par la part des passages ordinaires suivis d'une réaction, calculée par la même règle après des positions tirées au sort), ou en comparant les listes entre elles à l'intérieur d'une législature. Choix soumis au porteur.
- **Sénat** : format des didascalies à examiner à part.

## Indice de réception (décision du porteur du 26/11/2026, écrit avant le calcul)

- **Taux de base**, par législature : dans les comptes rendus de l'Assemblée (mêmes bornes que les listes), 20 000 mots tirés au sort parmi tous les mots de tous les paragraphes (graine 2026112602). Après chaque mot tiré, on applique la règle ci-dessus (zone de deux phrases et 300 caractères au plus, dans le même paragraphe, comme pour les extraits des listes). Le taux de base est la part des mots tirés suivis d'applaudissements, puis la part suivie de protestations ou exclamations.
- **Indice** d'une liste dans une législature : part de ses emplois suivis d'applaudissements, divisée par le taux de base des applaudissements de la même législature ; de même pour les protestations ou exclamations. Un indice de 1 : le mot fait réagir comme un passage ordinaire ; 2 : deux fois plus.
- **Seuil d'affichage** : l'indice n'est publié que si la liste compte au moins 50 emplois dans la législature ; sinon, seulement les nombres (emplois, emplois suivis d'une réaction). Le nombre d'emplois suivis d'une réaction est toujours donné à côté de l'indice.
- **Ce que l'indice ne dit pas** : il ne dit ni qui réagit ni pourquoi ; une exclamation peut approuver. Il mesure la réaction de la salle, pas la transgression.

### Résultats (26/11/2026, `data/jalon5/reception/indice.py`)

Taux de base (20 000 mots par législature) : applaudissements 2,44 % (15e), 4,87 % (16e), 4,47 % (17e) ; protestations ou exclamations 0,79 %, 1,32 %, 1,16 %.

| Liste | Législature | Emplois | Suivis d'applaudissements (indice) | Suivis de protestations ou exclamations (indice) |
|---|---|---:|---:|---:|
| I7 disqualifier les arbitres | 15e / 16e / 17e | 14 / 6 / 10 | 0 / 0 / 2 (—) | 2 / 0 / 5 (—) |
| I8 a hors de la communauté politique | 15e | 154 | 19 (5,1) | 3 (2,5) |
| | 16e | 88 | 17 (4,0) | 8 (6,9) |
| | 17e | 115 | 18 (3,5) | 9 (6,7) |
| famille insécurité | 15e | 1 697 | 37 (0,9) | 11 (0,8) |
| | 16e | 1 324 | 68 (1,1) | 28 (1,6) |
| | 17e | 1 284 | 55 (1,0) | 31 (2,1) |
| famille migrations | 15e | 577 | 11 (0,8) | 11 (2,4) |
| | 16e | 236 | 14 (1,2) | 4 (1,3) |
| | 17e | 295 | 18 (1,4) | 10 (2,9) |
| famille militants écologistes | 15e | 61 | 7 (4,7) | 3 (6,3) |
| | 16e | 64 | 7 (2,2) | 2 (2,4) |
| | 17e | 51 | 6 (2,6) | 7 (11,8) |
| famille mondialisation | 15e | 573 | 13 (0,9) | 3 (0,7) |
| | 16e | 160 | 15 (1,9) | 4 (1,9) |
| | 17e | 110 | 10 (2,0) | 1 (0,8) |
| famille renvoi des étrangers | 15e | 1 020 | 23 (0,9) | 10 (1,2) |
| | 16e | 941 | 34 (0,7) | 11 (0,9) |
| | 17e | 1 210 | 49 (0,9) | 21 (1,5) |
| famille étrangers sans titre de séjour | 15e | 1 238 | 35 (1,2) | 31 (3,2) |
| | 16e | 491 | 27 (1,1) | 22 (3,4) |
| | 17e | 824 | 55 (1,5) | 25 (2,6) |

**Lecture** : les familles réagissent à peu près comme un passage ordinaire (indices proches de 1), sauf les protestations après « étrangers sans titre de séjour » (2,6 à 3,4). I8 a fait nettement plus réagir (applaudissements 3,5 à 5,1 ; protestations 2,5 à 6,9). **Limite** : quand peu d'emplois sont suivis d'une réaction (moins d'une dizaine), l'indice varie beaucoup d'un cas à l'autre (« militants écologistes », 17e : 11,8 sur 7 cas) ; c'est pourquoi le nombre de cas est toujours affiché à côté. La règle d'affichage (au moins 50 emplois) n'est pas changée après coup.

*Correction du 26/11/2026 : trois indices du tableau étaient arrondis deux fois (6,75 puis 6,8) ; ils sont donnés ici arrondis une seule fois au dixième, comme sur le site (I8 a 17e : 6,7 ; militants écologistes 16e : 2,2 ; renvoi des étrangers 15e : 1,2). Aucun autre changement.*

### Publication (26/11/2026)

- Le taux de base est recalculé sur le poste à chaque envoi hebdomadaire (`explorations/cr_reception.py base`, fichier `reception.json`) ; la 17e législature étant en cours, son taux de base peut varier légèrement d'une semaine à l'autre.
- Le VPS applique la même règle aux extraits en base (`backend/listes/reception.py`) et calcule les indices (API `/api/listes/reception`).

### Graphique et marge (décision du porteur du 26/11/2026, écrite avant le calcul)

- **Graphique** : pour chaque liste dont l'indice est publié (au moins 50 emplois dans la législature), un point par législature donne l'indice, prolongé d'un trait vertical qui donne sa **marge à 95 %** ; une ligne horizontale marque 1 (passage ordinaire). Deux graphiques, applaudissements puis protestations ou exclamations, avec le même axe, qui part de zéro. Le tableau reste sous les graphiques, et chaque nombre mène aux extraits qu'il compte.
- **Marge** : intervalle de Wilson à 95 % de la part des emplois suivis de la réaction (même méthode que les indicateurs du jalon 2), dont chaque borne est divisée par le taux de base de la législature, puis arrondie au dixième. L'incertitude du taux de base (20 000 mots tirés) est négligée : elle est faible devant celle des listes (quelques dizaines à quelques centaines d'emplois) ; c'est écrit sur la page.
- La marge ne change ni l'indice ni le seuil d'affichage ; elle rend visible la fragilité déjà signalée (peu de cas).
