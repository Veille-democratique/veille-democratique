# Lois promulguées (15e–17e législatures) : comparaison des sources

*Tâche 9 d'`AVANCEMENT.md`. Inspection du 01/11/2026. Script reproductible : `explorations/lois_promulguees.py`. Objet : choisir la source du dénominateur « lois promulguées » de l'indicateur 3.*

## 1. Sources examinées

| Source | Où | Identification d'une loi promulguée | Lois depuis le 21/06/2017 |
|---|---|---|---|
| **AN — dossiers législatifs** (archives déjà collectées, tâche 2) | acte `PROM-PUB` (`Promulgation_Type`) | `codeLoi` (ex. `2019-486`), `dateActe`, `titreLoi`, `infoJO` (date et n° du JO, NOR, lien Légifrance), procédure du dossier | **607** |
| **DOLE (DILA)** — `https://echanges.dila.gouv.fr/OPENDATA/DOLE/` | dossier de `TYPE = LOI_PUBLIEE` | numéro extrait du titre (« LOI n° 2021-695 du… »), champ `LEGISLATURE` | **465** (15e : 251, 16e : 99, 17e : 115) |
| **Légifrance (PISTE)** | — | non testé (compte PISTE pas encore créé) | — |

DOLE : stock `Freemium_dole_global_20250713-140000.tar.gz` (18 Mo) et 277 archives incrémentales (34 Mo au total), fusionnés comme pour CONSTIT. Pas de MD5 publié. Le fonds contient aussi les ordonnances, projets et propositions de loi.

## 2. Comparaison loi par loi

- **AN sans DOLE : 153 lois**, toutes des **lois autorisant la ratification ou l'approbation d'un traité ou d'une convention** (135 classées comme telles par l'AN, 18 classées « Projet de loi ordinaire » mais dont le titre commence par « autorisant l'approbation / la ratification »). **DOLE ne couvre pas ces lois.**
- **DOLE sans AN : 10 lois**, toutes de la 15e législature (ex. `2017-1339` pour la confiance dans la vie politique, `2018-51`, `2020-839`). Les dossiers AN correspondants n'ont pas d'acte de promulgation : **l'AN est incomplète**.
- **Hors lois de traités**, l'AN compte 470 lois et DOLE 465 : les deux sources concordent à quelques unités près, une fois les écarts ci-dessus expliqués.
- Anomalie AN : loi `2021-191` datée du `0021-02-24`.

## 3. Rapprochement avec les lois déférées (CONSTIT)

- 151 lois déférées (DC03 et DC04) depuis le 21/06/2017, identifiées par `LOI_DEF/@num`.
- Toutes sont retrouvées dans l'AN ou dans DOLE, à deux anomalies CONSTIT près :
  - `"2017-1640 "` : espace en fin de numéro, à nettoyer ;
  - `2020-336` (décision 2020-798 DC, loi HADOPI) : **erreur de numéro dans CONSTIT**. L'AN et DOLE donnent tous deux la loi `2020-366` du 30/03/2020.
- `2017-1339` (confiance dans la vie politique) : déférée, présente dans DOLE, absente de l'AN.

Conséquence : le rapprochement « loi déférée → loi promulguée » doit se faire sur le numéro de loi nettoyé. Il faut prévoir un contrôle par date et titre quand le numéro ne correspond pas, et consigner les corrections appliquées.

## 4. Décision (01/11/2026)

Recommandation ci-dessous validée : source AN avec contrôle DOLE ; lois de traités exclues du dénominateur et affichées à part.

### Recommandation initiale

- **Source principale : AN** (actes `PROM-PUB`). Déjà collectée, elle fournit le NOR, le lien Légifrance, la procédure et le dossier ; c'est la même source que les indicateurs 1 et 2.
- **Contrôle croisé : DOLE**, qui complète les lois absentes de l'AN (10 en 15e législature). Chaque écart est consigné.
- **Périmètre du dénominateur à trancher** : inclure ou non les lois autorisant la ratification ou l'approbation d'un traité (environ 150 sur la période). Ces lois ne sont presque jamais déférées au Conseil constitutionnel, et DOLE ne les couvre pas. Les inclure fait mécaniquement baisser la part de censures rapportée aux lois promulguées.
- **Légifrance (PISTE)** n'est pas nécessaire pour ce dénominateur.
