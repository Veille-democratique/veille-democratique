# AN — Dossiers législatifs : inspection sur fichiers réels

*Tâche 2 d'`AVANCEMENT.md`. Inspection du 01/11/2026. Script reproductible : `explorations/an_engagements_motions.py`.*

## 1. Fichiers collectés

| Législature | URL (préfixe `https://data.assemblee-nationale.fr/static/openData/repository/`) | MD5 calculé | MD5 publié | Dossiers |
|---|---|---|---|---|
| 17e | `17/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip` | `c4d7b1f8103213b905ccfae320b7c33a` | identique | 3 380 |
| 16e | `16/loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip` | `e7eb837f9ff3128e3dcbcdeddf6a12d4` | identique | 2 943 |
| 15e | `15/loi/dossiers_legislatifs/Dossiers_Legislatifs_XV.json.zip` | `08f79aa683f73dbfe43b96c3eff0a64d` | identique | 4 980 |

- Pages de téléchargement : `/travaux-parlementaires/dossiers-legislatifs` (17e), `/archives-16e/dossiers-legislatifs`, `/archives-anterieures/archives-15e/dossiers-legislatifs`. **Le nom du fichier diffère pour la 15e** (`_XV`).
- Archive 17e : 11,1 Mo compressé, 39,3 Mo décompressé, 10 954 fichiers (3 380 `dossierParlementaire`, 7 574 `document`).
- **Horodatage (17e)** : en-tête `Last-Modified: Sun, 01 Nov 2026 11:16:29 GMT` ; date affichée sur la page : `2026-11-01 15:16:25` ; horodatage des fichiers dans le zip : 15:16. L'écart de 4 h n'est expliqué ni par l'heure de Paris (UTC+1) ni par l'UTC : **le fuseau de la date affichée reste inconnu** (cadrage 7.4). L'en-tête `Date` de la réponse (14:32 GMT, collecte à 16:55 GMT) indique un cache intermédiaire.
- Chaque archive contient aussi des dossiers d'autres législatures (ex. 17e : 88 dossiers de la 16e, 64 de la 15e) : **dédoublonner par `uid`** lors de la fusion des archives.

## 2. Structure utile aux indicateurs 1 et 2

- Les engagements 49.3 **et** les motions de censure 49.2 sont dans des dossiers de procédure `procedureParlementaire.code = "13"` (« Engagement de la responsabilité gouvernementale »). Le code 13 ne suffit donc pas à identifier un engagement.
- **Engagement** = acte `codeActe = "AN21-DGVT"` (`DeclarationGouvernement_Type`) **avec** `typeDeclaration.fam_code = "Art.49.3"`, et `texteAssocie = "DECLANR5L{lég}B{n° de texte}-N{k}"`. Le filtre sur `fam_code` est nécessaire : `AN21-DGVT` sert aussi aux déclarations de l'article 50-1 (ex. `DLR5L16N49575`, procédure 11). Dans les trois archives, aucun dossier ne contient plus d'un engagement.
- **Motion** = acte `AN21-MOTION` (`DepotMotionCensure_Type`) : date de dépôt, `texteAssocie` (identifiant de la motion), `dateRetrait`. Son issue est dans l'acte enfant `AN21-MOTION-VOTE` : `decision.libelle` (« Motion rejetée » / « Motion adoptée », codes `TSORTMOT02` / `TSORTMOT01`) et `voteRefs.voteRef` (identifiant du scrutin, ex. `VTANR5L17V519`).
- **Motion provoquée** = acte `AN21-MOTION` **imbriqué sous** l'acte `AN21-DGVT` : le rattachement à l'engagement est donc structurel (16e et 17e), sans recours à la date ou à l'intitulé. Plusieurs motions peuvent être rattachées au même engagement.
- **Texte concerné et ventilation budgétaire** : le numéro de texte `B{n}` de l'identifiant de déclaration renvoie au dossier du texte (dossier hôte), qui contient lui aussi l'engagement (actes `CMP-DGVT`, `ANNLEC-DGVT`, `ANLDEF-DGVT`… qui indiquent en outre la lecture concernée). La procédure du dossier hôte (code 3 « PLF de l'année », 4 « PLFSS », 21 « PLF rectificative », 33 « loi d'approbation des comptes ») donne la ventilation budgétaire / autres. **Rapprocher sur le numéro `B{n}` sans le suffixe `-N{k}`** : le dossier hôte du PLFRSS 2023 cite `DECLANR5L16B0950` alors que le dossier d'engagement cite `DECLANR5L16B0950-N0`.
- Le PLFRSS (financement rectificatif de la sécurité sociale) relève du code 4, comme le PLFSS.

