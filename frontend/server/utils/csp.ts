// Content-Security-Policy calculée pour chaque page (étape 16 ; liste fermée depuis l'étape 19).
// Nuxt place des scripts en ligne dont le contenu change à chaque compilation (carte d'import, configuration) :
// une empreinte fixe dans Apache casserait le site. On calcule donc ici l'empreinte SHA-256 des scripts en ligne
// de la page envoyée, mais SEULEMENT de ceux que le site produit lui-même (liste ci-dessous) : un script injecté
// par une donnée affichée ne serait pas autorisé, et serait signalé dans le journal (revue du 04/11/2026, I3).
import { createHash } from 'node:crypto'
import { SCRIPT_THEME } from '#shared/utils/scripts'

const NON_EXECUTABLES = /type=["'](application\/(ld\+)?json)["']/i

// Scripts en ligne attendus : (attributs, contenu) → autorisé ?
const ATTENDUS: ((attributs: string, contenu: string) => boolean)[] = [
  // Carte d'import de Nuxt (point d'entrée du site, nom haché à chaque compilation)
  (a, c) => /type=["']importmap["']/i.test(a) && /^\{"imports":\{("#entry":"\/_nuxt\/[\w.-]+\.js")?\}\}$/.test(c),
  // Thème (nuxt.config.ts)
  (a, c) => a.trim() === '' && c === SCRIPT_THEME,
  // Configuration publique de Nuxt (runtimeConfig.public et app), sans balise
  (a, c) => a.trim() === '' && /^window\.__NUXT__=\{\};window\.__NUXT__\.config=\{[^<>]*\}$/.test(c),
]

export function empreintesScripts(html: string, signaler: (message: string) => void = () => {}): string[] {
  const empreintes = new Set<string>()
  for (const m of html.matchAll(/<script(?<attributs>[^>]*)>(?<contenu>[\s\S]*?)<\/script>/gi)) {
    const { attributs = '', contenu = '' } = m.groups ?? {}
    if (/\ssrc=/i.test(attributs) || NON_EXECUTABLES.test(attributs) || !contenu) continue
    if (!ATTENDUS.some(attendu => attendu(attributs, contenu))) {
      signaler(`CSP : script en ligne inattendu, non autorisé : <script${attributs}>${contenu.slice(0, 120)}`)
      continue
    }
    empreintes.add(`'sha256-${createHash('sha256').update(contenu, 'utf8').digest('base64')}'`)
  }
  return [...empreintes]
}

export function politique(html: string, signaler?: (message: string) => void): string {
  return [
    "default-src 'self'",
    `script-src 'self' ${empreintesScripts(html, signaler).join(' ')}`.trim(),
    // Styles en ligne nécessaires : couleurs des groupes (attributs style) et graphiques SVG d'ECharts
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join('; ')
}
