import { expect, type Page } from '@playwright/test'

/** Erreurs de la console et exceptions de la page, relevées pendant tout le test. */
export function surveillerConsole(page: Page): string[] {
  const erreurs: string[] = []
  page.on('console', m => { if (m.type() === 'error') erreurs.push(m.text()) })
  page.on('pageerror', e => erreurs.push(String(e)))
  return erreurs
}

/** Attend que la page soit chargée et que les graphiques (rendus côté client) soient dessinés. */
export async function attendrePage(page: Page) {
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(300) // dernière mise à jour des graphiques (animations brèves)
}

/** Texte du contenu principal, espaces normalisés (graphiques SVG compris). */
export async function texteContenu(page: Page): Promise<string> {
  const t = await page.locator('main').evaluate(n => n.textContent ?? '')
  return t.replace(/\s+/g, ' ').trim()
}

/** Ouvre le menu sur téléphone (menu burger), puis clique sur l'entrée. */
export async function cliquerMenu(page: Page, libelle: string) {
  const burger = page.getByRole('button', { name: 'Ouvrir le menu' })
  if (await burger.isVisible()) await burger.click()
  await page.getByRole('navigation', { name: 'Navigation principale' }).getByRole('link', { name: libelle, exact: true }).click()
}

export async function pasDeDebordement(page: Page) {
  const largeurs = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
  expect(largeurs[0], 'défilement horizontal de la page').toBeLessThanOrEqual(largeurs[1]!)
  // Graphiques : un tracé plus large que son cadre est coupé sans faire défiler la page (hémicycle sur
  // téléphone, signalé par le porteur le 15/11/2026) ; on compare chaque tracé au cadre de son SVG
  const coupes = await page.evaluate(() => [...document.querySelectorAll('svg')].flatMap((svg) => {
    const cadre = svg.getBoundingClientRect()
    if (cadre.width === 0) return []
    return [...svg.querySelectorAll('path')].filter((t) => {
      const r = t.getBoundingClientRect()
      return r.width > 0 && (r.left < cadre.left - 2 || r.right > cadre.right + 2)
    }).map(() => svg.getAttribute('aria-label') ?? svg.closest('[aria-label]')?.getAttribute('aria-label') ?? 'svg')
  }))
  expect([...new Set(coupes)], 'tracé de graphique coupé sur les côtés').toEqual([])
}
