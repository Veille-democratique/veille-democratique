# Modèle de données — premier jalon (proposition)

*Tâche 10 d'`AVANCEMENT.md`. Proposition du 01/11/2026, **validée le même jour** (voir § 5). Fondée sur les constats de `docs/sources/` et les règles du cadrage (3.1, 9). Modèle conceptuel, indépendant du framework (Django ou FastAPI, cadrage 5), prévu pour PostgreSQL.*

## 1. Principes

1. **Traçabilité** (cadrage 2.2) : chaque fait stocké garde son identifiant dans la source, son lien vers la source primaire et la collecte qui l'a vérifié en dernier (date).
2. **Trois couches séparées** :
   - **brut** : ce que la source a publié, sans transformation, versionné ;
   - **faits** : entités normalisées, dérivées du brut par des règles écrites ;
   - **indicateurs** : résultats calculés selon une définition versionnée.
   L'interprétation (analyse LLM, hors jalon) aura sa propre couche, jamais mêlée aux faits (cadrage 2.3, 6).
3. **Rien n'est corrigé en silence** : toute valeur retenue qui diffère de la source (ex. numéro de loi erroné dans CONSTIT) passe par une table de corrections justifiées.
4. **Rattachements explicites** : quand un lien est déduit et non lu (motion → engagement par ordre chronologique, par exemple), le mode de rattachement est stocké avec le lien.

## 2. Schéma d'ensemble

```
            ┌──────────────── PROVENANCE ────────────────┐
            │ Collecte ──< EnregistrementBrut (versions)  │
            └──────────────────────┬─────────────────────┘
                                   │ dérive
┌──────────────────────────────── FAITS ───────────────────────────────────┐
│ Legislature ──< Session      GroupePolitique ──< AppartenanceGroupe       │
│ DossierLegislatif ──< Engagement49_3 ──< MotionCensure >── Scrutin        │
│        │                    │                                 │          │
│        └──< Loi >───────────┘ (texte concerné)    ScrutinGroupe          │
│              ^                                                            │
│              └── DecisionCC                                               │
│ Correction (sur n'importe quel fait)                                      │
└───────────────────────────────────┬──────────────────────────────────────┘
                                    │ calcule
            ┌──────────── INDICATEURS ─────────────┐
            │ DefinitionIndicateur (versionnée)     │
            │   ──< ResultatIndicateur              │
            └───────────────────────────────────────┘
```

### Diagramme (MCD)

![MCD complet](mcd/mcd.svg)

MCD complet, **généré depuis les modèles Django** (28/11/2026) : `docs/mcd/mcd.dot`, `mcd.svg`, `mcd.png`. Il ne s'écrit
plus à la main : après toute modification du modèle, lancer `python manage.py generer_mcd` dans `backend/` (Graphviz
requis pour le SVG et le PNG). Le test `test_mcd_a_jour` échoue si `mcd.dot` diffère de ce que produit le code.
Les diagrammes `mcd_jalon2` et `mcd_jalon3` gardent les propositions validées avant les migrations de ces jalons
(historique) ; l'ancien `mcd_jalon1`, tenu à la main, est remplacé par `mcd`.

## 3. Entités

### 3.1 Provenance

**Collecte** : un téléchargement d'un fichier source.
- `source` (AN_DOSSIERS, AN_SCRUTINS, AN_ACTEURS, CONSTIT, DOLE ; depuis : SENAT_*, CC_*, LEGIFRANCE, JORF et CE_DECISIONS, § 8), `legislature` (si applicable), `url`, `nom_fichier`
- chaque code de `source` a un libellé lisible (`Source`, `collecte/models.py`), publié par `/api/collectes` dans `source_libelle` et affiché sur la page Sources et corrections ; libellés reformulés le 13/12/2026 (« Assemblée nationale » au lieu de « AN », migration `collecte` 0018, sans effet sur les données)
- `date_collecte`, `last_modified` (en-tête HTTP), `md5_publie` (AN uniquement), `md5_calcule`, `taille`
- `chemin_local` (archive conservée hors Git, décision du 01/11/2026), `statut` (ok, échec, MD5 discordant)

**EnregistrementBrut** : un objet source (un dossier, un scrutin, une décision) dans une version donnée.
- `source`, `identifiant_source` (ex. `DLR5L17N50975`, `VTANR5L17V519`, `CONSTEXT000039795179`)
- `empreinte` (hash du contenu), `contenu` (JSON ; XML converti ou conservé tel quel)
- `premiere_collecte`, `derniere_collecte` (vérification), `remplace` (version précédente)
- Une nouvelle version n'est créée que si l'empreinte change : on garde ainsi l'historique des corrections faites par les sources (ex. 214 décisions remplacées dans les incréments CONSTIT). Une source peut revenir à un contenu déjà publié (A → B → A, par exemple un ordre de liste inversé puis rétabli) : c'est une nouvelle version comme une autre, d'où l'absence d'unicité sur (source, identifiant, empreinte) ; seule l'unicité de la version courante est imposée (correctif du 04/11/2026, revue de code C1).

### 3.2 Référentiels

**Legislature** : `numero`, `date_debut`, `date_fin`.

**Session** : `annee_parlementaire` (ex. `2024-2025`), `type` (ordinaire, extraordinaire), `date_debut`, `date_fin`. Calculée par la date selon l'article 28 de la Constitution (décision du 01/11/2026) ; le code `sessionRef` des scrutins est conservé sur le scrutin (`session_ref_source`) comme contrôle.

**GroupePolitique** (ajout du 01/11/2026, tâche 8) : `uid` (organe AN, ex. `PO845413`), `libelle`, `libelle_abrege` (ex. `LFI-NFP`), `date_debut`, `date_fin`, `legislature`. Source : AMO30.

**AppartenanceGroupe** : `acteur` (uid AN du député), `groupe`, `qualite` (membre, apparenté, non-inscrit), `date_debut`, `date_fin`. Source : AMO30 (mandats de type `GP`, hors mandats de présidence en doublon). Donne la composition de l'Assemblée à toute date. `place_hemicycle` et `circonscription` (ajoutée le 05/11/2026) viennent du mandat de député (`ASSEMBLEE`) en cours au début de l'appartenance ; l'AN ne publie le numéro de siège que pour une partie des mandats (environ 87 % pour la 17e, 63 % pour la 16e, 25 % pour la 15e).

