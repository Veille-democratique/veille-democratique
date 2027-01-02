import { expect, test } from '@playwright/test'
import { attendrePage, cliquerMenu, pasDeDebordement, surveillerConsole, texteContenu } from './outils'

// Entrées du menu principal et adresse attendue
const MENU: [string, string][] = [
  ['Gouvernement et Parlement', '/gouvernement-et-parlement'],
  ['Conseil constitutionnel', '/conseil-constitutionnel'],
  ['Débats', '/debats'],
  ['Regards extérieurs', '/regards-exterieurs'],
  ['Comprendre', '/comprendre'],
]

// Bug du 02/11/2026 (légende parasite sur l'hémicycle en arrivant par le menu) généralisé : une page atteinte par
// le menu, après une page d'indicateur, doit afficher exactement ce qu'affiche son chargement direct.
for (const [libelle, chemin] of MENU) {
  test(`menu « ${libelle} » : même contenu qu'au chargement direct, sans erreur ni débordement`, async ({ page }) => {
    const erreurs = surveillerConsole(page)
    await page.goto('/indicateurs/conseil-constitutionnel') // charge les composants des graphiques (légende…)
    await attendrePage(page)
    await cliquerMenu(page, libelle)
    await expect(page).toHaveURL(chemin)
    // L'adresse change avant le contenu : attendre le titre de la nouvelle page, sinon le texte lu est parfois
    // celui de l'ancienne (parcours « Débats » instable, revues de nuit n° 47 et 49)
    await expect(page.getByRole('main').getByRole('heading', { level: 1, name: libelle, exact: true })).toBeVisible()
    await attendrePage(page)
    const parMenu = await texteContenu(page)
    await pasDeDebordement(page)
    await page.reload()
    await attendrePage(page)
    expect(parMenu).toBe(await texteContenu(page))
    expect(erreurs).toEqual([])
  })
}

// Bug du 02/11/2026 (clés useFetch fixes) : après un clic sur une législature, le niveau suivant affichait les données
// de toutes les législatures, et seulement en navigation dans le navigateur.
for (const [page_, lien] of [['/indicateurs/49-3', '17e'], ['/indicateurs/motions-de-censure', '17e'], ['/indicateurs/conseil-constitutionnel', '17e']] as const) {
  test(`drill-down ${page_} → ${lien} : mêmes données qu'au rechargement`, async ({ page }) => {
    const erreurs = surveillerConsole(page)
    await page.goto(page_)
    await attendrePage(page)
    // lien de la ligne de la législature (son texte peut porter les années : « 17e depuis 2024 »)
    await page.locator(`#donnees a[href$="/17"]`).first().click()
    await expect(page).toHaveURL(`${page_}/17`)
    await attendrePage(page)
    const parClic = await texteContenu(page)
    await page.reload()
    await attendrePage(page)
    expect(parClic).toBe(await texteContenu(page))
    // retour arrière : la page de départ est rendue de nouveau, à l'identique
    await page.goBack()
    await expect(page).toHaveURL(page_)
    expect(erreurs).toEqual([])
  })
}

// Bug du 02/11/2026 (dates des législatures disparues) : les années sous chaque législature sont affichées
test('années des législatures sous les barres (49.3)', async ({ page }) => {
  await page.goto('/indicateurs/49-3')
  await attendrePage(page)
  await expect(page.locator('main')).toContainText('2017')
  await expect(page.locator('main')).toContainText('depuis 2024')
})

// Jalon 2 : drill-down de C5, législature puis année (demande du porteur du 14/11/2026)
test('C5 : législature puis année, jusqu\'à la liste des décisions', async ({ page }) => {
  const erreurs = surveillerConsole(page)
  await page.goto('/indicateurs/conseil-constitutionnel/cavaliers')
  await attendrePage(page)
  await page.getByRole('link', { name: '16e', exact: true }).first().click()
  await expect(page).toHaveURL('/indicateurs/conseil-constitutionnel/cavaliers/16')
  await attendrePage(page)
  await page.locator('#donnees').getByRole('link', { name: '2023-2024', exact: true }).click()
  await expect(page).toHaveURL('/indicateurs/conseil-constitutionnel/cavaliers/16/2023-2024')
  await attendrePage(page)
  await expect(page.locator('main')).toContainText('2023-863 DC')
  await pasDeDebordement(page)
  expect(erreurs).toEqual([])
})

