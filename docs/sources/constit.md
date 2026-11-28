# CONSTIT (DILA) — Décisions du Conseil constitutionnel : inspection sur fichiers réels

*Tâche 4 d'`AVANCEMENT.md`. Inspection du 01/11/2026. Script reproductible : `explorations/constit_decisions_dc.py`.*

## 1. Fichiers collectés

- Serveur : `https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/` (sans compte).
- **Stock** : `Freemium_constit_global_20250713-140000.tar.gz` (12 Mo, 7 112 décisions, daté du 13/07/2025).
- **Incréments** : 23 archives `CONSTIT_AAAAMMJJ-HHMMSS.tar.gz`, du 16/07/2025 au 19/10/2026 (de 6 Ko à 747 Ko), soit 525 fichiers XML : 311 nouvelles décisions et 214 remplacements de décisions existantes (corrections). **Aucune liste de suppression** n'a été trouvée.
- Stock et incréments fusionnés (les incréments écrasent le stock, dans l'ordre chronologique) : **7 423 décisions**.
- **Pas d'empreinte MD5 publiée** : à la collecte, conserver la date de l'index du serveur (`Last modified`), le nom du fichier (qui contient l'horodatage) et calculer un MD5 local.
- La fiche de présentation DILA (`DILA_CONSTIT_Presentation_20170824.pdf`, 2017) annonce : un nouveau stock au moins une fois par an (le dernier date de juillet 2025, il n'y en a pas eu depuis) ; jusqu'à 5 diffusions par semaine ; l'obligation, pour une première intégration, de partir du dernier stock.
- **Licence ouverte 2.0.** Mentions obligatoires : paternité (DILA), URL longue de téléchargement, nom et date du fichier téléchargé. À prévoir dans la page de méthodologie.

**Délais de mise à jour constatés** :
- les DC du 14/08/2026 n'apparaissent que dans l'incrément du 05/10/2026, soit environ 7 semaines (période estivale) ;
- les décisions du 08/10/2026 apparaissent dans l'incrément du 19/10/2026, soit 11 jours.

Cela dépasse parfois le délai « moins d'un mois » du cadrage (7.1). Dernière décision DC du fonds : 14/08/2026.

## 2. Structure (XML `TEXTE_JURI_CONSTIT`)

Métadonnées utiles (`META_JURI` et `META_JURI_CONSTIT`) :

| Champ | Contenu | Remarque |
|---|---|---|
| `NATURE` | `DC`, `QPC`, `AN`, `SEN`, `L`, `ORGA`… | 945 décisions DC au total, depuis 1959 |
| `NUMERO` | ex. `2019-794` | **Non unique** : partagé entre une DC et une QPC (ex. 2019-794). Identifiant fiable : `ECLI` (ex. `ECLI:FR:CC:2019:2019.794.DC`) ou `ID` |
| `DATE_DEC` | date de la décision | |
| `SOLUTION` | issue de la décision | **Champ présent et renseigné pour toutes les DC** (voir § 3) |
| `NATURE_QUALIFIEE` | `DC01` à `DC04` | Codes non documentés dans la fiche DILA ; signification déduite des titres : `DC01` traités (art. 54), `DC02` règlements des assemblées, `DC03` lois organiques, `DC04` lois ordinaires |
| `LOI_DEF` | attributs `date`, `num` et titre de la loi promulguée | Valeur sentinelle `date="2999-01-01"`, `num=""` quand il n'y a pas de loi (règlements, traités, décisions annexes) |
| `ECLI`, `URL_CC`, `TITRE_JO` | identifiant européen, lien vers le site du Conseil, référence au JO | Présents pour toutes les DC : sourcing direct possible sans PISTE |
| `SAISINES`, `OBSERVATIONS` | lettres de saisine, observations du Gouvernement | **`SAISINES` est vide pour les 167 DC depuis 2017**, contrairement à ce qu'annonce la fiche DILA |

Les auteurs de la saisine figurent dans le texte de la décision (« LE CONSEIL CONSTITUTIONNEL A ÉTÉ SAISI, le …, par … ») ; on pourrait les extraire, mais ce n'est pas nécessaire pour le premier jalon.

## 3. Valeurs de `SOLUTION` (945 DC ; entre parenthèses, les 167 DC depuis le 21/06/2017)

| Valeur | Total | Depuis 2017 |
|---|---|---|
| Conformité | 403 | 58 |
| Non conformité partielle | 297 | 43 |
| Non conformité partielle - réserve | 110 | 37 |
| Conformité - réserve | 71 | 20 |
| Non conformité totale | 20 | 1 |
| Non conformité partielle - réserve - déclassement organique | 13 | 1 |
| Conformité - déclassement organique | 10 | 1 |
| Conformité - réserve - déclassement organique | 4 | 1 |
| Non conformité partielle - déclassement organique | 2 | 1 |
| Non conformité partielle - effet différé (- réserve) | 2 | 0 |
| Rejet | 4 | 2 |
| Irrecevabilité | 4 | 2 |
| Incompétence pour statuer | 4 | 0 |
| Non lieu à statuer | 1 | 0 |

- Les valeurs sont **composées** : une issue principale (`Conformité` / `Non conformité partielle` / `Non conformité totale`), suivie de modificateurs (`réserve`, `déclassement organique`, `effet différé`) séparés par « - ». Elles se décomposent mécaniquement, sans interprétation.
- **Décisions annexes classées DC** : depuis 2017, 2 « Rejet » (demandes de récusation, numéros suffixés `2026-910-1` et `2026-910-2`) et 2 « Irrecevabilité » (`2024-870` et `2024-871`, saisines visant la loi n° 2024-850 sur les ingérences étrangères). Elles ne portent pas sur la conformité d'une loi et doivent être exclues du décompte.

## 4. Décomptes depuis le 21/06/2017 (début de la 15e législature)

| `NATURE_QUALIFIEE` | Décisions | Saisine |
|---|---|---|
| DC04 (lois ordinaires) | 120 (dont 4 décisions annexes) | facultative (art. 61, al. 2) |
| DC03 (lois organiques) | 34 | obligatoire (art. 61, al. 1) |
| DC02 (règlements des assemblées) | 12 | obligatoire |
| DC01 (traités) | 1 | facultative (art. 54) |

Par année : 2017 : 9 ; 2018 : 19 ; 2019 : 19 ; 2020 : 16 ; 2021 : 21 ; 2022 : 12 ; 2023 : 15 ; 2024 : 12 ; 2025 : 26 ; 2026 : 18 (au 14/08).

La ventilation « saisine obligatoire / facultative » du cadrage se déduit de `NATURE_QUALIFIEE`, sans lire les saisines.

## 5. Conséquences pour le cadrage

- **Point levé** (cadrage 3.1, indicateur 3) : le champ d'issue existe (`SOLUTION`), il est renseigné pour toutes les DC, et ses valeurs sont listées ci-dessus. CONSTIT suffit comme voie principale ; PISTE n'est pas nécessaire pour l'ECLI ni pour le lien vers la décision (`URL_CC`).
- **Dénominateur « lois déférées »** : décisions DC03 et DC04, hors décisions annexes. Attention, une même loi peut faire l'objet de plusieurs décisions (ex. `2024-870` et `2024-871`).
- **Dénominateur « lois promulguées »** : non fourni par CONSTIT (`LOI_DEF` ne couvre que les lois déférées). Source à trancher (cadrage 10 : dossiers législatifs, DOLE ou Légifrance).
- **Règles arrêtées le 01/11/2026** (cadrage 3.1) : périmètre (lois ordinaires et organiques dans les taux, traités à part, règlements non présentés, annexes exclues) ; classement par issue principale avec réserves en attribut ; rattachement à la législature selon la date de la décision.
