# Maquette du site — premier jalon

*Étape 10 de la feuille de route. Décisions du porteur du 01/11/2026.*

## 1. Plan du site (validé)

| URL | Contenu |
|---|---|
| `/` | Accueil : 3 cartes (49.3, motions de censure, Conseil constitutionnel), chacune avec un chiffre clé et un mini-graphique ; lien vers la méthodologie. |
| `/indicateurs/49-3` | Histogramme par législature ; clic → années parlementaires → sessions → liste des engagements (texte concerné, lecture, motions provoquées, source). Composition de l'Assemblée affichée à côté, sans commentaire. |
| `/indicateurs/motions-de-censure` | Barres empilées (alinéa 2 / alinéa 3) ; clic → chaque motion avec voix « pour » comparées au seuil d'adoption, écart au seuil, mode de rattachement. |
| `/indicateurs/conseil-constitutionnel` | Barres empilées par issue (conformité, non-conformité partielle, totale ; réserves en attribut) ; bascule « part des lois déférées / part des lois promulguées » ; clic → décisions. Section distincte : décisions sur les traités (article 54), hors taux. |
| `/composition` | Composition de l'Assemblée à une date choisie. |
| `/methodologie` | Définitions versionnées, règles de rattachement et de classement, principes de présentation (cadrage 2.6), licences et mentions (DILA, AN). |
| `/sources-et-corrections` | Collectes (dates, MD5), corrections automatiques et manuelles, contrôles de cohérence. |
| `/donnees` | Exports CSV et documentation de l'API. |

Chaque niveau de drill-down a sa propre URL (indexable, partageable). Chaque page : **résumé en texte** (grand public) → **graphique** → **tableau de données sourcé**.

## 2. Couleurs des groupes politiques

**Couleurs usuelles des partis**, en reprenant **les couleurs publiées par l'Assemblée nationale** (champ `couleurAssociee` des organes de type GP dans AMO30), et non une palette choisie par l'observatoire : le choix reste sourcé. Point d'attention : AMO30 attribue la même couleur à plusieurs groupes (ex. UDR, UDDPLR, AD : `#3367A7`) ; ces groupes seront distingués par leur libellé et, si nécessaire, une variation de motif documentée.

À implémenter : champ `couleur` sur `GroupePolitique` (lu dans AMO30).

## 3. Composition de l'Assemblée

**Hémicycle** aux couleurs de l'AN, groupes placés selon leur **placement réel** (moyenne des numéros de siège de leurs membres, champ `placeHemicycle` d'AMO30 ; décision du 01/11/2026), avec **tableau des effectifs** sourcé dessous ; version compacte (barre empilée) à côté des courbes des indicateurs.

## 4. Style général

**Institutionnel**, avec la mention **« non officiel »** dans l'en-tête.

Contraintes à respecter pour ne pas laisser croire à un site de l'État :
- ne pas utiliser le Système de design de l'État (DSFR), la police Marianne ni le bloc-marque « République française » : leur usage est réservé aux sites de l'administration ;
- s'en inspirer seulement dans l'esprit : fond clair, bleu sobre comme couleur d'accent, typographie libre et très lisible, grille simple, accessibilité soignée ;
- en-tête : nom de l'observatoire + bandeau « Site citoyen non officiel — sans lien avec l'Assemblée nationale ni le Conseil constitutionnel » ;
- pied de page : sources, licences, contact.

Les couleurs vives restent réservées aux données (groupes politiques, issues des décisions).
