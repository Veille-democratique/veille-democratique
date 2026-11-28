import { readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { PAGES_FIXES } from '../server/utils/site'

// Pages sans paramètre absentes de PAGES_FIXES, et pourquoi (le sitemap ajoute les deux premières lui-même)
const HORS_LISTE = new Set([
  '/glossaire', // sitemap : avec ses entrées
  '/methode/listes-de-mots', // sitemap : avec les pages de méthode
  '/indicateurs/listes-de-mots', // redirection vers /debats
  '/indicateurs/listes-de-mots/reception/extraits', // n'a de sens qu'avec ses paramètres
])

function pagesFixes(dossier: string, prefixe = ''): string[] {
  return readdirSync(dossier, { withFileTypes: true }).flatMap((f) => {
    if (f.name.includes('[')) return []
    if (f.isDirectory()) return pagesFixes(`${dossier}/${f.name}`, `${prefixe}/${f.name}`)
    if (!f.name.endsWith('.vue')) return []
    return [f.name === 'index.vue' ? prefixe || '/' : `${prefixe}/${f.name.slice(0, -4)}`]
  })
}

describe('PAGES_FIXES (sitemap, llms.txt)', () => {
  it('contient toute page sans paramètre (oubli de la page « Cadres de la guerre », 28/11/2026)', () => {
    const pages = pagesFixes(fileURLToPath(new URL('../app/pages', import.meta.url)))
    const connues = new Set(PAGES_FIXES.map(p => p.chemin))
    expect(pages.filter(p => !connues.has(p) && !HORS_LISTE.has(p))).toEqual([])
  })
})
