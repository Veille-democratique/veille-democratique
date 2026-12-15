import { defineConfig, devices } from '@playwright/test'

// Tests de parcours (phase E6, demande du porteur du 02/11/2026) : ils rejouent des parcours de visiteur sur un site
// déjà lancé (par défaut, la compilation de production locale : `PORT=3001 node .output/server/index.mjs`, avec
// l'API locale). Adresse : E2E_URL. Lancement : `npx playwright test` (voir e2e/README.md).
// Jamais contre le site en ligne : la suite envoie plus de 600 requêtes par minute, et fail2ban (règle
// observatoire-debit) bannit alors l'adresse du poste pour 10 minutes, sur tous les sites du VPS (15/11/2026)
const adresse = process.env.E2E_URL ?? 'http://127.0.0.1:3001'
if (!/^https?:\/\/(127\.0\.0\.1|localhost)(:|\/|$)/.test(adresse)) {
  throw new Error(`Tests de parcours : adresse locale seulement (${adresse} refusée, voir e2e/README.md)`)
}

export default defineConfig({
  testDir: './e2e',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  // Une nouvelle tentative : juste après son démarrage, le site répond lentement aux premières pages (calculs
  // faits à la première requête, audit du 13/12/2026, A4) ; deux parcours du menu l'ont montré le 14/12/2026
  retries: 1,
  reporter: [['list']],
  use: {
    baseURL: adresse,
    locale: 'fr-FR',
    // aucune ressource externe : le site sert tout lui-même (charte, § 2)
    serviceWorkers: 'block',
    // Trace complète (captures, réseau, DOM) de chaque essai en échec, même réussi au second essai : diagnostic des
    // parcours instables (menu « Débats », revue de nuit n° 39) ; fichiers dans test-results/, hors Git
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'ordinateur', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 900 } } },
    { name: 'telephone', use: { ...devices['Pixel 7'], viewport: { width: 375, height: 800 } } },
  ],
})
