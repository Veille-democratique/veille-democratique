# Sessions parlementaires et composition de l'Assemblée

*Tâches 7 et 8 d'`AVANCEMENT.md`. Inspection du 01/11/2026. Script reproductible : `explorations/sessions_composition.py`.*

## 1. Session d'une date (tâche 7)

### Règle retenue (01/11/2026) : la date, selon l'article 28 de la Constitution

- **Session ordinaire** : du premier jour ouvrable d'octobre au dernier jour ouvrable de juin.
- **Session extraordinaire** : toute séance tenue en dehors de cette période (convoquée par décret, art. 29 et 30).
- **Année parlementaire** : d'octobre à septembre.

### Contrôle sur les 17 981 scrutins de l'AN des 15e à 17e législatures

Le Congrès est exclu (`VTCG…`).

| Code `sessionRef` | Règle : ordinaire | Règle : extraordinaire |
|---|---|---|
| `O` | 15 927 | 0 |
| `E` | 0 | 1 958 |
| `I` | 9 | 87 |

- **Concordance totale** avec les codes `O` et `E` (17 885 scrutins).
- **Codes `I` élucidés en pratique** : ils alternent séance par séance avec `E` pendant les sessions extraordinaires de septembre 2020 et septembre 2023 (ex. séances `…IDS27597` en `E2`, `…IDS27598` en `I2`, `…IDS27599` en `E2`). Il s'agit vraisemblablement d'un artefact de codage. Les 9 scrutins `I` des 2 et 3 octobre 2023 tombent en session ordinaire (ouverte le lundi 2 octobre 2023), et d'autres scrutins du 03/10/2023 sont d'ailleurs codés `O1`. La règle par la date tranche ces cas sans ambiguïté.
- **Engagements 49.3** : la règle s'applique directement à leur date, sans passer par les scrutins. Résultat : 31 en session ordinaire, 1 en session extraordinaire (27/09/2023, 16e législature).
- Le code `sessionRef` des scrutins reste conservé dans les données brutes et sert de contrôle.

## 2. Composition de l'Assemblée (tâche 8)

### Source : AMO30 (« historique des députés »)

- Fichier : `https://data.assemblee-nationale.fr/static/openData/repository/17/amo/tous_acteurs_mandats_organes_xi_legislature/AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip` (13,7 Mo ; MD5 `f3333c95d7adad4b7af8a951ed9dd1bc`, conforme à celui publié ; `Last-Modified` du 01/11/2026 01:34 GMT).
- Contenu : 3 175 acteurs, 10 819 organes, depuis la 11e législature.
- **Groupes politiques** : organes `codeType = GP`, avec `libelle`, `libelleAbrev` (ex. `LFI-NFP`, `EPR`) et dates de vie. Ce sont les codes `PO…` cités dans les scrutins : **tous sont résolus**, sauf `PO0` (voir § 3).
- **Appartenance** : mandats de type `GP` des acteurs (`dateDebut`, `dateFin`, qualité : « Membre », « Membre apparenté », « Député non-inscrit », « Président »). La présidence d'un groupe est un mandat en plus de l'appartenance : il ne faut pas la compter deux fois.

### Contrôle : effectifs calculés depuis AMO30 et effectifs publiés dans les scrutins

- Effectif d'un groupe à une date = nombre de députés distincts ayant un mandat `GP` actif ce jour-là (date de fin incluse).
- **98,7 % de concordance** sur 198 934 couples (scrutin, groupe), soit 196 443 effectifs identiques.
- Principaux écarts :
  - `PO800496` (ancien groupe socialiste de la 16e) : les scrutins continuent de le citer après sa dissolution le 18/10/2023, alors qu'AMO30 le remplace par `PO830170`. C'est une anomalie des scrutins.
  - `PO840056` (non-inscrits de la 17e), `PO845425` (DR), `PO845407` (EPR) : écarts d'une unité, autour des changements de groupe. À examiner à l'implémentation.

### Décision (01/11/2026) : recommandation ci-dessous validée

- **Source principale : AMO30.** Elle donne la composition à n'importe quelle date, y compris un jour sans scrutin (comme le jour d'un engagement), avec les noms des groupes.
- **Contrôle : `nombreMembresGroupe` des scrutins** (table `ScrutinGroupe`), avec consignation des écarts.
- Conséquence sur le modèle : ajouter une table **GroupePolitique** (`uid`, `libelle`, `libelle_abrege`, `date_debut`, `date_fin`, `legislature`) et une table **AppartenanceGroupe** (`acteur`, `groupe`, `qualite`, `date_debut`, `date_fin`). AMO30 s'ajoute aux sources collectées.

## 3. Anomalies relevées

- `VTCGR5L16V1` (04/03/2024) : scrutin du **Congrès** (révision constitutionnelle sur l'IVG), dans l'archive des scrutins de l'AN, avec les groupes du Sénat. À exclure des statistiques de l'Assemblée.
- 14 scrutins de la 17e législature (02/12/2024) n'ont que des groupes `PO0` : ventilation par groupe inutilisable pour ces scrutins.