## 3. Résultats par législature

| | 15e | 16e | 17e (au 01/11/2026) |
|---|---|---|---|
| Engagements 49.3 | 1 (2020) | 23 (10 en 2022, 13 en 2023) | 8 (1 en 2024, 4 en 2025, 3 en 2026) |
| Ventilation (dossier hôte) | 1 projet de loi ordinaire | 10 PLF, 11 PLFSS/PLFRSS, 2 projets de loi ordinaires | 4 PLF, 4 PLFSS |
| Motions de censure | 5 | 34, dont 28 provoquées | 24, dont 12 provoquées |
| Motions sans acte de vote | 5 (toutes) | 6 | 3 |
| Votes sans référence de scrutin | — | 26 sur 28 | 0 |

17e en détail : 8 engagements, dont un a entraîné l'adoption d'une motion (`MIONANR5L17B0638-N2`, 04/12/2024, scrutin `VTANR5L17V519`) ; la seconde motion déposée sur cet engagement (`-N3`) n'a logiquement pas été votée. Numérotation des motions continue de N1 à N24.

## 4. Lacunes constatées

1. **15e législature : données nettement plus pauvres.** Les motions n'ont ni identifiant (`texteAssocie` vide), ni acte de vote, ni rattachement structurel à l'engagement (les deux motions du 29/02/2020 sont dans le dossier d'engagement, mais pas sous l'acte `AN21-DGVT`). Pour la 15e, issue et voix devront venir des scrutins, et le rattachement se fera par dossier et par date.
2. **16e législature : 26 votes sur 28 sans référence de scrutin**, et 6 motions sans acte de vote, dont les deux motions de mars 2023 sur le PLFRSS 2023 (`B0950-N15`, `N16`), qui ont pourtant été votées (à confirmer dans les scrutins). Rapprochement avec les scrutins nécessaire (tâche 3).
3. **17e législature : 2 motions sans acte de vote** (`MIONANR5L17-N12` et `N13`, déposées le 13/10/2025). À rechercher dans les scrutins (tâche 3).
4. **Session parlementaire** : aucun champ ne distingue session ordinaire et extraordinaire. Les identifiants de réunion (`RUANR5L17S2025…`) portent l'année parlementaire (octobre à septembre, sessions extraordinaires de juillet et septembre comprises), pas le type de session. Une source du calendrier des sessions (décrets de convocation des sessions extraordinaires) reste à identifier.
5. 16e : numéros de motion en double (`MIONANR5L16-N1`, `MIONANR5L16B1682-N1`, `MIONANR5L16B1940-N1`) : la numérotation n'est pas un identifiant fiable, utiliser l'identifiant complet.

## 5. Conséquences pour le cadrage (à valider)

- **Indicateur 1** : calculable sur les trois législatures à partir des seuls dossiers législatifs, ventilation budgétaire comprise. Point « structure exacte des dossiers d'engagement » levé.
- **Indicateur 2** : nombre et rattachement disponibles (sauf rattachement 15e) ; **voix et seuil doivent venir des scrutins**, et l'issue elle-même manque pour une partie des motions. Point « méthode de rattachement » levé pour 16e–17e.
- **Ventilation par session** : bloquée tant qu'une source du calendrier des sessions n'est pas identifiée.
- Contrôle recommandé : comparer les décomptes à une source indépendante (liste officielle publiée par l'AN, si elle existe) avant publication.
