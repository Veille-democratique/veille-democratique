# AN — Scrutins : inspection sur fichiers réels

*Tâche 3 d'`AVANCEMENT.md`. Inspection du 01/11/2026. Scripts reproductibles : `explorations/an_motions_scrutins.py` (s'appuie sur `explorations/an_engagements_motions.py`).*

## 1. Fichiers collectés

| Législature | URL (préfixe `https://data.assemblee-nationale.fr/static/openData/repository/`) | MD5 calculé = publié | Scrutins | Taille décompressée |
|---|---|---|---|---|
| 17e | `17/loi/scrutins/Scrutins.json.zip` | `d9235adb8e8d598e9c1a82f62e50f817` | 9 459 | 202 Mo |
| 16e | `16/loi/scrutins/Scrutins.json.zip` | `fd88a684d8eeca8725c469aa332a7b3e` | 4 106 | 74 Mo |
| 15e | `15/loi/scrutins/Scrutins_XV.json.zip` | `df161de32586f3de9684bd0c0ebf6a40` | 4 417 | 64 Mo |

Pages : `/travaux-parlementaires/votes` (17e), `/archives-16e/votes`, `/archives-anterieures/archives-15e/scrutins`. Un fichier JSON par scrutin.

## 2. Structure utile à l'indicateur 2

- **Motion de censure** = `typeVote.codeTypeVote = "MOC"`. Types observés par ailleurs : `SPO` (scrutin public ordinaire), `SPS` (solennel), `SSG` (1 cas en 16e).
- **Spontanée / provoquée** : le titre précise « article 49, alinéa 2 » ou « alinéa 3 ». Tous les scrutins MOC des trois législatures contiennent l'une des deux mentions.
- **Résultat** : `sort.code` (`adopté` / `rejeté`).
- **Voix** : `syntheseVote.decompte.pour` (seules les voix « pour » sont recensées, conformément au règlement : `contre` et `abstentions` valent 0).
- **Seuil d'adoption : présent dans chaque scrutin** (`syntheseVote.nbrSuffragesRequis`). Valeurs relevées : 289 (15e) ; 287, 288, 289 (16e) ; 288, 289 (17e). Il varie bien selon le nombre de sièges pourvus : point « seuil » du cadrage levé, le seuil se lit dans le scrutin. Le libellé `typeVote.typeMajorite` change entre la 16e (« majorité des membres composant l'Assemblée nationale ») et la 17e (« Majorité requise pour une motion de censure ») : ne pas s'appuyer dessus.
- **Ventilation par groupe** : `ventilationVotes.organe.groupes.groupe[]` donne, pour chaque groupe, `nombreMembresGroupe` et le décompte des voix, avec le vote nominatif (`acteurRef`). Cela fournit la **composition de l'Assemblée par groupe à la date de chaque scrutin** : piste pour la tâche 7 (affichage du contexte de majorité).
- **Aucun lien direct vers le dossier** : `objet.dossierLegislatif` est vide pour les scrutins MOC. Le lien se fait depuis le dossier (`voteRef`) ou par rapprochement (§ 4).
- **Session** : `sessionRef` (ex. `SCR5A2025O1`), voir § 5.

## 3. Décomptes

| | 15e | 16e | 17e (au 01/11/2026) |
|---|---|---|---|
| Scrutins MOC | 5 | 34 | 23 |
| dont alinéa 2 (spontanées) | 3 | 6 | 12 |
| dont alinéa 3 (provoquées) | 2 | 28 | 11 |
| Motions adoptées | 0 | 0 | 1 (`VTANR5L17V519`, 04/12/2024, 331 voix pour un seuil de 288) |
| Motions des dossiers législatifs | 5 | 34 | 24 |

L'écart de la 17e (24 motions, 23 scrutins) correspond à la motion `MIONANR5L17B0638-N3`, non votée car la motion précédente sur le même engagement a été adoptée.

