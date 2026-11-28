# Respect du bloc constitutionnel, constaté par les autorités compétentes : exploration du 07/11/2026

*Question de départ du porteur : de nombreuses décisions politiques respectent-elles insuffisamment le bloc constitutionnel ? Pour rester objectif, l'observatoire ne rend pas de verdict : il **compte ce que les autorités chargées de le dire ont jugé** (Conseil constitutionnel, et plus tard Conseil d'État et CEDH) et **mesure ce qui échappe à leur contrôle**. Exploration faite sur les décisions déjà collectées (fonds CONSTIT), lois des 15e à 17e législatures ; scripts d'exploration non versionnés (règles décrites ci-dessous, à reprendre dans le code).*

## Constats

**Texte exploitable.** Chaque décision a son texte intégral (`CONTENU`, HTML) ; normalisation nécessaire : espaces insécables, apostrophes typographiques (’). Le dispositif commence à « Article 1er. - ».

| Mesure (décisions DC sur les lois, 15e-17e, 150 décisions) | Formule repérée | Résultat |
|---|---|---|
| **Cavaliers législatifs** (article 45) | « ne présentent pas de lien, même indirect » … « adoptées selon une procédure contraire à la Constitution » | 44 décisions sur 150 en censurent, en 103 paragraphes (un paragraphe peut viser plusieurs articles) |
| **Cavaliers financiers** (domaine des lois de finances et de financement de la sécurité sociale) | « n'a pas sa place dans une loi de financement », « ne relève pas du domaine » | 29 paragraphes |
| **Dispositions sans portée normative** | « dépourvu(es) de portée normative » | 13 |
| **Réserves d'interprétation** (dispositif) | « sous la réserve énoncée … » | 98 |
| **Censures sur le fond** | « est / sont contraires à la Constitution » hors procédure | 118 paragraphes |
| **Norme méconnue identifiée** pour ces censures | « aux termes de l'article N de la Déclaration de 1789 / de la Constitution / de la Charte de l'environnement / du N alinéa du Préambule de 1946 », ou grief nommé (« méconnaît le droit au respect de la vie privée ») | **95 sur 118 (80 %)** |

Normes les plus citées dans les censures au fond (formulations à regrouper dans une liste fermée) : droit au respect de la vie privée (12), droits de la défense (6+), principe d'égalité devant la loi (6+), proportionnalité des peines (4), article 16 de la Déclaration de 1789, liberté d'expression et de communication, légalité des délits et des peines, séparation des pouvoirs, onzième alinéa du Préambule de 1946.

| Mesure (QPC, décisions depuis le 21/06/2017) | Résultat |
|---|---|
| Décisions QPC | 538 (conformité 282, réserves 46, non-conformité 181, autres) |
| Non-conformités dont le dispositif cite une loi datée | 168 sur 181 (9 citent un article de code, 4 sans référence lisible) |
| Délai entre la loi citée et la décision de non-conformité | **médiane 5,2 ans, maximum 80 ans** : temps pendant lequel une disposition jugée inconstitutionnelle s'est appliquée (approximation : la loi citée peut être celle de la rédaction en vigueur, « dans sa rédaction résultant de la loi … », à lire en priorité) |
| Effet différé de l'abrogation | lisible dans le champ `SOLUTION` (« Non conformité totale - effet différé ») ; la date de report est dans le dispositif (formule à préciser) |
| **Lois des 15e-17e législatures censurées ensuite en QPC** | **36, dont 15 jamais déférées au Conseil avant leur promulgation** |

## Faisabilité par indicateur

| Indicateur proposé | Faisabilité | Reste à faire |
|---|---|---|
| Cavaliers législatifs et financiers, par loi et par législature | **élevée** (formules constantes) | compter les articles visés (et non les paragraphes) ; contrôle sur un échantillon |
| Normes du bloc méconnues par les lois censurées | **bonne** (80 % par règles) | liste fermée des normes ; les 20 % restants : règles supplémentaires ou extraction assistée par LLM, **présentée comme telle**, précision mesurée et publiée |
| Réserves d'interprétation | élevée | rattacher chaque réserve à l'article de la loi |
| Durée d'application de dispositions jugées inconstitutionnelles (QPC) | **bonne** | lire la loi de la rédaction contestée ; ajouter l'effet différé à la durée |
| Angle mort du contrôle (lois jamais examinées par le Conseil, ni avant ni après) | élevée | croisement déjà possible (lois, décisions DC, QPC) |
| Griefs des saisines retenus ou écartés | moyenne | les griefs sont exposés dans les motifs, structure moins régulière |
| Alertes du Conseil d'État (avis publiés) suivies d'une censure | à explorer | nouvelle source (avis publiés depuis 2015) |

## Règle de méthode proposée

**Hypothèse et indicateurs publiés avant le calcul** (« pré-enregistrement », dans l'esprit des indicateurs définis a priori du cadrage), **résultats publiés quels qu'ils soient**. Le site dit ce que les juges ont constaté et ce qui n'a pas été examiné ; il ne qualifie pas une loi d'inconstitutionnelle de lui-même.
