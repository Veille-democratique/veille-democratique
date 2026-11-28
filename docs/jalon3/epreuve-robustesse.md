# Jalon 3 : épreuve de robustesse avant publication

*Rédigée par l'agent le 19/11/2026, en application du § 7 bis des définitions (principe du porteur du 19/11 : un indicateur contestable est écarté plutôt que publié avec une réserve). Chaque indicateur publié passe les cinq questions ; une réponse défavorable conduit à corriger ou à écarter. Les décisions du porteur sont notées à la fin.*

## 1. Réponses par indicateur

| Question | L1 (premiers emplois) | L7 | L8 a | L6 (familles) |
|---|---|---|---|---|
| 1. Fiabilité mesurée sur la frontière qui fait le chiffre | toutes les dates publiées relues (44 passages, 3 corrections) | 49 occurrences relues, 2 corrections | référence neuve de 60 : 93,3 %, 4 emplois sur 42 comptés à tort ; **tous les emplois relus** (33 corrections, § 7 bis) | référence v7 : 99 et 101 sur 102 sur la décision « compté ou non » ; frontière emploi / hors sujet vérifiée par tirage au reclassement v6 (19 sur 20) |
| 2. Une seule erreur change-t-elle ce qui est publié ? | oui par nature : d'où la relecture de chaque date et « dès le début du corpus » avant 2018 | effectifs faibles : comptes par législature, tous les extraits visibles | par année : 5 à 72 emplois, L4 de 3 à 9 ; une erreur change L4 d'une unité au plus ; emplois relus | parts seulement au-delà de 50 emplois par an et 20 par terme |
| 3. Définition fixée avant les résultats | listes et familles fixées le 17/11 sans comptage préalable (sauf les 11 expressions du jeu d'essai) ; règles de présentation fixées après avoir vu les **effectifs** (pas les tendances), datées et écrites | idem | idem ; règle de suite des groupes renommés fixée sur le référentiel, pas sur les comptes | idem |
| 4. Un lecteur peut-il refaire le calcul ? | sources publiques (AN), motifs exacts au registre, consignes en entier, extraits avec classe, justification et correction ; **mais pas d'export des occurrences ni de l'historique du registre** (§ 2, D1 et D2) | idem | idem | idem |
| 5. Attaque la plus forte (§ 3) | « première fois » trompeuse | « 30 emplois, rien à mesurer » | « liste choisie contre un camp » | « parts dépendant d'un modèle » |

## 2. Points faibles trouvés

- **D1. Registre et historique Git.** Le registre dit « toute modification est un commit daté ; l'historique Git fait foi ». Le dépôt est privé : le lecteur ne peut pas vérifier les dates d'inscription et de retrait. C'est le cœur de la règle « désigné avant d'être compté ».
- **D2. Pas d'export des occurrences.** Les extraits sont consultables page par page (50 à la fois), mais on ne peut pas télécharger l'ensemble des occurrences avec leur classe, leur justification et leurs corrections pour refaire un compte.
- **D3. Nouvelles occurrences non relues.** La relecture de L8 a et de L7 s'arrête au 19/11 ; les occurrences classées chaque semaine ensuite ne sont pas relues (environ 3 emplois de L8 a par mois). Les pages le disent, mais l'erreur mesurée (environ 10 %) reviendra peu à peu.

## 3. Attaques et réponses du site

1. **« Claude juge Claude. »** La référence et la relecture sont faites par l'agent, un modèle Claude, comme le classement. *Réponse* : limite écrite en toutes lettres (page de méthode, « Limite de l'étalon ») ; consignes et extraits publiés, chacun peut relire ; lecture humaine élargie au backlog. Pas de meilleure réponse sans relecteurs.
2. **« Les listes visent un camp. »** *Réponse* : listes par fonction, sources publiées, motifs au registre. Vérification interne (non publiée, pour ne pas interpréter) : les emplois de L8 a viennent de groupes de tous les bords et du Gouvernement ; plusieurs expressions sont surtout employées par un bord, d'autres par l'autre. Les extraits nomment l'orateur et son groupe : le lecteur peut le constater lui-même.
3. **« Vous avez retiré la sous-liste qui gênait. »** La sous-liste des régimes autoritaires est écartée. *Réponse* : raison chiffrée publiée (sens propre à 60 %, frontière instable d'une version à l'autre), fiches conservées au registre avec la raison, classement conservé.
4. **« Première fois » trompeuse (L1).** *Réponse* : « premier emploi depuis juin 2017 », jamais « première fois », pas de date avant 2018, dates relues.
5. **« Les comptes sont minuscules, ils ne prouvent rien. »** *Réponse* : le site ne prétend rien prouver ; rétrospective, plancher, aucune conclusion.
6. **« Les dates d'inscription sont invérifiables. »** Voir D1 : **réponse insuffisante aujourd'hui**.
7. **« On ne peut pas refaire vos comptes. »** Voir D2 : **réponse partielle aujourd'hui** (extraits consultables un à un).

## 4. Décisions du porteur (21/11/2026)

- **D1, historique du registre** : historique daté publié seul (ni dépôt public pour l'instant, ni archive tierce). Section « Historique des changements » de la page du registre et registre téléchargeable (JSON) ; un test fait échouer la CI si le registre change sans entrée datée. Règle reformulée : « Toute modification est datée et conservée » (à revoir si le dépôt devient public). PR #260 et #262.
- **D2, export des occurrences** : CSV sans le texte des extraits (16 084 lignes : date, séance, liste, expression, classe, justification, correction, orateur nommé pour les seuls députés et membres du Gouvernement) ; comptes du site retrouvés à l'unité ; liens depuis « Données et API », le pied des pages des listes et la page de méthode. Page « Données personnelles » complétée. PR #263 et #264.
- **D3, nouvelles occurrences** : corrections automatiques par la revue de nuit (L7 : toutes les occurrences ; L8 a : les emplois), fusionnées par l'agent après les vérifications ; date de la dernière séance relue affichée sur les pages, avec les occurrences en attente ; chaque correction détaillée dans le rapport de nuit pour relecture du porteur. Procédure : `relecture-continue.md`. PR #265.

Attaques 6 et 7 du § 3 : réponses désormais **suffisantes** (historique daté et registre téléchargeable ; export complet des occurrences classées).
