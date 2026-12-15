# Tests de parcours (phase E6)

Ils rejouent des parcours de visiteur dans un vrai navigateur (Chromium, Playwright 1.66.0) et vérifient le résultat
à chaque étape. Ils complètent les tests unitaires (`npm test`), qui ne voient pas les bugs de navigation.

## Lancer

**En une commande** (14/12/2026, lancé chaque nuit par la revue de nuit, sur le poste) : `bash frontend/e2e/lancer-parcours.sh`. Il compile le site, démarre l'API locale si elle ne répond pas, démarre le site sur le port 3001, joue `parcours.spec.ts` et `jalon4.spec.ts`, puis arrête ce qu'il a démarré.

À la main :

1. API locale (`backend`, port 8000) avec des données calculées.
2. Site compilé :
   ```bash
   npm run build && PORT=3001 HOST=127.0.0.1 node .output/server/index.mjs
   ```
3. Une fois, et après chaque mise à jour de `@playwright/test` (sinon tous les parcours échouent, navigateur introuvable : revue de nuit n° 39) : `npx playwright install chromium`. Puis :
   ```bash
   npm run test:parcours          # ou E2E_URL=http://127.0.0.1:3000 npm run test:parcours
   ```

**Jamais contre le site en ligne** : la suite dépasse 600 requêtes par minute, et fail2ban bannit alors l'adresse du poste pour 10 minutes, sur tous les sites du VPS. C'est arrivé le 15/11/2026, et la configuration refuse désormais toute adresse qui n'est pas locale.

Chaque test tourne deux fois : sur ordinateur (1 280 px) et sur téléphone (375 px).

**Parcours en échec, même réussi au second essai** : sa trace est gardée dans `test-results/<parcours>/trace.zip` (captures, réseau, contenu de la page à chaque étape). La lire avec `npx playwright show-trace <fichier>`.

## Ce qui est vérifié

- **Arrivée par le menu**, depuis une page d'indicateur : même contenu qu'au chargement direct. Ce test généralise le bug de la légende parasite du 02/11/2026. Il vérifie aussi l'absence d'erreur dans la console et de défilement horizontal.
- **Drill-down** (49.3, motions, Conseil constitutionnel) : mêmes données qu'au rechargement (bug des clés `useFetch` du 02/11/2026), puis retour arrière. Le drill-down de C5 est suivi jusqu'à la liste d'une année.
- **Années des législatures** sous les barres (bug du 02/11/2026).
- **Thème** gardé d'une page à l'autre et au rechargement.
- **Glossaire** : un terme souligné mène à sa définition.
- **Retour arrière** : position de lecture rétablie.
- **Pages générales et pages du jalon 2** : réponse 200, titre, ni erreur ni débordement.
- **Fenêtre rétrécie puis élargie** : jamais de débordement.

## Contrôle « pas de cuisine interne » (jalon 4)

`npx playwright test e2e/cuisine-interne.spec.ts --project=ordinateur` lit le HTML de toutes les adresses du sitemap (sans navigateur) et cherche les mots de la fabrication du site (« porteur », « l'agent », « jalon », « cadrage », « décision du » suivi d'une date) et les anciens codes d'indicateurs (règles : `shared/utils/cuisineInterne.ts`). Rapport par page : `test-results/cuisine-interne.md`. Il échoue tant que les lots 2 à 6 du jalon 4 ne sont pas faits ; point de départ le 22/11/2026 : 787 écarts sur 147 pages (228 lues).

## Règle

Tout bug trouvé en naviguant devient un scénario ici, pour qu'il ne revienne pas. Lancer ces tests avant chaque PR qui touche l'interface.

Bugs trouvés par ces tests le 15/11/2026 :
- l'en-tête débordait entre 1 201 et 1 360 px depuis l'entrée « Droits et libertés » du menu ;
- trois grilles en `1fr` s'élargissaient au lieu de laisser défiler les tableaux quand on rétrécissait la fenêtre.

## Reste à faire

- Captures de référence (clair et sombre, 375 et 1 280 px).
- Exécution en CI : reportée par le porteur le 14/12/2026 (elle ralentirait chaque fusion). Elle demanderait un jeu de données (export des faits, des listes et du dernier lot, environ 20 Mo compressés, en release privée) et un travail dans `ci.yml`, que seul le porteur peut ajouter (le jeton de l'agent n'a pas le droit `workflow`).
