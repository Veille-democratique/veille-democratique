// Configuration Nuxt de l'observatoire (cadrage 5 : rendu hybride ; docs/jalon1/maquette.md).
import { cpSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { SCRIPT_THEME } from './shared/utils/scripts'

const DJANGO = process.env.NUXT_DJANGO_URL ?? 'http://127.0.0.1:8000'

const RESVG = fileURLToPath(new URL('./node_modules/@resvg/resvg-wasm/index_bg.wasm', import.meta.url))
const MOTEUR = fileURLToPath(new URL('./.moteur-apercu', import.meta.url))

export default defineNuxtConfig({
  hooks: {
    'nitro:config': () => {
      mkdirSync(MOTEUR, { recursive: true })
      cpSync(RESVG, `${MOTEUR}/index_bg.wasm`)
    },
  },
  compatibilityDate: '2025-07-15',
  devtools: { enabled: process.env.NODE_ENV === 'development' },
  css: ['~/assets/css/main.css'],
  app: {
    head: {
      htmlAttrs: { lang: 'fr' },
      titleTemplate: '%s · Veille démocratique (non officiel)',  // NOM_SITE (shared/utils/identite.ts)
      // Thème choisi par le visiteur, appliqué avant l'affichage (évite un flash du mauvais thème).
      // Script en ligne autorisé nommément par la Content-Security-Policy (server/utils/csp.ts).
      script: [{ innerHTML: SCRIPT_THEME }],
      // Favicon : logo du porteur en couleurs, drapeau gris uni sans bandes (décision du porteur du 07/11/2026 ;
      // exception à la charte monochrome, réservée aux icônes ; jamais de bleu-blanc-rouge)
      link: [
        { rel: 'icon', href: '/favicon.ico', sizes: '16x16 32x32 48x48' },
        { rel: 'icon', type: 'image/png', href: '/favicon-32.png', sizes: '32x32' },
        { rel: 'icon', type: 'image/png', href: '/icone-192.png', sizes: '192x192' },
        { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' },
        { rel: 'manifest', href: '/site.webmanifest' },
        // Découvert par les lecteurs de flux à partir de n'importe quelle page
        { rel: 'alternate', type: 'application/atom+xml', title: 'Veille démocratique : nouveaux événements', href: '/fil.xml' },
      ],
      meta: [
        { name: 'description', content: "Données publiques et sourcées sur les décisions de l'Assemblée nationale et du Conseil constitutionnel. Site citoyen non officiel." },
      ],
    },
  },
  runtimeConfig: {
    public: {
      // Adresse publique du site (NUXT_PUBLIC_SITE_URL en production ; nom de domaine à choisir)
      siteUrl: 'http://localhost:3000',
    },
  },
  // Cache des pages (swr ci-dessous) borné en mémoire. Sans limite, chaque adresse distincte (paramètres de filtre
  // compris) restait une heure en mémoire : un robot parcourant les combinaisons de filtres (GPTBot, 55 000 requêtes
  // le 24/11/2026) faisait croître Node.js jusqu'à l'arrêt du service (32 arrêts du 22 au 25/11/2026). Les pages les
  // moins récemment demandées sortent du cache au-delà de 1 000 pages ou de 32 Mo (texte JSON mesuré).
  nitro: {
    // Moteur de rendu des images d'aperçu (server/utils/imageApercu.ts), embarqué dans le serveur ; copié hors de
    // node_modules, où Nitro ne sait pas lire un fichier brut (crochet ci-dessous)
    serverAssets: [{ baseName: 'resvg', dir: MOTEUR }],
    storage: {
      cache: { driver: 'lru-cache', max: 1000, maxSize: 32 * 1024 * 1024 },
    },
  },
  routeRules: {
    // L'API Django est servie sous /api (même origine) : proxy en développement et en production.
    '/api/**': { proxy: `${DJANGO}/api/**` },
    // Cache des pages en production seulement : en développement, il servait des pages périmées
    // (par exemple calculées pendant une erreur de l'API) jusqu'à une heure.
    ...(process.env.NODE_ENV === 'production'
      ? {
          '/methodologie': { swr: 86400 },
          '/indicateurs/**': { swr: 3600 },
          // Recalculés à chaque requête (8 appels à l'API pour le plan du site) : une heure de cache, vidé par le
          // redémarrage de nuit (audit du 13/12/2026, P4)
          '/sitemap.xml': { swr: 3600 },
          '/llms.txt': { swr: 3600 },
          '/fil.xml': { swr: 3600 },
          // Formulaire : menu des listes et état « ouvert / fermé » toujours à jour (revue n° 23, F1)
          '/indicateurs/listes-de-mots/proposer': { cache: false },
        }
      : {}),
  },
})