Les votes absents des dossiers législatifs (tâche 2) sont tous retrouvés :
- 17e : motions `N12` et `N13` du 13/10/2025, votées le 16/10/2025 (`VTANR5L17V3058`, 271 voix ; `VTANR5L17V3059`, 144 voix).
- 16e : motions de mars 2023 sur le PLFRSS 2023, votées le 20/03/2023 (`VTANR5L16V1240`, 278 voix pour un seuil de 287 ; `VTANR5L16V1241`, 94 voix).
- 15e : les 5 motions (31/07/2018 ×2, 13/12/2018, 03/03/2020 ×2).

## 4. Rapprochement scrutin de motion provoquée → engagement

Méthode (script `an_motions_scrutins.py`) :
1. par la référence de scrutin (`voteRef`) quand le dossier la fournit (17e : 11 sur 11) ;
2. sinon, en parcourant les scrutins « alinéa 3 » dans l'ordre de leur numéro, rattachement à l'engagement **le plus ancien** qui précède le scrutin de 1 à 10 jours et dont toutes les motions ne sont pas déjà rattachées (16e : 28 ; 15e : 2).

Validation :
- **17e** : en ignorant les `voteRef`, la méthode séquentielle redonne exactement les 11 rattachements officiels.
- **16e** : 20 rattachements concordent avec la date de vote inscrite au dossier ; 2 discordent, à cause d'erreurs de date dans le dossier (motion votée le 04/11/2022, dossier au 04/12/2022 ; scrutin du 29/09/2023, dossier au 30/09/2023) ; 6 ne sont pas vérifiables (dossier sans date de vote).
- **Cas à confirmer** : le 24/10/2022, 3 scrutins (`V358`, `V359`, `V360`) portent sur 2 engagements (PLF 2023 1re partie, 2 motions ; PLFSS 2023 3e partie, 1 motion). Le rattachement séquentiel (`V358`, `V359` → PLF ; `V360` → PLFSS) est cohérent avec les séances : `V358` et `V359` en 1re séance, `V360` en 2e séance. **Confirmé le 03/11/2026** par les pages des dossiers sur le site de l'AN, qui donnent le nombre de signataires de chaque motion, à rapprocher des auteurs cités dans le titre de chaque scrutin : PLF, motion du 19/10/2022, « 151 députés » ↔ `V358` (Mmes Chatelain et Panot, MM. Vallaud et Chassaigne et 147 membres, soit 151) ; PLF, motion du 20/10/2022, « 90 députés » ↔ `V359` (Mme Le Pen et 89 membres) ; PLFSS, motion du 20/10/2022, « 150 députés » ↔ `V360` (M. Vallaud, Mmes Panot et Chatelain, M. Chassaigne et 146 membres). Les deux motions spontanées du 13/10/2025, rattachées aussi par l'ordre chronologique, sont confirmées par les noms des auteurs, identiques dans la motion et le scrutin (`V3058` Panot, `V3059` Le Pen et Ciotti).
- Pour chaque engagement des trois législatures, le nombre de scrutins rattachés est égal au nombre de motions du dossier (sauf `B0638`, voir § 3).

## 5. Sessions parlementaires

Contrairement aux dossiers législatifs, **chaque scrutin porte sa session** (`sessionRef = SCR5A{année}{type}{n}`) :
- `O1` : session ordinaire (octobre à juin) ;
- `E1`, `E2`, `E3` : sessions extraordinaires (juillet, septembre) ;
- `I1` (15e, septembre 2020) et `I2` (16e, du 25/09 au 03/10/2023) : **signification inconnue**. Ces codes chevauchent des sessions `E2` aux mêmes dates (et `O1` le 03/10/2023).

La ventilation ordinaire / extraordinaire est donc plus accessible que prévu (pas besoin des décrets, sauf pour lever l'ambiguïté des codes `I`). Les engagements n'ont pas de `sessionRef` : il faudrait reprendre celle des scrutins du même jour.

## 6. Conséquences pour le cadrage

- **Indicateur 2 calculable sur les trois législatures** à partir des scrutins (nombre, type, voix, seuil, issue), avec rattachement aux engagements : structurel ou par `voteRef` en 17e, séquentiel en 15e et 16e (méthode à publier).
- **Écart au seuil** = `nbrSuffragesRequis − pour`, calculable pour chaque motion.
- Point du cadrage 7.5 « seuil requis dans les données de scrutin » : levé.
