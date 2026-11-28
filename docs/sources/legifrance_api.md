# API Légifrance (PISTE) : conditions d'utilisation et règles d'usage (09/11/2026)

*Source retenue pour retrouver la loi d'origine des dispositions censurées en QPC qui ne citent qu'un article de code (décision du porteur du 09/11/2026, `docs/sources/qpc_loi_origine.md`). CGU acceptées par le porteur le 09/11/2026 : `docs/sources/CGU_Legifrance_API_VF_15-12-2022.pdf` (version 1.0 du 15/12/2022).*

**À relire avant tout code qui appelle l'API, et à chaque courriel de la DILA annonçant une modification des CGU ou des quotas.** L'objectif est de ne jamais faire un usage non conforme : la DILA peut suspendre un compte **sans préavis** (art. VII.1).

## 1. Compte et application

- Compte PISTE du porteur (https://piste.gouv.fr), application de **production** dédiée à l'observatoire, abonnée à la seule API **Légifrance** (v2.4.2 au 09/11/2026 ; pas de validation préalable, CGU à accepter).
- L'application « SandBox » créée par défaut sert seulement aux essais : **aucun engagement de service** (art. IV.1), environnement utilisé par la DILA pour ses propres tests.
- Authentification OAuth 2.0 (« client credentials ») à chaque requête.

## 2. Identifiants : secrets (art. III.3, V.3)

- `client_id` et `client_secret` « strictement réservés à votre application », jamais publiés ni divulgués à un tiers.
- Rangés **seulement** dans `/etc/observatoire/backend.env` (VPS, posés par le porteur) et dans `.env` local (poste, non versionné). Jamais dans le dépôt, un journal, une capture, un message d'alerte ni la conversation avec l'agent.
- **En cas de fuite ou de doute** (surconsommation inexpliquée, publication par erreur) : réinitialiser les identifiants sur PISTE **au plus vite**, puis prévenir la DILA (`retours-legifrance-modernise@dila.gouv.fr`) et/ou l'AIFE (art. V.3).

## 3. Quotas (art. IV.3) : règles de l'observatoire

- La DILA limite le nombre de requêtes ou la bande passante, par seconde, minute et jour, pour l'application ou pour une méthode. Les quotas peuvent changer à tout moment (annoncés par courriel). Valeurs en vigueur : sur PISTE, onglet « Applications », l'application, « Actions », « Consulter les quotas ». **Quotas relevés par le porteur le 09/11/2026** (application de production) : les mêmes pour chacune des quelque 70 méthodes de l'API (`getArticleUsingPOST`, `searchUsingPOST`, `displayCodeUsingPOST`…), chaque méthode étant limitée par quatre règles :
  - 40 requêtes par seconde, et **20 requêtes par seconde** (la plus stricte s'applique : **20 par seconde**) ;
  - 500 000 requêtes par jour, et 1 000 000 par jour (la plus stricte : **500 000 par jour**).

  Les CGU prévoient aussi des quotas possibles pour l'ensemble de l'application ou en bande passante : on raisonne donc sur l'ensemble de nos appels, toutes méthodes confondues. Nos règles ci-dessous (1 requête par seconde au plus, 500 par exécution) restent **20 fois sous la limite par seconde et 1 000 fois sous la limite par jour**. À revoir si la DILA annonce une baisse des quotas.
- Notre besoin est très faible : environ 111 articles une fois (QPC de 2010 à 2024), puis quelques articles par mois.
- Règles à respecter dans le code, quels que soient les quotas affichés :
  1. **une seule requête à la fois**, espacée d'au moins 1 s ; plafond par exécution (par exemple 500 requêtes), au-delà duquel la tâche s'arrête et alerte ;
  2. **jamais deux fois la même question** : chaque réponse est conservée (comme les autres sources : date, adresse, empreinte) et réutilisée ; un article déjà résolu n'est pas redemandé ;
  3. réponse « trop de requêtes » (429) ou erreur serveur : **un seul nouvel essai**, après une longue attente, puis arrêt jusqu'à la nuit suivante ; jamais de boucle de réessais ;
  4. jeton OAuth réutilisé jusqu'à son expiration (pas un jeton par requête) ;
  5. aucun appel depuis le site public ni à la demande d'un visiteur : seulement depuis la collecte de nuit ou un script lancé à la main ;
  6. le nombre de requêtes de chaque exécution est journalisé, pour vérifier la consommation.

## 4. Disponibilité et fiabilité (art. IV.1, VI.1)

- **Aucune garantie** : objectif de 95 % par jour en production, soit jusqu'à plus d'une heure d'arrêt possible chaque jour, sans information préalable.
  - Conséquence : une panne de l'API ne doit rien effacer ; on garde les données déjà obtenues, on réessaie la nuit suivante, et l'alerte n'est envoyée que si l'échec se répète.
- Données **sans garantie d'exactitude, de complétude ni de fraîcheur**, et **non opposables** : seul le Journal officiel signé (PDF) fait foi.
  - Conséquences : précision du rattachement mesurée sur un échantillon avant publication ; mention sur le site, comme pour les autres sources.

## 5. Signaler une erreur dans les données

- Adresse de la DILA pour les anomalies de données ou de points d'entrée de l'API : **retours-legifrance-modernise@dila.gouv.fr** (art. VI.1, VIII).
- Chaque signalement est noté dans `AVANCEMENT.md` (journal) et, s'il change un chiffre publié, dans la page « Sources et corrections » du site.

## 6. Citer la source (art. IX, Licence ouverte Etalab 2.0)

- Données sous **Licence ouverte 2.0** : réutilisation libre, y compris commerciale, à condition de **mentionner la source et la date de sa dernière mise à jour**.
- Sur le site, à chaque fait issu de l'API : « Source : Légifrance (DILA), via l'API Légifrance, consulté le JJ/MM/AAAA », avec un lien vers l'article sur legifrance.gouv.fr.
- À ajouter lors de la mise en production :
  - la source dans la page de méthodologie et dans « Sources et corrections » ;
  - la licence dans la page des crédits (`frontend/app/utils/credits.ts` pour les images ; section des sources de données pour les données).

## 7. Méthodes utiles et premier essai (09/11/2026)

- Spécification officielle : `docs/sources/Legifrance.json` (Swagger 2.0, version 2.4.2, téléchargée par le porteur sur PISTE). Adresse de base : `https://api.piste.gouv.fr/dila/legifrance/lf-engine-app` ; jeton : `https://oauth.piste.gouv.fr/api/oauth/token` (OAuth 2.0, « client credentials », jeton valable une heure).
- Méthodes retenues :
  - `POST /list/code` (`codeName`, `states`, `pageSize` ≤ 100) : identifiant `LEGITEXT…` d'un code ;
  - `POST /consult/getArticleWithIdAndNum` (`id` du code, `num`, par exemple `L3213-2`) : l'article en vigueur et `articleVersions` (identifiant, état, `dateDebut`, `dateFin`). Limitation : un article ayant une version future (« en vigueur différée ») n'est pas trouvé ;
  - `POST /consult/getArticle` (`id` d'une version) : texte de la version et `lienModifications` (`linkType` : CREATION, MODIFIE, CODIFICATION… ; `textTitle`, `natureText`, `dateSignaTexte`).
- Formats : dates des versions en millisecondes depuis 1970 ; dates des liens en texte (`AAAA-MM-JJ`), « 2999-01-01 » quand elle est inconnue.
- Premier essai (09/11/2026, 6 requêtes en tout, espacées d'au moins 1 s) : `/search/ping` a répondu **500** (erreur interne de Légifrance ; l'abonnement est actif, sinon 401 ou 403) ; `/list/code`, `/consult/getArticleWithIdAndNum` et `/consult/getArticle` ont répondu 200. Ne pas utiliser `/search/ping` comme test de disponibilité.

## 8. Autres engagements

- **Responsabilité** (art. V.1, VI.2) : l'utilisateur est seul responsable de son usage, qui doit respecter la loi, la Licence ouverte et la protection des données personnelles. La DILA n'est responsable d'aucun dommage lié aux données ou à une panne.
- **Sécurité des équipements** (art. V.2) : correctifs à jour, pare-feu, pas de mot de passe mémorisé dans le navigateur, verrouillage des sessions. Le VPS les applique déjà (mises à jour automatiques, pare-feu) ; sur le poste du porteur, ne pas mémoriser le mot de passe PISTE dans le navigateur.
- **Données personnelles** (art. X) : la DILA conserve l'adresse électronique du compte et des statistiques d'usage (12 mois au plus). Notre usage n'interroge que des textes de loi.
- **Courriels de la DILA** à l'adresse du compte PISTE : modifications des CGU, des quotas, suspension. Le porteur les transmet à l'agent pour mise à jour de cette note.

## 9. Production : collecte de nuit (12/11/2026)

- **Client** : `backend/collecte/legifrance.py` (règles du § 3 appliquées dans le code et testées sans réseau, `tests/test_legifrance.py`). Chaîne de rattachement : `backend/donnees/legifrance.py`, reprise sans changement de `explorations/legifrance_qpc.py`.
- **Quand** : dans `manage.py collecter` (minuterie de nuit), avant la transformation. Les articles demandés sont ceux que la transformation **précédente** a laissés `non_rattache` (articles de code censurés en QPC dont la décision ne cite pas la loi) : un article nouveau est donc cherché la nuit qui suit son apparition.
- **Budget** : 400 requêtes par nuit, au-delà la suite attend la nuit suivante, sans alerte ; plafond de sûreté de 500, qui arrête la tâche avec une alerte.
- **Réponses gardées** : brut versionné (source `LEGIFRANCE`, identifiant = méthode et empreinte de la question, comme le cache de l'exploration), réponses 200 et 4xx sauf 401, 403 et 429 ; une réponse 429 ou 5xx n'est pas gardée et sera redemandée. Les **tables des matières** des codes (`/consult/legi/tableMatieres`, jusqu'à 20 Mo chacune) sont réduites à la liste de leurs articles (numéro, identifiant) ; l'empreinte gardée est celle de la réponse complète. Mesure locale : 614 réponses, 7 Mo.
- **Alertes** : 429 ou erreur serveur deux fois : arrêt, « interrompu » ; alerte seulement si la nuit précédente avait aussi été interrompue (§ 4). Jeton refusé, 401 ou 403 : alerte immédiate. Identifiants absents : aucune requête, sans alerte.
- **Journal** : chaque exécution est une `Collecte` (`api-legifrance`) dont le message donne le nombre de requêtes par méthode (règle 6).
- **Identifiants** : `PISTE_CLIENT_ID` et `PISTE_CLIENT_SECRET` dans `/etc/observatoire/backend.env`, posés par le porteur (`docs/exploitation.md`, § 7) ; les tests effacent ces variables et coupent le réseau (`backend/tests/conftest.py`).
- **Essai réel du 12/11/2026** (poste, budget de 30) : jeton obtenu, 29 réponses gardées (200 et 400), secret absent des réponses gardées.