// Thème choisi gardé d'une page à l'autre (navigation dans le site et rechargement)
test('thème sombre conservé en naviguant', async ({ page }) => {
  await page.goto('/')
  await attendrePage(page)
  const html = page.locator('html')
  const avant = await html.getAttribute('data-theme')
  await page.locator('.bouton-theme').click()
  const choisi = await html.getAttribute('data-theme')
  expect(choisi).not.toBe(avant)
  await page.goto('/comprendre')
  await page.getByRole('main').getByRole('link', { name: 'Glossaire', exact: true }).click()
  await expect(html).toHaveAttribute('data-theme', choisi!)
  await page.reload()
  await expect(html).toHaveAttribute('data-theme', choisi!)
})

// Terme souligné → définition du glossaire
test('terme du glossaire : lien vers sa définition', async ({ page }) => {
  await page.goto('/indicateurs/49-3')
  await attendrePage(page)
  await page.locator('main a.terme', { hasText: 'motion de censure' }).first().click()
  await expect(page).toHaveURL('/glossaire/motion-de-censure')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Motion de censure/)
})

// Correctif du 04/11/2026 : « précédent » ramène à la position de lecture
test('retour arrière : position de lecture rétablie', async ({ page }) => {
  await page.goto('/indicateurs/49-3')
  await attendrePage(page)
  await page.evaluate(() => window.scrollTo(0, 600))
  await page.waitForTimeout(200)
  const avant = await page.evaluate(() => window.scrollY)
  // clic sans défilement : Playwright amènerait sinon le lien à l'écran, et la position de départ changerait
  await page.evaluate(() => (document.querySelector('main a.terme') as HTMLElement).click())
  await expect(page).toHaveURL(/\/glossaire\//)
  await attendrePage(page)
  await page.goBack()
  await attendrePage(page)
  // la position est appliquée une fois la page affichée et assez haute (graphiques rendus) : jusqu'à 3 s
  await expect.poll(async () => Math.abs((await page.evaluate(() => window.scrollY)) - avant), { timeout: 3000 }).toBeLessThan(40)
})

// Revue du 02/01/2027 : l'API répond 404, la page donnait une erreur 503
test('extraits de réception : liste inconnue, page introuvable', async ({ page }) => {
  const r = await page.goto('/indicateurs/listes-de-mots/reception/extraits?liste=inconnue&leg=17&reaction=applaudissements')
  expect(r?.status()).toBe(404)
  await expect(page.getByRole('heading', { level: 1, name: 'Page introuvable' })).toBeVisible()
})

// Pages générales et pages du jalon 2 : ni erreur, ni débordement à 375 px
const PAGES = [
  '/', '/donnees-personnelles', '/mentions-legales', '/credits', '/sources-et-corrections', '/donnees',
  '/methodologie/droits-et-libertes', '/indicateurs/droits-et-libertes/familles',
  '/indicateurs/droits-et-libertes/lois-jamais-examinees', '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable',
  '/indicateurs/droits-et-libertes/17', '/methode/h', '/methode/c5', '/glossaire/cavalier-legislatif',
  '/indicateurs/cedh', '/indicateurs/cedh?annee=2024',
]
for (const chemin of PAGES) {
  test(`page ${chemin} : sans erreur ni débordement`, async ({ page }) => {
    const erreurs = surveillerConsole(page)
    const r = await page.goto(chemin)
    expect(r?.status()).toBe(200)
    await attendrePage(page)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await pasDeDebordement(page)
    expect(erreurs).toEqual([])
  })
}

// Trouvé par ces tests le 15/11/2026 : en rétrécissant la fenêtre sans recharger, les grilles en « 1fr » gardaient la
// largeur des graphiques et des tableaux (page Droits et libertés : 580 px de large pour 440 px de fenêtre) ; et
// l'en-tête débordait entre 1 201 et 1 360 px depuis l'entrée « Droits et libertés » du menu.
test('fenêtre rétrécie puis élargie : jamais de débordement', async ({ page }, info) => {
  test.skip(info.project.name !== 'ordinateur', 'redimensionnement testé une fois')
  for (const chemin of ['/', '/indicateurs/droits-et-libertes', '/indicateurs/conseil-constitutionnel', '/methodologie/droits-et-libertes']) {
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto(chemin)
    await attendrePage(page)
    for (const largeur of [1360, 1240, 1150, 1024, 800, 440, 375, 1280]) {
      await page.setViewportSize({ width: largeur, height: 900 })
      await page.waitForTimeout(600) // redimensionnement des graphiques (autoresize)
      await pasDeDebordement(page)
    }
  }
})

// Chiffres clés (22/12/2026) : dix phrases, copie avec la source, image d'aperçu propre à une page d'indicateur
test('chiffres clés : dix phrases, copie et image d\'aperçu', async ({ page, context, request }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  const erreurs = surveillerConsole(page)
  await page.goto('/chiffres-cles')
  await attendrePage(page)
  await expect(page.locator('.chiffres > li')).toHaveCount(10)
  await page.locator('#ordonnances').getByRole('button').click()
  await expect(page.locator('#ordonnances [role=status]')).toHaveText('Copié')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('/indicateurs/ordonnances')
  await pasDeDebordement(page)
  await page.locator('#ordonnances').getByRole('link').click()
  await expect(page).toHaveURL('/indicateurs/ordonnances')
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', /\/apercu\/ordonnances\.png$/)
  const image = await request.get('/apercu/ordonnances.png')
  expect(image.headers()['content-type']).toBe('image/png')
  expect(erreurs).toEqual([])
})

// Copie citable sur Zenodo (23/12/2026) : le DOI d'une version pour citer, celui de toutes les versions en lien
test('Zenodo : citation, et lien au pied des seuls indicateurs déposés', async ({ page }) => {
  const toutes = 'a[href="https://doi.org/10.5281/zenodo.25573755"]'
  await page.goto('/citer')
  await attendrePage(page)
  await expect(page.locator('pre', { hasText: '@dataset' })).toContainText('10.5281/zenodo.25573756')
  await expect(page.locator(toutes)).toHaveCount(1)
  await pasDeDebordement(page)
  for (const [chemin, nombre] of [
    ['/indicateurs/ordonnances', 1], ['/indicateurs/conseil-constitutionnel', 1],
    ['/indicateurs/conseil-constitutionnel/cavaliers', 1],
    ['/indicateurs/droits-et-libertes/lois-jamais-examinees', 1],
    ['/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable', 1],
    ['/indicateurs/49-3', 0], ['/indicateurs/dissolutions', 0],
  ] as const) {
    await page.goto(chemin)
    await expect(page.locator(`.pied-indicateur ${toutes}`), chemin).toHaveCount(nombre)
  }
})

// Fichier de l'Assemblée figé (24/12/2026) : les pages qui reprennent un total donnent la date du fichier ; rien sinon
test('source figée : date du fichier sur l\'accueil, la rubrique, les thèmes et la synthèse', async ({ page, request }) => {
  const figees = await (await request.get('/api/sources-figees')).json() as { pages: Record<string, string> }[]
  const fige = figees.some(f => '49-3' in f.pages)
  for (const [chemin, texte] of [
    ['/', 'sauf ceux de l\'Assemblée sur'], ['/', 'Dernier recours au 49.3 (données au'], ['/', 'les faits plus récents manquent'],
    ['/gouvernement-et-parlement', 'sauf ceux de l\'Assemblée sur'], ['/themes', 'date des dernières données publiées par l\'Assemblée'],
    ['/synthese', 'dernières données publiées par l\'Assemblée le'],
  ] as const) {
    await page.goto(chemin)
    const contenu = (await page.locator('main').innerText()).replace(/\s+/g, ' ')
    expect(contenu.includes(texte), `${chemin} : ${texte}`).toBe(fige)
    await pasDeDebordement(page)
  }
})

// Premier écran de l'accueil (24/12/2026) : trois chiffres avant les explications, les mêmes que sur /chiffres-cles
test('accueil : trois chiffres clés avant les explications, et lien vers les dix', async ({ page }) => {
  await page.goto('/')
  await attendrePage(page)
  const cartes = page.locator('.trois a')
  await expect(cartes).toHaveCount(3)
  const nombres = await cartes.locator('strong').allInnerTexts()
  const bas = await cartes.nth(0).evaluate(e => e.getBoundingClientRect().bottom)
  expect(bas).toBeLessThan(page.viewportSize()!.height)
  await pasDeDebordement(page)
  await page.getByRole('link', { name: 'Les dix chiffres clés' }).click()
  await expect(page).toHaveURL(/\/chiffres-cles$/)
  await expect(page.locator('.chiffres li')).toHaveCount(10)
  const texte = (await page.locator('main').innerText()).replace(/\s+/g, ' ')
  for (const cle of ['cavaliers', 'ordonnances', 'lois-jamais-examinees']) await expect(page.locator(`#${cle}`)).toBeVisible()
  for (const n of [nombres[0]!, nombres[1]!]) expect(texte).toContain(n.replace(/\s+/g, ' ').replace(/ ?%$/, ''))
})
