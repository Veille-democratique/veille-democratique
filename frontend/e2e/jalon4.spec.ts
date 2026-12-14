import { expect, test } from '@playwright/test'
import { INDICATEURS, MENU } from '../shared/utils/indicateurs'

// Critères vérifiables du jalon 4 (docs/jalon4/etude-et-plan.md, § 4) : menu de 6 entrées au plus (5 au jalon 4,
// « Synthèse » ajoutée le 29/11/2026, critère relevé par le porteur le 14/12/2026), sans code ;
// sur chaque page d'indicateur, à 375 px, la réponse (et son premier chiffre) visible sans faire défiler.

test('menu principal : 6 entrées au plus, sans code d\'indicateur', async ({ page }) => {
  await page.goto('/')
  const liens = page.locator('header nav a')
  const textes = (await liens.allTextContents()).map(t => t.trim()).filter(Boolean)
  expect(MENU.length).toBeLessThanOrEqual(6)
  for (const m of MENU) expect(textes).toContain(m.libelle)
  for (const t of textes) expect(t).not.toMatch(/\b[GCDILH]\d\b/)
})

test.describe('à 375 px, la réponse est visible sans faire défiler', () => {
  test.use({ viewport: { width: 375, height: 667 } })
  const pages = INDICATEURS.filter(i => i.page).map(i => i.page!)
  for (const chemin of pages) {
    test(chemin, async ({ page }) => {
      await page.goto(chemin)
      const reponse = page.locator('.reponse').first()
      await expect(reponse).toBeVisible()
      const cible = (await page.locator('.reponse strong').count()) ? page.locator('.reponse strong').first() : reponse
      const boite = await cible.boundingBox()
      expect(boite, 'position du chiffre').not.toBeNull()
      expect(boite!.y + Math.min(boite!.height, 30)).toBeLessThanOrEqual(667)
    })
  }
})