**Depute** (ajouté le 05/11/2026) : `uid` (acteur AN), `civilite`, `prenom`, `nom`, `nom_tri` (`etatCivil.ident` d'AMO30) ; lien vers la fiche du député sur le site de l'AN. Sert à la liste nominative de la page Composition (`/api/deputes?date=…&groupe=…`).

**Composition du Sénat** (ajoutée le 23/11/2026, jalon 5 ; source : base des sénateurs, `export_sens.zip` de data.senat.fr, collectée chaque nuit, source `SENAT_SENATEURS`) :
- **GroupeSenat** : `code` (code du Sénat, stable quand le groupe change de nom : `UMP` = « Les Républicains » depuis 2015), `abrege` et `libelle` actuels. Ni couleur ni place dans l'hémicycle : le Sénat n'en publie pas, et la charte interdit de choisir une couleur de parti (décision du porteur du 23/11/2026 : barres neutres).
- **LibelleGroupeSenat** : nom d'un groupe sur une période (`groupe`, `date_debut`, `date_fin`, `abrege`, `libelle` ; table `libgrppol`). La page affiche le nom à la date choisie (SOCR en 2019, SER depuis le 05/10/2020).
- **Senateur** : `matricule`, `civilite`, `prenom`, `nom`, `nom_tri`. Ni date de naissance, ni adresse, ni courriel ne sont gardés. `url_source` : adresse de la fiche sur senat.fr, lue dans les deux listes publiées par le Sénat (sénateurs en fonction, anciens sénateurs de la Ve République), car elle ne se déduit pas sûrement des noms de la base (« de_la_provote_sonia19735d » pour « LA PROVOTE_SONIA ») ; vide si ces listes étaient illisibles lors de la collecte.
- **AppartenanceGroupeSenat** : `senateur`, `groupe`, `qualite` (membre, apparenté, rattaché), `date_debut`, `date_fin` (table `memgrppol`, appartenances terminées après le 21/06/2017). Chaque appartenance est **coupée aux dates des mandats de sénateur** (table `elusen`) : une appartenance peut survivre au mandat dans la base (ministre remplacé, démission). Avec cette coupe, on compte de 345 à 348 sénateurs chaque jour depuis 2017, les écarts venant des sièges vacants ; sans elle, on en comptait jusqu'à 350. Les appartenances sans date de début (anciennes, encore actives en 2017-2020) commencent au 01/01/1900. API : `/api/senat/composition?date=…`, `/api/senateurs?date=…&groupe=…`.

**Theme** (ajouté le 06/11/2026) : `libelle`, `slug` (unique ; un libellé qui ne diffère que par la casse ou un accent rejoint le thème existant). Thèmes attribués par le Sénat (`promulguees.csv` de data.senat.fr, docs/sources/senat_themes.md).

**LoiTheme** (ajouté le 06/11/2026) : `loi`, `theme`, traçabilité (`FaitSource` : ligne brute du fichier du Sénat, `url_source` = dossier de la loi au Sénat, en https). Rattachement par le numéro de la loi ; une loi peut avoir plusieurs thèmes. Les thèmes servent aux filtres des listes et aux pages par thème, **pas au calcul des indicateurs**.

### 3.3 Faits

Chaque fait porte : `identifiant_source`, `url_source`, `enregistrement_brut` (version utilisée), `date_verification`.

| Entité | Champs principaux | Source |
|---|---|---|
| **DossierLegislatif** | `uid`, `titre`, `procedure_code`, `procedure_libelle`, `legislature`, `date_procedure_acceleree` (G7, 04/12/2026 : premier acte « engage la procédure accélérée », vide sinon) | AN |
| **Loi** | `numero` (unique, ex. `2019-486`), `date_promulgation`, `titre`, `nature` (ordinaire, organique, finances, financement SS, traité, constitutionnelle), `dossier` (optionnel), `nor`, `url_legifrance`, `presente_AN`, `presente_DOLE` | AN, DOLE |
| **Engagement49_3** | `uid` (acte AN), `date`, `declaration` (`DECLANR5L…`), `dossier_engagement`, `dossier_texte`, `lecture` (CMP, ANNLEC, ANLDEF…), `budgetaire` (oui/non, déduit de la procédure du texte), `session` | AN |
| **MotionCensure** | `identifiant` (vide en 15e), `dossier`, `date_depot`, `alinea` (2 ou 3), `engagement` (optionnel), `mode_rattachement_engagement` (structurel, voteRef, séquentiel, dossier+date), `scrutin` (optionnel), `mode_rattachement_scrutin`, `statut` (votée, non votée, retirée) | AN dossiers + scrutins |
| **Scrutin** | `uid`, `numero`, `date`, `session`, `session_ref_source`, `type` (MOC, SPO, SPS…), `titre`, `sort`, `pour`, `contre`, `abstentions`, `seuil` (`nbrSuffragesRequis`) | AN scrutins |
| **ScrutinGroupe** | `scrutin`, `groupe` (→ GroupePolitique), `nombre_membres`, `pour`, `contre`, `abstentions` | AN scrutins (composition, tâche 8) |
| **DecisionCC** | `ecli` (unique), `numero`, `nature_qualifiee` (DC01 à DC04), `date`, `solution_brute`, `issue_principale` (conformité, NC partielle, NC totale, autre), `reserves`, `declassement_organique`, `effet_differe`, `annexe` (récusation, irrecevabilité…), `loi` (optionnel), `url_cc`, `legislature` (selon la date) | CONSTIT |

**Correction** : `entite`, `identifiant`, `champ`, `valeur_source`, `valeur_retenue`, `justification`, `preuve` (ex. « AN et DOLE donnent 2020-366 »), `date`. Les corrections sont publiées avec la méthodologie.

### 3.4 Indicateurs

**DefinitionIndicateur** : `code` (I1, I2, I3), `version`, `date`, `texte_methode` (publié), `reference_journal` (cadrage 9). Une définition modifiée = une nouvelle version, jamais une réécriture.

**ResultatIndicateur** : `definition` (version), `periode_type` (législature, année parlementaire, session, année parlementaire dans une législature — `17/2023-2024`, pour qu'une année à cheval sur deux législatures ne mélange pas leurs chiffres dans le drill-down, ajouté le 05/11/2026), `periode`, `ventilation` (ex. budgétaire / autres, alinéa 2 / 3, DC03 / DC04), `valeur`, `numerateur`, `denominateur`, `date_calcul`, `lot`. Les résultats publiés sont figés : on peut toujours retrouver d'où vient un chiffre affiché à une date donnée. Index `resultat_dernier` (`definition`, `date_calcul` décroissante, migration `indicateurs` 0008, 14/12/2026) : il sert la recherche du dernier lot d'un indicateur (`ResultatIndicateur.dernier(code)`, une requête par version de la définition).

**LotCalcul** (14/12/2026, audit de qualité du 13/12, A2 ; migration `indicateurs` 0009) : une exécution du calcul, `id` (UUID, publié comme « lot » par l'API et les exports), `date_calcul`, `collectes` utilisées. `ResultatIndicateur.lot` est une clé étrangère vers lui (colonne `lot` inchangée). Avant, les collectes étaient reliées à chaque résultat : 164 000 liens par nuit pour 7 700 résultats et 21 collectes, la plus grosse table de la base. La migration reprend les lots existants sans perte (date du premier résultat, collectes de ses résultats) et se défait. **Conservation** (décision du porteur du 14/12/2026) : à la fin d'un calcul réussi, `calculer_indicateurs` supprime les lots de plus de 30 jours **avant le dernier lot** (pas avant aujourd'hui), avec leurs résultats : si le calcul échoue plus d'un mois, rien n'est supprimé (`LotCalcul.purger`).

## 4. Hors du premier jalon (prévu, non modélisé)

- Votes nominatifs (par député), acteurs et mandats : comparaisons par élu (cadrage 3.2).
- Sénat, amendements, textes intégraux des lois.
- **AnalyseLLM** : table distincte (`texte`, `prompt_version`, `modele`, `date`, `resultat`, `statut_relecture`), affichée comme interprétation (cadrage 6).

## 5. Arbitrages (01/11/2026)

1. **Historique des données sources** : stocké en base (`EnregistrementBrut`, JSON), nouvelle version seulement si le contenu change ; **sans les votes nominatifs** pour le premier jalon (≈ 0,1 à 0,15 Go, croissance de 50 à 100 Mo par an). Archives fichiers conservées 30 jours, et seulement si leur MD5 a changé.
2. **Résultats des indicateurs** : figés à chaque calcul (`ResultatIndicateur`, avec la version de la méthode et les collectes utilisées), recalcul toujours possible.
3. **Scrutins** : tous les scrutins des 15e à 17e législatures (environ 18 000), en synthèse avec la ventilation par groupe (`ScrutinGroupe`), sans les votes nominatifs. Ils servent aux sessions (tâche 7), à la composition de l'Assemblée (tâche 8) et aux jalons suivants.

## 6. Jalon 2 : proposition du 11/11/2026, validée le même jour (§ 6.4)

*Proposition écrite avant toute migration, à partir des définitions (`docs/jalon2/jalon2-definitions.md`, v0.5) et des explorations (`explorations/axe_c_censures.py`, `c5_articles.py`, `c3a_lois.py`, `c3b_lois.py`, `legifrance_qpc.py`, `correspondance_tables_cc.py`, `conseil_composition.py`). Diagramme : `docs/mcd/mcd_jalon2.svg` (entités nouvelles en bleu, entités existantes modifiées en orange, avec leurs seuls changements). Après validation, le MCD du premier jalon sera complété et les migrations écrites. Les principes du § 1 restent inchangés : brut versionné, faits tracés, rattachements explicites, résultats figés.*

### 6.1 Ce qui change dans les entités existantes

| Entité | Changement | Raison |
|---|---|---|
| **Collecte**, **EnregistrementBrut** | sources nouvelles : `CC_TABLES` (tables analytiques du Conseil, PDF annuels), `LEGIFRANCE` (réponses de l'API PISTE gardées comme brut : historique des versions d'un article, texte d'une loi), `CC_DECISIONS` (12/11/2026 : pages du site du Conseil des décisions absentes de CONSTIT, lues une fois ; la transformation ne s'en sert que tant que CONSTIT ne les publie pas, `docs/sources/site_cc.md`). Le fichier `promulguees.csv` du Sénat, déjà collecté pour les thèmes, sert aussi de liste des lois depuis 2010 | traçabilité de chaque rattachement ; une réponse de Légifrance est une source comme une autre (règles d'usage : `docs/sources/legifrance_api.md`) |
| **Legislature** | aucun changement : la 13e et la 14e sont déjà lues dans les fichiers AMO30 de l'AN (12e à 17e, vérifié le 11/11/2026) | période du jalon 2 |
| **Loi** | depuis 2010, toutes les lois promulguées (liste du Sénat, contrôlée par DOLE et l'AN) ; en plus, les **lois plus anciennes** atteintes par une QPC (jusqu'à 1881), marquées `hors_periode`. Champs ajoutés : `cid_legifrance` (U ?, ex. `JORFTEXT000000877119`), `date_publication` ?, `epoque` (avant 1959, 1959 – 29/10/1974, 1974-2009, depuis 2010 ; calculée par la date), `presente_senat`, `hors_periode`. `numero` devient facultatif : une loi ancienne peut n'avoir qu'une date (« loi du 29 juillet 1881 ») ; l'unicité passe alors par `cid_legifrance`, ou, pour une loi absente de Légifrance (loi d'Empire de 1873, deux lois de 1941), par `cle_date` (U ?, sa date ; décision du porteur du 14/11/2026). Lois citées par leur seule date : fichier versionné `donnees/referentiels/lois_anciennes.csv` | dénominateurs de C1 et C3a ; ventilation par époque de C3b |
| **DecisionCC** | accueille les **QPC** : `nature` (DC, QPC), `nature_qualifiee` facultative (DC01 à DC04 pour les DC), `date_saisine` ? (version de départ du rattachement QPC), `changement_circonstances` (formule repérée, C3b catégorie 3). `loi` reste la loi déférée (DC) | C1, C3a, C3b portent aussi sur les QPC |
| **DefinitionIndicateur** | codes nouveaux : C1, C3a, C3b, C5, H | même règle : une définition modifiée est une nouvelle version |
| **ResultatIndicateur** | `borne_basse` ?, `borne_haute` ? (marge de Wilson à 95 %) ; `serie` (`decision_cite_loi`, `avec_rattachements_probables`, `avec_lois_visees` (C3a, 14/11/2026), vide) ; `incomplet` (troncature des QPC à 5 ans) ; types de période en plus : `annee_promulgation`, `epoque_loi` | effectifs et marges publiés (décision du 10/11/2026) ; deux séries côte à côte pour les QPC « code seul » |

### 6.2 Entités nouvelles

**Censure** : une conclusion de censure dans les motifs d'une décision (unité du repérage, `axe_c_censures.py`).
- `decision` (FK), `rang` (ordre dans la décision), `paragraphes` (numéros des paragraphes du raisonnement, ex. `58-63`), `motif` (fond, cavalier, cavalier financier, entonnoir, procédure), `par_consequence` (censure « par voie de conséquence », qui reprend le motif de la précédente), `extrait` (conclusion, 900 derniers caractères), `regles_version` (version des règles de lecture).
- Une décision sans censure n'a aucune ligne. Les fausses censures écartées par les règles (griefs, lien reconnu) ne sont pas stockées : les règles sont publiées et versionnées.

**DispositionCensuree** : ce que la censure vise ; unité de C5 (l'article de la loi déférée) et maillon vers la loi d'origine pour C1 et C3b.
- `censure` (FK), `article` (numéro dans la loi déférée pour une DC, ex. `58` ; pour une QPC, l'article visé tel que la décision le cite, ex. `article L. 7342-9 du code du travail`), `mots` ? (mots censurés, quand la décision les cite), `au_dispositif` (l'article figure au dispositif : seules ces lignes sont comptées).
- `loi_origine` (FK Loi ?) : la loi qui a écrit la disposition ; pour une DC, la loi déférée.
- `mode_rattachement` : `deferee` (DC), `decision_numero`, `decision_date` (la QPC cite la loi), `historique_legifrance` (remontée des versions de l'article : « rattachement probable »), `non_rattache` (exclu des ratios, signalé).
- `ordonnance` (les mots viennent d'une ordonnance : catégorie publiée à part, hors des séries par législature), `loi_ratification` (FK Loi ?).
- `brut_legifrance` (FK EnregistrementBrut ?) : la réponse de l'API qui justifie un rattachement par l'historique.

**SaisineDC** (ajoutée le 14/11/2026, décision du porteur) : une loi déférée au Conseil avant sa promulgation (C3a, C3b).
- `loi` (FK), `origine` (`constit` : décision DC de CONSTIT ou du site du Conseil ; `senat` : colonne « Décision du CC » de la liste des lois promulguées du Sénat), `decision` (numéro de la décision DC, vide pour le Sénat), `date_decision` ?, `solution` (telle que la source la publie), traçabilité (`FaitSource`). Unicité : (`loi`, `origine`, `decision`).
- Toutes les décisions DC de CONSTIT depuis 1959 (élément `LOI_DEF`), y compris celles antérieures aux législatures connues, que `DecisionCC` ne garde pas : une loi de 1974-2009 censurée en QPC doit pouvoir être reconnue comme déférée. Les deux sources se complètent (`docs/sources/c3a_lois.md`). Seules les lois présentes dans `Loi` sont reliées ; la date ne sert qu'aux lois sans numéro.

**LoiCiteeQPC** (ajoutée le 14/11/2026, décision du porteur) : une loi que désigne une décision QPC depuis 2010, avec ou sans censure (C3a : loi examinée en QPC).
- `decision` (FK DecisionCC, QPC), `loi` (FK), `mode` (`decision_numero`, `decision_date` : citée dans la phrase de saisine ou au début des motifs ; `visa` : seulement visée, « Vu la loi n° … »), traçabilité. Unicité : (`decision`, `loi`).
- Seules les lois déjà connues sont reliées (aucune loi n'est créée par cette table). Les QPC qui ne citent qu'un article de code n'y ont pas de ligne : C3a est une borne haute.

**FamilleNorme** (référentiel) : `numero` (1 à 7), `libelle`, `dans_h` (familles 1, 2, 3 et 5). Tiré des définitions, § 2.

**RubriqueTable** : une rubrique des tables analytiques du Conseil.
- `cle` (U : intitulés sans accents, espaces ni ponctuation, sans le titre de premier niveau ; stable d'une année à l'autre, contrairement aux numéros, et insensible aux lettres espacées de certains PDF ; précisé le 11/11/2026), `chemin` (intitulés affichés, de la table la plus récente), `numero_annee` ? (numéro dans la dernière table lue), `parent` (FK RubriqueTable ?, en cascade : les rubriques sont reconstruites à chaque transformation).

**CorrespondanceRubrique** : la table de correspondance publiée (rubrique → famille).
- `rubrique` (FK), `famille` (FK), `origine` (`ecrite` ou `deduite_du_parent`, signalée par courriel), `version`, `date`.
- Source de vérité : le fichier versionné du dépôt, lu par le code et testé (décision du 08/11/2026). La table en est une copie, rechargée à chaque calcul, pour les jointures et l'API.

**ClassementTable** : un passage d'une décision rangé par le Conseil sous une rubrique.
- `decision` (FK), `paragraphes`, `rubrique` (FK), `annee_table`, `extrait` (texte du passage, reproduit sans altération avec citation du site, conformément aux mentions légales du Conseil), `brut` (FK EnregistrementBrut : le PDF de la table).

**ClassementCensure** : la famille retenue pour une censure au fond (C1, H).
- `censure` (OneToOne), `famille_principale` (FK), `familles_secondaires` (M2M FamilleNorme), `origine` (`tables` ou `provisoire`, quand les tables ne couvrent pas encore la décision), `departage` (`aucun`, `regles`, `par_defaut`), `norme_lue` (norme nommée par les règles de lecture), `regles_version`.
- Familles **comptées** (décision du porteur du 11/11/2026, sans champ en base) : elles se déduisent de l'origine, par `donnees.correspondance.familles_comptees`. Classement `tables` : la famille principale et chaque autre droit (1 à 5) des familles secondaires ; la famille 6 n'est qu'indiquée. Classement `provisoire` : la famille principale seule, les secondaires ne sont qu'indiquées.
- Recalculé à chaque mise à jour des tables : une censure passe de `provisoire` à `tables` sans intervention.

**MembreConseil** et **PresenceDecision** (facteur confondant : composition du Conseil).
- MembreConseil : `nom`, `qualite` (nommé, membre de droit), `autorite_nomination` ?, `date_debut_officielle` ?, `date_fin_officielle` ?, `source_officielle` (URL : page du membre sur le site du Conseil, colonne `page` du fichier versionné, depuis le 14/11/2026 ; à défaut, la liste des membres).
- PresenceDecision : `decision` (FK), `membre` (FK), lue dans la formule « où siégeaient », et `role` (président de la séance, ou membre « exerçant les fonctions de Président » ; vide pour les autres membres ; ajouté le 14/11/2026). MembreConseil est rempli depuis le fichier versionné `backend/donnees/referentiels/membres_conseil.csv` (dates officielles relevées sur le site du Conseil, décision du porteur du 14/11/2026) ; un nom lu dans une décision et absent du fichier déclenche une alerte.

**NominationConseil** (nominations au Conseil constitutionnel depuis 1959 ; étude du 05/12/2026, `docs/synthese/etude-nominations-conseil.md`) : un membre par fiche du site du Conseil (`identifiant_source` = chemin de la fiche, `url_source` = son adresse). `nom`, `qualite` (nommé, membre de droit), `autorite` (Président de la République, du Sénat, de l'Assemblée nationale ; vide : de droit), `titulaire` (personne qui exerçait l'autorité à la date de nomination, d'après le fichier versionné `backend/donnees/referentiels/autorites_nomination.csv` ; vide au-delà de sa date de lecture), `date_nomination` ?, `date_debut` ?, `date_fin` ? (vide : en fonction), `texte_fonction`, `texte_nomination`, `observation` (tels que la page des membres les écrit), `fiche` (JSON : rubriques du parcours `[{rubrique, sous_rubrique, lignes}]`, dans l'ordre et avec les titres du Conseil). Source `CC_MEMBRES` : page « Les membres depuis 1959 », lue chaque nuit ; fiches du plan du site, lues une fois chacune. Reconstruite à chaque transformation ; indépendante de MembreConseil (depuis 2010, présences dans les décisions).

**VoteCommissionNomination** (votes des commissions des lois sur ces nominations, depuis 2010 ; 05/12/2026) : une ligne par commission et par nomination (article 13, dernier alinéa, et article 56 de la Constitution), relevée à la main dans son compte rendu et chargée depuis le fichier versionné `backend/donnees/referentiels/votes_nominations_conseil.csv` (contrôle : votants = blancs ou nuls + exprimés, exprimés = pour + contre). `nomination` ? (→ NominationConseil, même personne nommée à 30 jours au plus du vote, avant ou après : le Conseil date certaines nominations de 2013 avant le vote ; vide pour le nouveau mandat de Claire Bazy Malaurie en 2013, que la page du Conseil ne distingue pas), `nom`, `autorite`, `chambre` (an, senat), `date`, `votants` ?, `blancs_nuls` ?, `exprimes` ?, `pour` ?, `contre` ? (vides : audition sans vote, février 2010), `url_source` (compte rendu), `remarque`. Pas d'enregistrement brut : la source est le compte rendu. Reconstruite à chaque transformation, après NominationConseil. API : `/api/conseil/nominations/votes` (addition des deux commissions et seuil des trois cinquièmes calculés).
- Les revirements de jurisprudence attendent une source extérieure : non modélisés pour l'instant.

### 6.3 Ce qui n'est pas stocké

- Les **taux** (C1, C3a, C3b, C5, H) ne sont pas des faits : ils sont calculés depuis les entités ci-dessus et figés dans `ResultatIndicateur`, comme au premier jalon.
- « Loi examinée » (C3a) et « jamais déférée » (C3b) sont **déduits** au moment du calcul des saisines (`SaisineDC`) et des citations (`LoiCiteeQPC`), elles-mêmes lues dans les sources à chaque transformation, jamais saisis.
- Les **échantillons de contrôle** et leurs lectures restent dans `docs/sources/` (fichiers versionnés) : ils documentent la méthode, ils ne sont pas des données du site.

### 6.4 Décisions du porteur (11/11/2026)

1. **Lois anciennes dans `Loi`**, marquées `hors_periode`, plutôt qu'une table séparée : un seul rattachement, et ces lois sont exclues des dénominateurs. `numero` devient facultatif ; `cid_legifrance` assure l'unicité quand il manque, sinon `cle_date` (loi absente de Légifrance, sourcée par la décision qui la cite, 14/11/2026).
2. **QPC dans `DecisionCC`**, avec `nature` (DC, QPC), plutôt qu'une table `DecisionQPC`.
3. **Correspondance** : le fichier versionné du dépôt fait foi, lu par le code et testé ; la base en garde une copie, rechargée à chaque calcul, pour les jointures et l'API.
4. **Extrait des tables stocké** et montré au lecteur, reproduit sans altération, avec « Source : conseil-constitutionnel.fr » et un lien vers la table à chaque affichage (mentions légales du Conseil).

**Mis en œuvre le 11/11/2026** : modèles Django et migrations (`donnees` 0008 et 0009, `collecte` 0005, `indicateurs` 0005), familles de normes chargées par migration, MCD complet (alors `docs/mcd/mcd_jalon1.dot`, cadre « Faits du jalon 2 » ; aujourd'hui `docs/mcd/mcd.dot`, généré), tests (`tests/test_modeles_jalon2.py`). Les tables du jalon 2 sont vides tant que la transformation ne les remplit pas ; les pages du premier jalon ne lisent que les décisions DC. Une contrainte impose à chaque loi un numéro ou un identifiant Légifrance.

## 7. Jalon 3 : proposition du 19/11/2026, validée le même jour (§ 7.5)

*Proposition écrite avant toute migration, à partir des définitions (`docs/jalon3/jalon3-definitions.md`) et des explorations (`explorations/cr_listes.py`, `cr_classer.py`, `cr_indicateurs.py`). Diagramme : `docs/mcd/mcd_jalon3.svg` (entités nouvelles en bleu, entités existantes reliées en gris ; validé le 19/11). Toute la chaîne tourne sur le poste du porteur (décision du 19/11) : collecte des comptes rendus, extraction, classement par l'API. Le VPS reçoit des fichiers et les **importe** ; il ne télécharge pas les comptes rendus. Les principes du § 1 sont adaptés : la source primaire est le compte rendu de l'Assemblée, cité par un lien sur chaque occurrence ; le brut (archives syceron) reste sur le poste ; chaque import est tracé.*

### 7.1 Entités nouvelles (application `listes`)

**Expression** : une fiche du registre public (`docs/jalon3/registre.json`, définitions § 8). Elle est rechargée depuis ce fichier, qui fait foi, à chaque import.
- `liste` (« I7 disqualifier les arbitres », « famille migrations »…), `expression` ; unicité (`liste`, `expression`) : « khmers verts » a deux fiches, une par liste.
- `variantes` (liste de textes), `motif` (expression régulière, texte sans longueur maximale depuis le 26/11/2026 : les motifs des cadres de la liste I9 dépassent 900 caractères), `voie`, `inscription` (date), `retrospective`, `statut` (`active`, `retiree`, `hors_liste`, `en_attente` depuis le 28/11/2026), `date_retrait` ?, `raison_retrait`, `limites`.

**Seance** : une séance publique dont le compte rendu contient au moins une occurrence.
- `uid` (U, ex. `CRSANR5L17S2025O1N225`), `legislature` (FK), `jour`, `url_compte_rendu` (page de la séance sur le site de l'Assemblée).

**Occurrence** : un emploi repéré d'une ou plusieurs expressions dans un paragraphe (`cr_listes.py`).
- `uid` (U, ex. `CRSANR5L17S2025O1N225-305-917`), `seance` (FK), `forme` (texte exact trouvé), `extrait` (environ 400 caractères de part et d'autre), `debut`, `fin` (position de l'expression dans l'extrait).
- `categorie` (`depute`, `senateur` depuis le jalon 5, `gouvernement`, `autre`), `qualite` (lue dans le compte rendu), `orateur` (nom, pour les députés et les membres du Gouvernement seulement : question 2), `groupe_sigle` (sigle du groupe à la date de la séance, vide hors députés), `groupe` (FK GroupePolitique ?, quand le sigle est reconnu), `acteur` (depuis le 27/11/2026 : uid AN du député, `PA…`, ou matricule du sénateur, vide pour les autres orateurs ; sert au lien vers la fiche du parlementaire, dont l'adresse est lue dans `Depute.url_source` ou `Senateur.url_source`), `interruption`.

**OccurrenceExpression** : rattachement d'une occurrence à une expression, une ligne par liste (une occurrence de « khmers verts » compte dans I8 a et dans la famille militants écologistes, jamais additionnées).
- `occurrence` (FK), `expression` (FK) ; unicité du couple.

**Classement** : la classe retenue pour une occurrence (définitions § 7).
- `occurrence` (OneToOne), `classe` (`emploi`, `mise_a_distance`, `hors_sujet`, `indecis`), `justification` (phrase du modèle, publiée), `consignes` (ex. `v7`), `empreinte_consignes`, `modele`, `effort`.
- `corrige` et `motif_correction` : classe corrigée par la relecture de l'agent (`docs/jalon3/corrections-relecture.csv`), affichée comme telle.

**VolumeMensuel** : mots prononcés en séance par mois (dénominateur des taux) et les trois mots témoins.
- `legislature` (FK), `mois` (premier jour du mois), `mots`, `amendement`, `commission`, `article` ; unicité (`legislature`, `mois`).

**ImportListes** : trace de chaque import.
- `date`, `consignes`, `occurrences` (nombre), `fichiers` (nom et empreinte SHA-256 de chaque fichier importé), `commit` (version du dépôt qui a produit les fichiers).
- `sources` (ajouté le 20/11/2026, demande du porteur) : archives de l'Assemblée utilisées (comptes rendus des 15e, 16e et 17e législatures, référentiel AMO30), chacune avec son adresse, sa date de publication, le MD5 publié par l'Assemblée et le MD5 calculé sur la copie du poste. Écrit par `explorations/cr_sources.py` dans `sources.json` ; affiché sur la page /methode/listes-de-mots (« Fichiers sources »), comme aux jalons 1 et 2. Un import sans `sources.json` (dossier antérieur) laisse la liste vide.

**Jalon 5 (22/11/2026, décision du porteur : Sénat ajouté, chiffres séparés par chambre)** : `Seance.chambre` et `VolumeMensuel.chambre` (`an`, `senat` ; `an` par défaut) ; `legislature` devient facultative (vide au Sénat, qui ne suit pas les législatures ; unicité de `VolumeMensuel` sur chambre, législature et mois, les vides étant égaux) ; catégorie d'orateur `senateur`. Au Sénat, `groupe_sigle` porte le code du groupe à la date de la séance (ODSEN_HISTOGROUPES, `docs/sources/senat_comptes_rendus.md`), sans lien vers `GroupePolitique` (référentiel de l'Assemblée). Une séance du Sénat est un jour de séance (`SEN` + date), comme le fichier publié. Migration `listes` 0003.

**Réception en séance (26/11/2026, étape 2 du plan du rapport du 25/11, décision du porteur)** : `ImportListes.reception` (JSON, vide par défaut) garde le taux de base de chaque législature de l'Assemblée : nombre de mots tirés au sort, nombre suivi d'applaudissements, nombre suivi de protestations ou exclamations, et la graine du tirage. Il est calculé sur le poste, qui seul a les comptes rendus complets (`explorations/cr_reception.py base`, fichier `reception.json` de l'envoi), et vérifié à l'import. La réaction qui suit chaque emploi n'est pas stockée : le VPS la relit dans l'extrait (`backend/listes/reception.py`, même règle). Définitions : `docs/jalon5/reception-en-seance.md`. Migration `listes` 0004.

**Liste d'attente et formulaire « Proposer un mot » (28/11/2026, décisions du porteur du 26/11 et du 28/11)** : migrations `listes` 0007 et 0008.
- `Expression.statut` reçoit la valeur `en_attente` (« en attente » dans le registre) : mot jamais employé en séance, inscrit avec la liste où il entrera. `Expression.entree` (date ?) : jour de la séance de son premier emploi classé « emploi ». À chaque import, une fiche en attente qui a un tel emploi passe à `active` et prend cette date ; sinon elle reste en attente, ses occurrences (mises à distance, hors sujet) ne sont pas importées. Rien n'est écrit dans le registre : l'entrée se recalcule à chaque import.
- **PropositionMot** : proposition d'un visiteur, reçue par le formulaire du site. `recue` (date et heure), `expression` (80 caractères au plus), `liste` (liste visée, parmi les listes publiées), `motif` (500 caractères au plus, facultatif). Jamais publiée ; le porteur seul inscrit un mot au registre. Aucune donnée personnelle. `statut` (`propose`, `ajoute`, `refuse`, libellés « proposé », « ajouté », « refusé » ; migration 0009 du 07/12/2026, qui remplace le booléen `traitee` de la migration 0008 : non traitée → proposé, mot au registre → ajouté, autre → refusé) et `decision` (précision libre). « Ajouté » et « refusé » valent « traité » : ni comptés dans les 100 qui ferment le formulaire, ni signalés par la revue de nuit (décision du porteur du 07/12/2026). Le porteur change le statut dans l'administration (fiche, colonne modifiable de la liste, actions « Marquer ajouté », « Marquer refusé », « Remettre à proposé ») ; « ajouté » ne publie rien, l'inscription se fait toujours dans le registre versionné. L'import ne touche que les propositions « proposé » : mot au registre (expression ou variante) → « ajouté » (« inscrite au registre » si la fiche est inscrite le jour de la proposition ou après, « déjà au registre » sinon) ; proposition écartée dans `docs/jalon3/propositions-traitees.csv` (tenu par l'agent, lu à chaque import) → « refusé ». Un statut choisi par le porteur n'est jamais remplacé. Tant que 100 propositions sont « proposé », le formulaire est fermé.
- **CompteurPropositions** : limite de débit du formulaire (5 envois par visiteur et par jour ; depuis le 14/12/2026, 20 par réseau, /24 en IPv4 et /48 en IPv6, une ligne de plus par réseau, sans changement de table). `empreinte` (HMAC-SHA-256 de l'adresse IP — en IPv6, de son /64 — ou du réseau, et du jour, avec la clé secrète du site : elle change chaque jour et ne permet pas de retrouver l'adresse), `jour`, `envois` ; unicité (`empreinte`, `jour`). Les lignes des jours passés sont effacées au premier envoi du jour et chaque nuit (`verifier_collecte`), et la table est exclue des sauvegardes (`sauvegarder.sh`, 14/12/2026) ; rien ne les relie aux propositions.

### 7.2 Ce qui n'est pas stocké

- Le **texte intégral** des comptes rendus : seulement les extraits. La place prise en base est d'environ 40 Mo (définitions, § 7, règle de stockage).
- Les **indicateurs** (I1, I3, I4, I6, I7) : ils sont calculés à la demande depuis les tables ci-dessus. On peut les figer plus tard dans `ResultatIndicateur`, comme aux jalons 1 et 2, si la page en a besoin.
- Les **classements des versions précédentes** (v4, v6) et les **références** de mesure : ils restent sur le poste et dans les définitions. La base ne garde que la version en vigueur (question 3).
- La **sous-liste I8 b** : ses fiches sont dans `Expression` (statut `retiree`), mais ses occurrences ne sont pas importées tant qu'elle est écartée.

### 7.3 Chaîne d'import

1. Sur le poste : `cr_listes.py` (extraction), `cr_classer.py` (classement), `cr_indicateurs.py mots` (volumes) et `cr_sources.py` (empreintes des archives de l'Assemblée) produisent `occurrences.jsonl`, `classement-v7.jsonl`, `mots.json` et `sources.json`.
2. Les fichiers sont copiés sur le VPS (`/srv/observatoire/donnees/jalon3/`), par le script de déploiement ou par la minuterie hebdomadaire du poste.
3. Sur le VPS, la commande `importer_listes` relit le registre et les corrections du dépôt, vérifie les empreintes, remplace le contenu des tables dans une transaction et écrit un `ImportListes`.

### 7.4 Questions au porteur

1. **Une application `listes` séparée** (recommandé), plutôt que d'ajouter ces tables à `donnees` : la partie « moins factuelle » reste isolée dans le code comme sur le site, et elle ne touche à aucune table des jalons 1 et 2.
2. **Nom des orateurs** : on garde le nom des députés et des membres du Gouvernement, qui sont des personnes publiques dans leurs fonctions, déjà nommées ailleurs sur le site. Pour les autres orateurs (personnes auditionnées, invités), on ne garde que la qualité (recommandé). L'extrait, cité tel quel, peut contenir des noms : il est reproduit sans modification, comme le compte rendu public.
3. **Une seule version du classement en base** (recommandé) : la version en vigueur, avec sa version des consignes. Les versions précédentes restent consultables dans les définitions et sur le poste.

### 7.5 Décisions du porteur (19/11/2026)

1. **Application `listes` séparée.** C'est un rangement du code : la base, l'administration, les comptes et l'API restent uniques, et les tables se croisent librement (clés étrangères vers `Legislature` et `GroupePolitique`). La partie interprétée reste isolée, ses migrations sont distinctes, et on pourrait la retirer d'un bloc.
2. **Nom des orateurs** : il est gardé pour les députés et les membres du Gouvernement. Pour les autres orateurs, on ne garde que la qualité. L'extrait reste cité tel quel.
3. **Une seule version du classement en base**, celle en vigueur. Les versions précédentes (v1 à v6, v8) ont servi à mettre au point les consignes : elles relèvent de la documentation du projet (définitions, § 7 ; fichiers sur le poste), pas des pages publiées. Une v7 écrite directement aurait donné les mêmes résultats et la même lecture. La page /methode décrit la méthode en vigueur et sa fiabilité mesurée, et renvoie à la documentation pour l'historique.

**Mis en œuvre le 19/11/2026** : application `listes` (modèles, migration `listes` 0001, commande `importer_listes`, `listes/importation.py`), tests (`tests/test_listes.py`), MCD vérifié par `test_mcd_a_jour` (alors `docs/mcd/mcd_jalon3.dot` ; aujourd'hui `docs/mcd/mcd.dot`, généré). Import réel en local : 16 050 occurrences (les 2 238 occurrences de la seule sous-liste I8 b ne sont pas importées), 1 891 séances, 4 classements corrigés par la relecture ; tous les sigles de groupe reconnus ; 25 Mo en base ; 8 secondes. Les tables restent vides sur le VPS jusqu'à la mise en place de la chaîne d'import (§ 7.3).

## 8. Phase D : dissolutions administratives (29/11/2026)

*Plan d'action du 29/11/2026, phase D ; source instruite dans `docs/synthese/sources.md`, fiche 1 ; réponses du porteur du même jour : unité = le groupement, depuis 1990, recours dès la première version, supporters à part. Le porteur a été prévenu du changement de modèle le 29/11/2026.*

### 8.1 Sources nouvelles (provenance)

- **JORF** (DILA, fonds du Journal officiel) : stock complet et archives quotidiennes, lus en flux. Seuls sont gardés dans le brut les **versions des décrets dont le titre contient « portant dissolution »** (`JORFTEXT…`) et **leurs articles** (`JORFARTI…`). L'archive est supprimée après intégration (`FONDS_FILTRES`). Mesure sur le stock du 08/11/2026 : 2 090 objets.
- **CE_DECISIONS** (open data de la justice administrative, une archive zip par mois depuis septembre 2021) : seules sont gardées les **décisions qui parlent de dissolution et citent l'article L. 212-1** (`DCE_<numéro>_<date>`). Les deux derniers mois sont retéléchargés chaque nuit et réintégrés seulement si leur MD5 change. L'archive est supprimée après intégration.

### 8.2 Faits (application `donnees`, migration 0018)

**DecretDissolution** (`FaitSource` : identifiant `JORFTEXT…`, lien Légifrance) : un décret de dissolution publié depuis 1990.
- `nor`, `date` (du décret), `date_publication`, `titre` ;
- `fondement`, lu dans les visas : `csi` (article L. 212-1 du code de la sécurité intérieure), `loi_1936` (loi du 10 janvier 1936, avant le code de 2012) ou `sport` (article L. 332-18 du code du sport, série à part, jamais additionnée). Un décret « portant dissolution » sans l'un de ces fondements (conseil municipal, établissement public…) n'est pas gardé ;
- `noms_lus` : faux si aucun article ne nomme les groupements (décrets anciens). Le décret compte alors pour un groupement, sans nom.

**GroupementDissous** : une association ou un groupement de fait dissous, **unité principale de la série**.
- `decret`, `ordre`, `nom` (entre guillemets dans l'article qui dit « … est (sont) dissous »), `nature` (`association`, `groupement de fait`, ou vide si non lue).

**RecoursDissolution** (`FaitSource` : identifiant `DCE_…`) : une décision du Conseil d'État sur un décret de dissolution.
- `numero`, `date_lecture`, `formation`, `refere` (juge des référés), `type_recours`, `ecli` ;
- `solution` **telle que publiée** dans les métadonnées (« Rejet », « Satisfaction totale »…), vide si non renseignée, jamais déduite du texte ;
- `decrets` (plusieurs à plusieurs : en cas d'ambiguïté, tous les décrets possibles) et `rattachement` : `date` (un seul décret à la date citée), `nom` (plusieurs décrets le même jour, départagés par les mots du nom du groupement dans les conclusions, même pseudonymisé), `ambigu` (signalé dans le rapport de transformation, jamais tranché au hasard).
- Une décision dont le décret n'est pas dans la série (avant 1990) n'est pas gardée ; elle est comptée dans le rapport (`recours_dissolution_sans_decret`).

### 8.3 Mesure sur les données réelles (poste, 29/11/2026)

64 décrets (dont 12 de supporters), 80 groupements, noms lus pour tous les décrets depuis 2012 ; 21 recours rattachés (13 par la date, 8 par le nom, aucun ambigu) ; une décision sans décret dans la série (décret de 1963). Avant 2000, les visas manquent souvent au Journal officiel : la profondeur fiable de la série est à vérifier avant publication (fiche 1, § 3).

### 8.4 Indicateur DS (code public G4, 29/11/2026)

Calcul `indicateurs/dissolutions.py`, définition datée dans `indicateurs/calcul.py` (`DEFINITIONS["DS"]`). **Une valeur nouvelle de `ResultatIndicateur.periode_type`** : `annee` (année civile du décret ; migration `indicateurs` 0007). Ventilations par année, depuis 2000 (réponse du porteur du 29/11/2026) : `groupements`, `decrets`, `groupements/<nature>`, `groupements_sport`, `decrets_sport`, et depuis 2021 `decrets_attaques`, `decrets_suspendus`, `decrets_annules`, `decrets_confirmes` (2021 et l'année en cours marquées incomplètes). API : `/api/indicateurs/DS?periode_type=annee`, détail `/api/dissolutions`, exports `/api/export/indicateurs/DS.csv` et `/api/export/dissolutions.csv`.

### 8.5 Adresse Légifrance des recours (29/11/2026, demande du porteur)

Source nouvelle **JADE** (fonds de jurisprudence administrative de la DILA, celui de Légifrance), filtrée comme le JORF : seules les décisions du Conseil d'État qui parlent de dissolution et citent l'article L. 212-1 sont gardées (identifiant `CETATEXT…`) ; archive supprimée après intégration (migration `collecte` 0009). La transformation rattache chaque `RecoursDissolution` à sa décision JADE par le numéro de dossier et la date, et met dans `url_source` l'adresse `https://www.legifrance.gouv.fr/ceta/id/CETATEXT…` (vide si JADE ne publie pas la décision). Aucun champ nouveau. Mesure du 29/11/2026 : 22 décisions sur 22 retrouvées dans le stock JADE du 08/11/2026.

### 8.6 Motifs invoqués (29/11/2026)

Champ nouveau **`DecretDissolution.alineas`** (migration `donnees` 0019) : alinéas de l'article L. 212-1 du code de la sécurité intérieure que le décret invoque explicitement, séparés par des virgules (« 1,6 »), vide hors de ce code (loi de 1936, code du sport). Règle (`donnees/dissolutions.alineas`) : union des alinéas cités dans les visas, dans la citation de l'article par un considérant (où seuls les alinéas retenus sont cités) et dans les phrases « au sens du », « sur le fondement des », « en application du ». Contrôle sur la liste du ministère de l'Intérieur (avis AN n° 471) : 23 décrets sur 23 ; les 46 décrets pris sur le code de la sécurité intérieure ont au moins un alinéa lu. Ventilations nouvelles de DS : `decrets/alinea_1` à `decrets/alinea_7`, par année.


## 9. Phase C : contexte des 49.3 et des motions (29/11/2026)

Réponse du porteur du 29/11/2026 : des faits seuls, sans « soutiens » du gouvernement calculés (aucune source ne les donne sans interprétation). Migration `donnees` 0020.

- **Gouvernement** (nouveau, `FaitSource`) : `uid` (organe AN de type `GOUVERNEMENT`, ex. `PO873634`), `nom` (`libelleAbrege` publié par l'AN, ex. `LECORNU II`, affiché « Lecornu II »), `date_debut`, `date_fin`. Source : AMO30, 17 gouvernements depuis 2007. Reconstruit à chaque transformation.
- **GroupePolitique.position** (nouveau champ) : `positionPolitique` publiée par l'AN (`Majoritaire`, `Minoritaire`, `Opposition`, au sens de l'article 19 du règlement de l'Assemblée), vide quand l'AN ne la publie pas (toute la 17e législature, et les non-inscrits). Une seule valeur par groupe : un changement de déclaration en cours de législature n'est pas suivi.
- **Non stocké, calculé à la lecture** (`donnees/contexte.py`) : pour un 49.3 (date de l'engagement) ou une motion (date du dépôt), le gouvernement en place et les sièges des groupes publiés « majoritaire » ou « minoritaire » à cette date ; rien quand aucune position n'est publiée pour les groupes en place. Exposé par `/api/engagements`, `/api/motions` et leurs exports CSV.

## 10. Phase D : ordonnances de l'article 38 (29/11/2026)

*Source instruite dans `docs/synthese/sources.md`, fiche 2 ; réponses du porteur du même jour : par an depuis 2000, ratification dans les 3 ans, habilitations dès la première version, article 74-1 en série à part. Le porteur a été prévenu du changement de modèle le 29/11/2026. Migrations `collecte` 0010 et `donnees` 0021.*

### 10.1 Source nouvelle (provenance)

**JORF_ORDONNANCES** : le même fonds que **JORF** (§ 8.1), relu avec son propre filtre, pour ne pas toucher aux dissolutions. Le stock est intégré une fois, puis les archives quotidiennes ; chaque archive est supprimée après intégration (`FONDS_FILTRES`). Sont gardées dans le brut :
- les **versions des textes de nature ORDONNANCE** (`JORFTEXT…`) ;
- les **articles de loi** (`JORFARTI…`) qui parlent de ratifier une ordonnance, ou qui autorisent le Gouvernement à « prendre par ordonnances » des mesures (`collecte/extraction.article_loi_ordonnances`).

Mesure sur le stock du 08/11/2026 : 4 784 objets, 40 Mo de XML.

### 10.2 Faits (application `donnees`)

**Ordonnance** (`FaitSource` : identifiant `JORFTEXT…`, lien Légifrance) : une ordonnance publiée depuis le 4 octobre 1958, avec un numéro. Les ordonnances de juges, qui n'ont pas de numéro, ne sont pas gardées.
- `numero` (métadonnée `NUM`, sinon lu dans le titre), `nor`, `date`, `date_publication`, `titre` ;
- `fondement`, lu dans le visa « Vu la Constitution, notamment son article … » :
  - `38` si l'article 38 est cité, même avec l'article 74-1 (l'ordonnance est alors prise sur une loi d'habilitation, par exemple l'ordonnance n° 2020-1733) ;
  - `74-1` si seul l'article 74-1 est cité (outre-mer, série à part) ;
  - vide sinon (article 92 en 1958, article 47…), et jamais compté ;
- `ratification` : le premier article de loi qui la ratifie expressément, jamais antérieur à l'ordonnance ; vide si l'ordonnance n'est pas ratifiée.
- Doublons : quand un même numéro est publié deux fois (rectificatif au NOR terminé par « Z » ou « F », sans visa), le texte qui porte le visa est gardé, sinon le premier publié. Ces doublons sont comptés dans le rapport de transformation (`ordonnances_doublons`).

**ArticleLoiOrdonnances** (`FaitSource` : identifiant `JORFARTI…`, lien Légifrance) : un article de loi qui ratifie des ordonnances ou habilite le Gouvernement à en prendre.
- `loi_cid`, `loi_numero`, `loi_date` (signature), `loi_titre`, `article` ;
- `habilite` : l'article autorise le Gouvernement à « prendre par ordonnances » (ou « par voie d'ordonnance ») des mesures ;
- `ratifie` : une phrase de l'article dit « est ratifiée » ou « sont ratifiées ». Les ordonnances ratifiées sont les numéros cités dans cette phrase après le mot « ordonnance » (`donnees/ordonnances.ratifiees`). Une liste « Sont ratifiées : 1° … ; 2° … » compte en entier, de même qu'une suite « nos 2000-372 et 2000-373 ». Une ordonnance citée dans une autre phrase de l'article (« II.- L'ordonnance n° … est modifiée ») ne compte pas. Un « projet de loi de ratification » n'est pas une ratification.

### 10.3 Mesure sur les données réelles (poste, 29/11/2026)

- **Volumes :** 1 691 ordonnances depuis 1958, dont 1 085 sur l'article 38 depuis 2000 ; 900 articles de loi, dont 631 habilitent et 278 ratifient ; 649 ordonnances ratifiées ; 89 doublons ; 3 numéros ratifiés sans ordonnance connue (lacunes du stock).
- **Contrôle sur le Sénat** (étude des ordonnances de mai 2007 à mai 2022 ; Ordonnances infos, 1er semestre 2023) :

| Quinquennat | Ordonnances (nous) | Ratifiées (nous) | Ordonnances (Sénat) | Ratifiées (Sénat) |
|---|---|---|---|---|
| 2012-2017, ratifications avant mai 2022 | 264 | 159 (60,2 %) | 271 | 166 (61,3 %) |
| 2017-2022, ratifications avant juillet 2023 | 347 | 106 (30,5 %) | — | 29 % |

- **Contrôle annuel** (bilan du Sénat au 31 décembre 2007, étude du Sénat de 2014), fait le 29/11/2026 :
  - ordonnances : 52, 83, 24, 11 et 27 de 2004 à 2008, identiques au Sénat ; 354 sur 2004-2013, contre 357 ;
  - lois d'habilitation : 7 en 2004 et 9 en 2008, contre 9 et 11 au Sénat. Le compte est un peu bas, car certaines habilitations sont écrites autrement (« autorisé à modifier par ordonnance »…) : la limite est écrite sur la page ;
  - les ordonnances de l'article 74-1 (39 depuis 2000) restent à comparer.

### 10.4 Indicateur OR (code public G5, 29/11/2026)

Calcul `indicateurs/ordonnances.py`, définition datée dans `indicateurs/calcul.py` (`DEFINITIONS["OR"]`). Période `annee` (année civile), depuis 2000. Aucun champ nouveau.

Ventilations par année :
- `ordonnances` : ordonnances de l'article 38, par année de l'ordonnance ;
- `ratifiees_3_ans` : part ratifiée par une loi signée au plus tard 3 ans après l'ordonnance (`numerateur` / `denominateur`). L'année reste marquée incomplète tant que le délai court pour l'une de ses ordonnances ;
- `ratifiees` : part ratifiée à la date du calcul ;
- `habilitations` : articles de loi d'habilitation, par année de la loi, et `lois_habilitation` : nombre de lois qui en contiennent ;
- `ordonnances_74_1` et `ratifiees_3_ans_74_1` : série à part.

L'année en cours est toujours incomplète.

API, fermée tant que la page n'est pas publiée (`PUBLIES`) :
- détail : `/api/ordonnances` et `/api/ordonnances/habilitations` ;
- export : `/api/export/ordonnances.csv`.

**Règle d'habilitation élargie** le même jour, avant toute collecte en production : « prendre, par ordonnance, » (avec des virgules) est reconnu, ce qui ajoute 27 articles au filtre. Mesure : 955 articles de loi en tout. Depuis 2003, il y a de 7 à 16 lois d'habilitation par an ; de 2000 à 2002, seulement 1 à 5, sans doute à cause des lacunes du stock. À comparer au Sénat avant publication.

## 11. Phase D : régimes d'exception (30/11/2026)

*Source instruite dans `docs/synthese/sources.md`, fiche 3 (revue de nuit n° 24) ; réponses du porteur du 30/11/2026 : liste des épisodes et jours par an, état d'urgence sanitaire en série à part, série depuis 1990, mesures passées dans le droit commun plus tard. Le porteur a été prévenu du changement de modèle.*

### 11.1 Source nouvelle (provenance)

**JORF_REGIMES** : le même fonds que **JORF** (§ 8.1), relu avec son propre filtre ; stock intégré une fois, puis les archives quotidiennes, supprimées après intégration (`FONDS_FILTRES`). Sont gardés dans le brut les **articles de loi ou de décret** (`JORFARTI…`) qui parlent de l'« état d'urgence » et disent qu'il « est déclaré », qu'il « est prorogé », qu'il y est « mis fin », ou qui remplacent une date (« la date : « … » est remplacée par la date : « … » », forme de la prorogation par la loi n° 2021-160 ; ajout du 30/11/2026, avant la première collecte en production) (`collecte/extraction.article_regime`). Les deux formes de l'apostrophe (' et ’) sont lues.

Mesure sur le stock du 08/11/2026 : 70 articles, moins de 300 Ko.

### 11.2 Faits (application `donnees`)

**ActeRegimeException** (`FaitSource` : identifiant `JORFARTI…#n`, lien Légifrance vers l'article) : une déclaration, une prorogation ou une fin, lue dans **une phrase** d'un article (`donnees/regimes.py`) :
- le texte qui porte l'article : `texte_cid`, `nature` (LOI, DECRET), `numero`, `date`, `date_publication`, `titre`, `article` ;
- `acte` : `declaration` (« est déclaré », sauf « lorsque… » et « est déclaré par décret », qui sont des règles générales), `prorogation` (« est prorogé », sauf les mandats et « sont prorogées de plein droit » ; ou date de l'article 1er d'une loi de prorogation remplacée par une autre), `fin` (« il est mis fin ») ;
- `regime` : `urgence` (loi du 3 avril 1955) ou `sanitaire` (série à part, jamais additionnée) ;
- `debut` : « à compter du … » ; « de l'entrée en vigueur de la présente loi » ou « du lendemain de la publication » donnent le lendemain de la publication ; sans date écrite, une déclaration ou une fin vaut à la publication ;
- `fin` : « jusqu'au … », ou dernier jour d'une durée écrite (« pour une période de trois mois à compter du … ») ;
- `territoire` : le complément « sur le territoire … » de la phrase, arrêté avant la suite (« par le décret … », « , à compter du … », « est prorogé … ») ;
- `cites` : numéros des décrets et lois cités (rattachement de la prorogation ou de la fin à sa déclaration, à l'étape de l'indicateur) ;
- `phrase` : la phrase lue, pour la vérification.

Les épisodes (début, fin, territoire) et les jours par an seront calculés par l'indicateur, à partir de ces actes ; les durées légales par défaut (12 jours pour l'état d'urgence, un mois pour l'état d'urgence sanitaire) s'appliquent quand aucune prorogation n'est lue.

### 11.3 Mesure sur les données réelles (poste, 30/11/2026)

34 actes, tous depuis 2005 : 15 déclarations (dont deux par la loi, en 2021, pour un territoire), 15 prorogations, 4 fins. Les six épisodes de la fiche 3 sont couverts. La lecture des articles trouve en plus ce que les titres manquaient : la fin de 2005 (décret n° 2006-2 du 3 janvier 2006), la déclaration par la loi n° 2020-290, les prorogations outre-mer par les lois n° 2021-1040 et 2022-46, et la prorogation jusqu'au 1er juin 2021 écrite comme un remplacement de date (loi n° 2021-160). **Limite** : la fin de l'état d'urgence en Nouvelle-Calédonie en 2024 n'est pas lue (le décret qui y met fin ne dit pas « il est mis fin ») ; la durée légale de 12 jours s'applique.

### 11.4 Indicateur RE (code public G6, 30/11/2026)

Calcul : `backend/indicateurs/regimes.py` (règle des épisodes écrite en tête du module avant le premier calcul). Période `annee`, depuis 1990 ; ventilations, chacune pour `urgence` et pour `sanitaire` (deux séries jamais additionnées) :
- `jours_<régime>` : jours de l'année couverts par au moins une période du régime, sur tout ou partie du territoire ;
- `declarations_<régime>` : actes de déclaration, par année du texte ;
- `prorogations_<régime>` : textes qui prorogent, par année du texte.

Année en cours, ou année d'un épisode encore ouvert : incomplète. API de détail `/api/regimes-exception` (épisodes, territoires de tous leurs textes, déclarations d'abord ; une déclaration sans territoire écrit vaut pour l'ensemble du territoire) et export `regimes-exception.csv`. Publiés avec la page `/indicateurs/regimes-exception` et la carte G6 du signe S3 (30/11/2026).

**Mesure locale (30/11/2026)** : six épisodes, dates de début et de fin conformes à la chronologie des textes : état d'urgence du 9 novembre 2005 au 3 janvier 2006, du 14 novembre 2015 au 1er novembre 2017, en Nouvelle-Calédonie du 15 au 26 mai 2024 (durée légale : la fin n'est pas lue) ; état d'urgence sanitaire du 25 mars au 16 septembre 2020, du 17 octobre 2020 au 15 novembre 2021, du 28 décembre 2021 au 31 mars 2022. Jours : 366 en 2016, 305 en 2017 (état d'urgence) ; 252 en 2020, 323 en 2021, 90 en 2022 (sanitaire). **Écarts connus**, faute de texte qui les dise dans la phrase lue : la loi n° 2020-290 est entrée en vigueur le 24 mars 2020 (la règle « entrée en vigueur de la présente loi » donne le lendemain de la publication, le 25) ; le « jusqu'au 1er novembre 2017 » est compté inclus.

## 12. Phase E : 49.3 et motions de censure depuis 1958 (30/11/2026)

*Source instruite dans `docs/synthese/sources.md`, fiche 5. Réponses du porteur du 30/11/2026 :
- page de l'Assemblée jusqu'à la 14e législature, puis les données ouvertes ;
- année parlementaire ;
- section « Depuis 1958 » dans G1 et G2 ;
- corrections datées et publiées.

Le porteur a été prévenu du changement de modèle.*

### 12.1 Source nouvelle (provenance)

**AN_HISTORIQUE_49** : deux pages de l'Assemblée nationale, « Engagements de responsabilité du Gouvernement et motions de censure depuis 1958 » (article 49, alinéa 3) et « Motions de censure depuis 1958 » (alinéa 2). Elles sont relues chaque nuit (100 Ko chacune) et gardées en **un objet brut par page** (identifiant `49-3` ou `49-2`), versionné quand ses lignes changent. Chaque objet contient la date de mise à jour écrite dans la page, l'adresse et les **cellules brutes** de chaque ligne des tableaux par législature (`collecte/extraction.lignes_historique_49`). Le bilan par Premier ministre n'est pas repris.

Garde : moins de 100 lignes (49.3) ou de 60 lignes (motions) lues font échouer la collecte, car le format a changé. Le 30/11/2026, on en lit 119 et 75.

### 12.2 Faits (application `donnees`)

Ces deux tables sont à part de `Engagement493` et `MotionCensure` : elles n'ont ni dossier législatif ni scrutin des données ouvertes, et ne retiennent que les **législatures 1 à 14** (règles de `donnees/historique49.py`, écrites avant le calcul).

**EngagementHistorique** (`FaitSource` : identifiant `49-3/L<législature>/<date lue>/<rang>`, lien vers la page) :
- `legislature` ;
- `gouvernement` (Premier ministre tel qu'écrit) ;
- `texte` (intitulé et lecture) ;
- `date` (première date de la cellule, sans la « séance du … ») ;
- `budgetaire` : intitulé avec « loi de finances », « financement (rectificative) de la sécurité sociale » ou « règlement » du budget, comme les procédures budgétaires de G1.

**MotionHistorique** (`FaitSource` : `49-2/L…/<date>/<rang>`, ou l'identifiant de l'engagement suivi de `#n`) :
- `alinea` (2 ou 3) ;
- `legislature` ;
- `engagement` (motion écrite sur la ligne de l'engagement ; vide pour l'alinéa 2) ;
- `date_depot`, `date_vote` (vide si pas de vote) ;
- `auteurs`, `objet`, `premier_ministre` (alinéa 2) ;
- `majorite_requise`, `voix_pour` ;
- `adoptee` (voix pour au moins égales à la majorité requise, ou mention « adoptée »).

**Corrections** : les erreurs de la page sont listées dans `historique49.CORRECTIONS` et appliquées à chaque transformation par une `Correction` publiée. Si une correction ne trouve plus sa ligne (page corrigée par l'Assemblée), la transformation lève une alerte.

### 12.3 Mesure sur les données réelles (poste, 30/11/2026)

**Faits retenus** :
- 88 engagements des législatures 1 à 14, dont 29 sur des textes budgétaires ;
- 51 motions après un 49.3 ;
- 55 motions de l'alinéa 2, dont une seule adoptée (le 4 octobre 1962).

**Correction** : une seule. « Égalité des chances » est daté du 10/02/2005 dans la page, et le 10/02/2006 est retenu.

**Contrôles de la fiche 5** : le détail de chaque page concorde avec son bilan par Premier ministre. Depuis 2017, les deux pages concordent avec les données ouvertes à un jour près, mais elles sont mises à jour avec retard.

### 12.4 Indicateur HI (pages G1 et G2, section « Depuis 1958 », 30/11/2026)

Le calcul est dans `backend/indicateurs/historique49.py`. La règle est écrite en tête du module, avant le premier calcul.

**Faits** :
- législatures 1 à 14 : `EngagementHistorique` et `MotionHistorique` ;
- à partir de la 15e : les faits de G1 et G2 (`Engagement493` et `MotionCensure`, législature à la date).

Une même législature ne vient jamais des deux sources.

**Périodes** : `annee_parlementaire` (octobre à septembre) et `legislature`. L'année parlementaire en cours et la dernière législature sont incomplètes.

**Ventilations** :
- `engagements`, `engagements_budgetaires`, `engagements_autres` ;
- `motions_alinea_2`, `motions_alinea_3` (motions déposées) ;
- `motions_adoptees`.

**API** :
- liste `/api/historique-49`, avec les filtres `alinea`, `legislature` et `annee`. Elle couvre les législatures 1 à 14, du plus récent au plus ancien ; chaque engagement a ses motions, et le champ `corrige` signale une correction datée ;
- export `historique-49.csv`.

**Mesure locale (30/11/2026)** :
- 120 engagements depuis 1958, dont 58 sur des textes budgétaires ;
- 169 motions, dont 2 adoptées (4 octobre 1962 et 4 décembre 2024) ;
- législatures les plus fournies : la 9e (39 engagements, de 1988 à 1993) et la 16e (23).

## 13. Phase E : décisions DC avant la 12e législature (01/12/2026)

Source : fiche 7 de `docs/synthese/sources.md`, avec les réponses du porteur du 01/12/2026. Il n'y a **pas de source nouvelle** : les décisions viennent du fonds CONSTIT, déjà lu chaque nuit. Jusqu'ici, la transformation écartait les décisions DC rendues avant la 12e législature (19/06/2002), parce que la table `Legislature` commence à la 12e.

### 13.1 Faits (application `donnees`)

**DecisionHistoriqueCC** (`FaitSource` : identifiant CONSTIT, lien vers le site du Conseil). C'est une **table à part** de `DecisionCC`, que les indicateurs C1, C3a, C5, H et FC ne lisent pas. Champs :
- `ecli` (unique), `numero`, `nature_qualifiee` (DC01 à DC04, comme `DecisionCC`) ;
- `date` et `legislature` (1 à 11), selon les débuts de législature de `donnees/decisions_historiques.py`. Entre deux législatures, c'est la sortante qui compte. Ces bornes sont vérifiées contre les 49.3 et les motions de l'historique ;
- `titre`, `solution_brute`, puis `issue_principale`, `reserves`, `declassement_organique` et `annexe`, lus par la même règle que `DecisionCC` (`classer_solution`) ;
- `loi_numero` et `loi_date` : loi déférée, telle qu'écrite dans `LOI_DEF`. Ces champs sont vides pour les règlements d'assemblée et pour quelques lois jamais promulguées ;
- `url_cc`.

**Reprises de la DILA** : 33 décisions anciennes sont publiées deux fois dans CONSTIT. La reprise récente (CONSTEXT00004741… à CONSTEXT00005237…) ajoute la réserve à la solution dans 30 cas et ne la retire jamais. La reprise, de plus grand identifiant, est gardée. L'issue principale ne change que pour 77-82 DC (de « rejet » à « irrecevabilité », « autre » dans les deux cas).

### 13.2 Mesure sur les données réelles (poste, 01/12/2026)

- 455 décisions DC, du 14/05/1959 au 18/06/2002 (après 33 reprises écartées) ;
- par nature : 294 lois ordinaires, 93 lois organiques, 60 règlements d'assemblée, 8 traités ;
- issue : 184 avec censure (non-conformité partielle ou totale), dont 18 avant le 29/10/1974 ;
- réserves : 7 sur 263 décisions avant 1990, 27 sur 158 dans les années 1990 et 10 sur 34 de 2000 à juin 2002. Le champ est peu fiable avant 1990 et n'est pas publié pour cette période.

### 13.3 Indicateur HC (page C1, section « Depuis 1959 », 01/12/2026)

Le calcul est dans `backend/indicateurs/censures_dc.py`. La règle est écrite en tête du module, avant le premier calcul.

**Faits** :
- jusqu'au 18/06/2002 : `DecisionHistoriqueCC` ;
- ensuite : `DecisionCC` de nature DC.

Unité : la décision DC sur une loi ordinaire (DC04, lois de finances et de financement de la sécurité sociale comprises) ou organique (DC03). Traités, règlements des assemblées et décisions annexes exclus. Censure : non-conformité totale ou partielle, quel qu'en soit le motif ; réserves non comptées.

**Périodes** : `annee_parlementaire` et `legislature` de la date de la décision. L'année parlementaire en cours et la dernière législature sont incomplètes.

**Ventilations** :
- `decisions_lois_ordinaires`, `decisions_lois_organiques`, `censures_lois_ordinaires`, `censures_lois_organiques` ;
- `part_censure_ordinaires` (censures / décisions sur des lois ordinaires, marge de Wilson) ;
- à partir de l'année 1978-1979 et de la 6e législature : `lois_ordinaires_promulguees` (liste du Sénat, hors lois organiques, constitutionnelles et de traités, plus les lois censurées en totalité à la date de la décision) et `part_promulguees_censurees`.

**API** (publiée avec la section « Depuis 1959 » de la page C1) :
- liste `/api/conseil-constitutionnel/depuis-1959` (décisions DC sur une loi, de la 1re à la 14e législature, du plus récent au plus ancien ; ensuite, la liste de chaque législature est dans la page C1), avec les filtres `legislature`, `annee`, `censure` et `nature` ;
- export `censures-depuis-1959.csv`.

**Mesure (poste, 01/12/2026)** : 798 décisions DC sur une loi depuis 1959, dont 647 de la 1re à la 14e législature ; part des lois ordinaires examinées qui sont censurées de 31 % (6e législature) à 70 % (13e et 14e) depuis la 5e ; avant, 1 ou 2 décisions par législature.

## 14. Registre des actes structurants (05/12/2026)

*Étude du 05/12/2026 : `docs/synthese/etude-registre-actes.md`. Réponses du porteur du même jour : critère « texte modifié » strict, liste de 12 textes, décrets hors registre, depuis 1990. Le porteur a été prévenu du changement de modèle.*

### 14.1 Source nouvelle (provenance)

**JORF_ACTES** est le même fonds que **JORF** (§ 8.1), relu avec son propre filtre. Le stock est intégré une fois, puis les archives quotidiennes, supprimées après intégration (`FONDS_FILTRES`). Le brut garde (`collecte/extraction.objets_jorf_actes`, règles dans `donnees/actes.py`) :
- les **versions** (`JORFTEXT…`) des lois constitutionnelles et organiques publiées depuis le 1er janvier 1990, inscrites par nature ;
- les **articles** (`JORFARTI…`) des lois (de toute nature) et des ordonnances publiées depuis 1990 qui modifient un texte de la liste.

Les rectificatifs, publiés au Journal officiel comme des textes à part, sont écartés (« rectificatif » dans le titre).

Critère strict : le texte de la liste figure dans la proposition qui précède le verbe de modification (« est ainsi modifié », « est complété », « est abrogé », « est inséré », « est remplacé », « est rédigé », « est rétabli »). La proposition commence après le « : », le « ; » ou la fin de phrase qui précèdent (300 caractères au plus).

### 14.2 Faits (application `donnees`)

**ActeStructurant** (`FaitSource` : identifiant `JORFTEXT…`, lien Légifrance vers le texte) : un texte inscrit au registre, avec `nature` (`LOI_CONSTIT`, `LOI_ORGANIQUE`, `LOI`, `ORDONNANCE`), `numero`, `date` (signature), `date_publication`, `titre`.

**ModificationActe** (`FaitSource` : identifiant `JORFARTI…#<texte>`, lien Légifrance vers l'article) : un texte de la liste modifié par un article d'un acte (`acte`). Champs :
- `texte_modifie` : clé du texte, parmi `58-1067`, `2011-333`, `2017-55`, `code-electoral`, `88-227`, `csi`, `55-385`, `1901`, `1881-reunions`, `1881-presse`, `86-1067`, `78-17` ;
- `article` : numéro de l'article ;
- `phrase` : la proposition qui modifie, citée telle quelle (500 caractères au plus).

Une loi organique ou constitutionnelle n'a pas forcément de modification : elle est inscrite par nature. La décision du Conseil constitutionnel d'une loi déférée est déjà en base (`DecisionCC`, `DecisionHistoriqueCC`) : la page la rattachera par le numéro de la loi.

### 14.3 Mesure sur le stock du 08/11/2026 (poste, 05/12/2026)

Le filtre de collecte, relu sur le stock, garde 1 100 articles et les versions des lois constitutionnelles et organiques : 7,6 Mo de XML. Après exclusion des rectificatifs, il reste **449 textes** : 267 lois, 115 lois organiques, 47 ordonnances et 20 lois constitutionnelles. C'est le compte de l'étude (§ 9) ; les 352 lois et ordonnances qui modifient un texte de la liste sont les mêmes, à l'unité près. Les lois de référence de l'étude sont toutes inscrites : n° 2021-646, 2023-380, 2017-1510, 2015-912, 2019-290, 2021-1109 et 2018-1202.

## 15. Titres du Journal officiel qui portent un mot du registre des listes (06/12/2026)

*Étude du 06/12/2026 : `docs/jalon3/titres-journal-officiel.md`. Décisions du porteur du même jour : liste sans courbe, règle de relecture gardée, nouveaux titres relus par la revue de nuit, qui fusionne seule. Le porteur a été prévenu du changement de modèle.*

### 15.1 Source nouvelle (provenance)

**JORF_TITRES** est le même fonds que **JORF** (§ 8.1), relu avec son propre filtre, comme **JORF_ACTES** (§ 14.1). Le brut garde les **versions** (`JORFTEXT…`) des textes publiés depuis le 1er janvier 1990, de toute nature, dont le titre porte un mot du registre des listes (`docs/jalon3/registre.json`, mêmes règles que les débats : motif précédé de `\b`, casse ignorée ; `collecte/extraction.objets_jorf_titres`, règles dans `donnees/titres_jo.py`).

Le registre est lu à chaque collecte : un mot inscrit plus tard n'est cherché que dans les archives collectées après son inscription, sauf relecture du stock.

### 15.2 Faits (application `donnees`)

**TitreJournalOfficiel** (`FaitSource` : identifiant `JORFTEXT…`, lien Légifrance vers le texte) : un texte dont le titre porte un mot du registre. Champs :
- `nature` (telle que donnée par la DILA : `LOI`, `DECRET`, `ARRETE`…), `numero`, `date` (signature), `date_publication`, `titre` ;
- `mots` : liste des mots trouvés (`liste`, `expression`), dans l'ordre du registre ;
- `classe` : `emploi`, `hors sujet` ou `indécis`, lue dans la relecture versionnée (`docs/jalon3/titres-jo-relecture.csv`) ; `à relire` pour un titre qui n'y figure pas encore ; un rectificatif non relu est hors sujet d'office ;
- `raison` : pourquoi un titre est hors sujet ou indécis ;
- `publie` : emploi d'au moins une expression **active** du registre. Seuls ces textes paraissent sur le site.

Tous les titres trouvés sont gardés, même hors sujet, pour que la page puisse dire combien ont été écartés et pourquoi.

### 15.3 Mesure sur le stock du 08/11/2026 (poste, 06/12/2026)

Le filtre de collecte, passé sur tout le stock (`Freemium_jorf_global_20261108-140000.tar.gz`), garde **822 textes** : exactement les 822 identifiants de la relecture, sans manque ni surplus. Le brut ne garde que des fichiers de version, sans les articles.

Relecture : **173 emplois**, tous pour une expression active, donc tous publiés ; 648 hors sujet et 1 indécis. Principales raisons d'écart :
- déportations de la Seconde Guerre mondiale (353) ;
- nominations, délégations ou désignations dans un organisme nommé (82) ;
- Vichy, ville ou établissement (60) ;
- « direction de la mondialisation », nom d'une administration (59) ;
- Seconde Guerre mondiale, autres sens (21) ;
- avis sur un projet de texte dont le titre est cité (20) ;
- expulsion locative (16).

## 16. Révisions de la Constitution et référendums (11/12/2026)

*Étude du 11/12/2026 : `docs/synthese/etude-revisions-constitution.md`. Décisions du porteur du même jour : suivi lancé avant l'étude des sources européennes, décisions REF collectées, articles visés dans une PR suivante. Le porteur a été prévenu du changement de modèle et l'a validé.*

### 16.1 Source nouvelle (provenance)

**JORF_REVISIONS** est le même fonds que **JORF** (§ 8.1), relu avec son propre filtre, comme **JORF_ACTES** (§ 14.1). Le brut garde les **versions** (`JORFTEXT…`) des décrets, de toutes dates, dont le titre dit qu'ils soumettent un texte « au référendum » ou « au Parlement réuni (convoqué) en Congrès », ou qui abrogent un tel décret (`collecte/extraction.objets_jorf_revisions`, règles dans `donnees/revisions.py`). Les rectificatifs sont écartés. Les décrets qui réunissent le Congrès pour l'article 18 (message du Président) et ceux qui concernent le congrès de la Nouvelle-Calédonie ne sont pas gardés.

Les décisions **REF** et **RIP** du Conseil constitutionnel sont déjà dans le brut de **CONSTIT** : aucune collecte nouvelle.

**TEXTES_REVISION** (PR 2 du 11/12/2026) : page du **premier texte déposé** de chaque dossier de la procédure 7, lue **une fois** : sur le site de l'Assemblée (`/dyn/docs/<identifiant>.raw`) pour un texte déposé à l'Assemblée, sur celui du Sénat (`/leg/<dossier>.html`, nom tiré de `titreDossier.senatChemin`) pour un texte déposé au Sénat. La liste vient du brut courant des dossiers de l'Assemblée, collecté juste avant : un dépôt nouveau est lu le lendemain. Une requête toutes les 2 s, 100 textes au plus par nuit. Le brut garde le **texte lisible** de la page (balises retirées), l'adresse et l'uid du dossier ; identifiant = identifiant du texte. Une page absente (404) ou sans intitulé de proposition ou de projet de loi n'est pas gardée et sera redemandée. La collecte est en échec (courriel) si une page reçue n'a pas d'intitulé (site modifié) ou si aucune page n'a pu être lue (site indisponible) ; un 404 seul est noté sans échec. Le texte d'une page déjà gardée n'est jamais relu : un texte déposé ne change pas.

### 16.2 Faits (application `donnees`)

**DossierLegislatif.nature_texte** (nouveau champ) : pour la procédure 7 (« Projet ou proposition de loi constitutionnelle »), « projet » si le premier texte déposé est un projet du Gouvernement (identifiant `PRJL…`), sinon « proposition » ; vide pour les autres procédures.

**EtapeRevision** (`FaitSource` : identifiant `<uid du dossier>#<ordre>`, lien vers le dossier de l'Assemblée) : une étape d'un dossier de la procédure 7, dans l'ordre des actes. Champs : `dossier`, `ordre`, `code` (code de l'acte : `AN1-DEPOT`, `SN1-DEBATS-DEC`, `CG22-CONV`, `PROM-PUB`…), `chambre` (Assemblée nationale, Sénat, Commission mixte paritaire, Congrès, Président de la République), `date`, `type` (dépôt, décision, réunion du Congrès, promulgation, retrait), `issue` (libellé de la décision : « adopté », « rejeté », « voté par les deux assemblées du Parlement en termes identiques »…), `scrutin` (identifiant du scrutin de l'Assemblée), `texte` (texte déposé), `url_legifrance` (promulgation).

**DecretRevision** (`FaitSource` : identifiant `JORFTEXT…`, lien Légifrance) : un décret de référendum ou de convocation du Congrès. Champs : `numero`, `date` (signature), `date_publication`, `titre`, `type` (`congrès`, `référendum (révision)`, `référendum (loi)`, `abrogation`), `articles_visas` (articles de la Constitution cités par les visas), `fondement` (« 89 », « 11 » ou vide si les visas ne le disent pas : versions anciennes du fonds).

**DecisionReferendumCC** (`FaitSource` : identifiant CONSTIT, lien vers le site du Conseil) : une décision REF ou RIP. Champs : `ecli`, `numero`, `nature` (REF, RIP), `date`, `titre`, `solution`, `type` (proclamation des résultats, requête, observations, désignation des délégués, contrôle d'une proposition (RIP), autre), `url_cc`. **Table à part de DecisionCC** : les indicateurs DC et QPC lisent DecisionCC sans toujours filtrer la nature ; y ajouter ces décisions risquerait de les compter.

**TexteRevision** (`FaitSource` : identifiant du texte, lien vers sa page ; PR 2 du 11/12/2026) : un par dossier de la procédure 7. Champs : `dossier` (un à un), `articles` (articles de la Constitution nommés par le dispositif : « 11 », « 72-4 »…), `autres` (autres parties nommées : « titre XI », Préambule, Charte de l'environnement, Déclaration de 1789), `dispositif_lu` (faux si le dispositif n'a pas été trouvé). Règles (`donnees/revisions.articles_modifies`) : le dispositif commence au premier article qui suit le dernier intitulé « PROPOSITION (PROJET) DE LOI CONSTITUTIONNELLE » (l'exposé des motifs n'est pas lu) ; le dispositif s'arrête aux notes de bas de page et au pied de page du Sénat ; le texte cité entre « » (rédaction nouvelle) est retiré ; un article d'un autre texte (« de la loi », « du code », « de la même loi », « de celle-ci », « de la Charte »…) est écarté, ainsi que toute une phrase qui ne parle que de la Charte de l'environnement ou de la Déclaration (« Après l'article 2 de la Charte…, il est inséré un article 2-1 ») ; un renvoi du texte à ses propres articles (« mentionnée aux articles 1, 2 et 3 », « prévues à l'article 1er ») est écarté si la Constitution n'est pas nommée juste après. Un article créé est compté (« il est inséré un article 72-5 »). Articles rangés dans l'ordre de la Constitution.

### 16.3 Mesure sur les données réelles (poste, 11/12/2026)

- Dossiers de la procédure 7 (fichiers de l'Assemblée du 01/11/2026) : 290, dont 8 projets et 282 propositions ; 360 étapes (323 dépôts, 25 décisions, 10 retraits, 1 réunion du Congrès, 1 promulgation : la révision du 8 mars 2024 sur l'IVG). 17 textes « vivants » (projet, ou proposition adoptée par une assemblée).
- Stock JORF du 08/11/2026 : 25 décrets gardés (27 avec les rectificatifs), de 1960 à 2024 : 18 Congrès, 5 référendums sur un projet de loi, 1 référendum sur une révision (2000), 1 abrogation (19 janvier 2000). Les visas donnent l'article (11 ou 89) pour 16 d'entre eux ; ceux des versions anciennes sont vides.
- CONSTIT : 47 décisions (38 REF, 9 RIP), dont 9 proclamations de résultats (1961 à 2005).
- Textes déposés (pages lues le 11/12/2026, 2 s entre deux requêtes) : 291 à lire (dont un dossier de la 11e législature, gardé au brut mais pas dans les faits), 286 lus, 5 absents (404 : 4 à l'Assemblée, 1 au Sénat). 1,5 Mo dans la base. Dispositif trouvé pour 279 textes ; 7 pages publiées sans le texte (15e et 16e législatures). Contrôle : tous les articles nommés dans les titres des dossiers sont retrouvés ; contextes des articles 1 à 6 relus un par un ; corrections faites pour la Charte, les lois organiques et les renvois internes. Articles les plus cités : 1er (47 textes), 34 (29), 11 (27), 61 (18), 72-4 (14).

## 17. Cour européenne des droits de l'homme (jalon CEDH, étape e, 16/12/2026)

*Définitions écrites d'avance : `docs/synthese/cedh-definitions.md` (règles D1 à D11) ; sources et conditions de la Cour : `docs/synthese/etude-sources-europeennes.md`, § 6 à 6 quater. Le porteur a validé les trois tables le 16/12/2026. Tables vides tant que la transformation (suite de l'étape f) n'existe pas.*

### 17.1 Sources (provenance, étape f)

Collecte écrite le 17/12/2026 (étape f, `backend/collecte/hudoc.py` et `service.collecter_cedh`), décisions du porteur du 17/12 : historique depuis 2010, **50 requêtes par nuit au plus**, une requête toutes les 2 s, flux lu chaque nuit. Deux sources (valeurs de `Source`) :

- **CEDH_ARRETS** : brut `flux` (flux RSS des 30 derniers jours, relu chaque nuit : entrées `{itemid, titre, lien, description, date, requetes}`), bruts `liste-AAAA` (flux RSS d'une année, de l'année en cours à 2010, lu une fois), bruts `001-…` (fiche d'un arrêt, lue une fois : `{url, lien, flux, colonnes}`, `colonnes` = champs de la fiche tels que HUDOC les publie ; `absente: true` si la fiche est introuvable, pour ne pas la redemander). Un arrêt publié en français et en anglais n'est lu qu'une fois (version française, D1).
- **CEDH_EXECUTION** : bruts `requete:<numéro>` (recherche HUDOC-EXEC par le premier numéro de requête d'un arrêt de violation : `{url, requete, arret, resultats, trouves}` ; seules les fiches de l'affaire, `execgroup` « MS », sont gardées, les documents des réunions du Comité, « NG », sont écartés) ; sans résultat, redemandée après 30 jours.

Ordre d'une nuit : flux des 30 jours ; fiches pas encore lues, de la plus récente à la plus ancienne ; quand il n'en reste plus, liste de l'année suivante ; enfin l'exécution. Une erreur arrête les requêtes de la nuit (reprise le lendemain) ; échec (courriel) si la source refuse (403, 429), si le format a changé ou si rien n'a pu être lu. Tableaux annuels de la Cour (`StatCedhAnnuelle`) : référentiel versionné, sans requête. Recoupement du 18/12/2026 : les flux annuels de HUDOC donnent 32 arrêts en 2024 et 20 en 2025, comme les tableaux. Transformation (étape `arrets_cedh`, `donnees/cedh.py`, 17/12/2026) : une ligne `ArretCedh` par fiche lue ; `ExecutionCedh` depuis la fiche française de l'affaire. Règles de lecture :
- **formation** : `documentcollectionid2` (GRANDCHAMBER, COMMITTEE, CHAMBER) ;
- **catégorie** : `violation` non vide → violation (D2) ; sinon `nonviolation` non vide → non-violation ; sinon « règlement amiable » ou « radiation » dans la conclusion → règlement ou radiation ; sinon autre (D5). L'article 41 (satisfaction équitable) n'est jamais compté ;
- **violation conditionnelle** (D8) : repérée dans le texte de la conclusion (« en cas de renvoi », « il y aurait violation »…) ;
- **statut** (D7) : comité et Grande Chambre → définitif ; chambre → renvoyé si un arrêt de Grande Chambre plus récent porte sur une même requête (lien `arret_grande_chambre`), définitif si HUDOC-EXEC donne sa date définitive ou trois mois après le prononcé (article 44 § 2), non définitif sinon. Limite : un renvoi accepté dont l'arrêt de Grande Chambre n'est pas encore rendu ne se voit pas dans les fiches ;
- **date d'introduction** (D10) : pas dans les champs lus, laissée vide.

### 17.2 Faits (application `donnees`)

**ArretCedh** (`FaitSource` : identifiant HUDOC « 001-… » de la version retenue, lien direct HUDOC obligatoire) : un arrêt contre la France, toutes formations ; les décisions ne sont pas gardées (D1). Champs : `numeros_requete` (liste), `titre`, `date` (année de la série, D4), `date_introduction` (si la fiche la donne, D10), `formation` (grande chambre, chambre, comité), `categorie` (violation, non-violation, règlement ou radiation, autre : classes de la Cour, D2 et D5), `articles_violes` et `articles_non_violes` (codes ramenés à l'article : « 8 », « P1-1 », un par article, D3), `violation_conditionnelle` (D8), `conclusion` (texte de la fiche), `ecli`, `langue` (version retenue), `statut` (non définitif, définitif, renvoyé ; D7), `arret_grande_chambre` (pour un arrêt renvoyé : l'arrêt qui le remplace). Un arrêt publié en deux langues n'a qu'une ligne.

**ExecutionCedh** (`FaitSource` : identifiant HUDOC-EXEC « 004-… ») : au plus une par arrêt. Champs : `arret` (un à un), `close` (résolution finale adoptée), `surveillance` (standard, soutenue), `type_affaire` (code publié : L = affaire de référence, R = répétitive), `groupe`, `date_definitive`, `resolution_finale`, `date_resolution_finale`, `examens_comite` (réunions du Comité des Ministres). Affiché tel que publié, sans appréciation.

**StatCedhAnnuelle** (référentiel versionné `donnees/referentiels/cedh_violations_france.csv`, sans enregistrement brut, comme VoteCommissionNomination ; `url_source` = le PDF de la Cour ; modifié le 18/12/2026, migration `donnees/0033`) : une case de la ligne France du tableau annuel de la Cour, de 2010 à 2025 (2013-2025 lus le 16/12/2026 ; 2010-2012 déposés par le porteur et lus le 18/12/2026 ; colonne `2_3_conditionnelle` absente avant 2013). Rechargée à chaque transformation (étape `arrets_cedh`), après contrôle : total = somme des quatre classes. Champs : `annee`, `colonne` (« total », « violation », « non_violation », « reglement_radiation », « autres_arrets », un article ou une sous-colonne : « 8 », « 6_duree », « P1-1 »…), `nombre`. Unique par année et colonne.

**Libellés des articles** (`donnees/convention_edh.py`, pas une table) : intitulé officiel et libellé court de chaque article de la Convention et des protocoles, relevés dans le texte publié par la Cour ; `libelle("8-1")` donne « article 8 (vie privée et familiale) ». Tout numéro d'article affiché passe par là (D11).
