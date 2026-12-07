# Relecture continue de L7 et L8 a (épreuve D3)

*Décision du porteur du 21/11/2026 : **corrections automatiques**. La revue de nuit relit les occurrences nouvelles et applique elle-même les corrections, comme la relecture initiale du 19/11 (faite par l'IA, sans validation ligne par ligne du porteur). Aucune action du porteur n'est attendue.*

## Ce qui est relu

- **L7** (`I7 disqualifier les arbitres`) : toutes les occurrences (emplois, mises à distance, hors sujet, indécis).
- **L8 a** (`I8a hors de la communauté politique`) : les emplois (l'erreur mesurée du modèle : des désignations dénoncées comptées comme emplois, environ 10 %).
- **L1** : si une expression nouvelle entre au registre, la date de son premier emploi et de son premier emploi par un membre du Gouvernement.
- Seulement les occurrences des séances **postérieures** à la date de `docs/jalon3/relecture.json` pour la liste.

## Sénat (jalon 5, depuis le 23/11/2026)

Mêmes règles pour les comptes rendus du Sénat : données `data/jalon5/occurrences-senat.jsonl` et `data/jalon5/classement-senat-v7.jsonl` ; dates sous la clé `senat` de `relecture.json` ; motif préfixé « L7 (Sénat) » ou « L8 a (Sénat) ». Première relecture complète le 23/11/2026 (22 occurrences de L7, 116 emplois de L8 a, 9 corrections). Le plafond de 60 occurrences par nuit vaut pour les deux chambres ensemble.

## Données (poste du porteur, hors dépôt)

- `data/jalon3/occurrences.jsonl` : une occurrence par ligne (`id`, `jour`, `listes`, `expressions`, `orateur`, `qualite`, `categorie`, `interruption`, `extrait`).
- `data/jalon3/classement-v7.jsonl` : la classe et la justification du modèle (`id`, `classe`, `justification`).
- `docs/jalon3/corrections-relecture.csv` : corrections déjà faites (une correction déjà présente n'est pas refaite).

Mis à jour chaque semaine par la tâche `observatoire-jalon3` (`deploiement/poste/jalon3-hebdo.sh`). Aucun appel à une API externe : la relecture est faite par l'agent lui-même.

## Règles de relecture

- Lire l'extrait en entier et appliquer les consignes en vigueur (`docs/jalon3/consignes-classement-v7.txt`) et les cinq règles de la page de méthode, comme le 19/11.
- Ne corriger que sur un **désaccord net** ; dans le doute, laisser la classe du modèle.
- Une ligne par correction dans `corrections-relecture.csv` : `uid,classe,motif`, motif au format des lignes existantes : `L8 a, relecture de l'agent (JJ/MM) : « citation courte » : raison` (le site retire le préfixe jusqu'aux deux-points qui précèdent la citation).
- Mettre la date de la liste dans `relecture.json` à la **dernière séance relue** (`AAAA-MM-JJ`), même sans correction.

## Publication

1. Branche dédiée, commit, PR. **Avant la mise en ligne du jalon 3** : PR vers `jalon3`, fusionnée par l'agent après les vérifications (`gh pr checks N --watch && gh pr merge N --merge`), sans déploiement.
2. **Après la mise en ligne** : PR vers `main`, fusionnée de même après les vérifications, puis `bash deploiement/deployer.sh` (copie le CSV et `relecture.json`) et `bash deploiement/envoyer_listes.sh data/jalon5/envoi` (import des deux chambres, qui applique les corrections). Avant l'envoi, vérifier que ce dossier est à jour (date de `occurrences.jsonl` postérieure à celle des fichiers de `data/jalon3` et `data/jalon5`) ; sinon le refaire avec `explorations/cr_fusionner.py`, comme l'étape 4 de `deploiement/poste/jalon3-hebdo.sh` (revue n° 31 : un dossier périmé a retiré pour 8 minutes les débats de 2010 à 2017).
3. Si les vérifications échouent : ne pas fusionner, le signaler dans le résumé de la revue de nuit. Les pages restent exactes : elles affichent la date de `relecture.json` et le nombre d'occurrences plus récentes en attente.
4. Rapport de la revue de nuit, rubrique « Relecture continue », pour que le porteur relise (demande du 21/11/2026) :
   - chaque **correction** en détail : date de la séance, orateur et groupe, expression, citation courte de l'extrait, classe du modèle → classe retenue, motif, lien vers le compte rendu ;
   - la liste courte des occurrences **relues et confirmées** : date, expression, classe, lien ;
   - la date atteinte. Le résumé du réveil donne le nombre de corrections et de confirmations dans « Ce qui demande ton avis ».

## Garde-fous

- Plafond : 60 occurrences relues par nuit ; au-delà, la suite la nuit suivante (la date ne dépasse pas la dernière séance entièrement relue).
- Jamais de modification du registre, des consignes ou du classement brut : seulement `corrections-relecture.csv` et `relecture.json`.
- Une correction contestée par le porteur ou un lecteur se reprend de la même façon : **remplacer** la ligne de cet `uid` (à l'import, la dernière ligne d'un même `uid` l'emporte ; garder une seule ligne par `uid`).

## Titres du Journal officiel (depuis le 06/12/2026)

Décision du porteur du 06/12/2026 : la même exception au « F » couvre `docs/jalon3/titres-jo-relecture.csv`, le classement des textes du Journal officiel dont le titre porte un mot du registre (`docs/jalon3/titres-journal-officiel.md`).

1. **Ce qui est relu** : les titres « à relire » que donne l'API (`/api/journal-officiel/titres`, champ `a_relire`), c'est-à-dire ceux que la collecte a trouvés et qui ne figurent pas encore dans le fichier.
2. **Règle** : celle de l'étude (§ « Relecture ») et les limites de chaque fiche du registre. Classe `emploi`, `hors sujet` (avec la raison) ou `indécis` (avec la raison ; non publié).
3. **Publication** : une ligne par texte ajoutée au fichier (`id`, `date_publication`, `classe`, `raison`, `titre`), PR vers `main` fusionnée après les vérifications, puis `bash deploiement/deployer.sh`. La transformation de la nuit suivante applique le classement.
4. **Rapport** : rubrique « Relecture continue » de la revue de nuit, avec chaque titre relu (date, titre court, classe, raison, lien Légifrance).
5. **Garde-fous** : jamais de modification du registre ni du code ; une ligne existante ne se modifie que pour corriger une erreur signalée, en la remplaçant.
