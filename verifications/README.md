# Vérifications internes de véracité

Outils **internes** (rien n'est affiché sur le site), lancés à chaque revue de nuit, en complément de la revue de
code (décision du porteur du 07/11/2026).

```bash
python3 verifications/verifier_externe.py            # production ; --site http://localhost:3000 en local ; --json
```

Compare les indicateurs publiés (API de production) à des sources externes indépendantes : Wikipédia (liste des
usages du 49.3 : engagements et motions provoquées) et les fiches statistiques de session de l'Assemblée
nationale (engagements et motions de censure déposées, cumul de la législature à la date de publication de la
fiche). Nécessite `pdftotext` (paquet `poppler-utils`).

Une source externe n'est pas une source primaire : un **écart** est à analyser (définition différente, erreur
chez nous ou chez la source), puis, une fois compris, ajouté à `EXPLIQUES` avec son explication. Code de sortie :
0 si tout concorde ou est expliqué, 1 s'il reste un écart non expliqué, 2 si une source n'a pas pu être lue.

**Constats du 07/11/2026** : 12 comparaisons, 10 concordantes, 2 écarts expliqués (Wikipédia ne liste qu'une des
deux motions du 29/02/2020, et une seule des deux du 02/12/2024, la seconde n'ayant pas été votée). La fiche de
l'AN compte les motions **déposées** ; sa date d'arrêt est sa date de publication, et non la date « travaux
achevés le … » de son texte, qui ne concerne que les commissions.

Pistes : décisions du Conseil constitutionnel (bilans statistiques du Conseil, réponse ministérielle de 2019
pour l'historique) ; lois promulguées (Légifrance, vie-publique.fr).
