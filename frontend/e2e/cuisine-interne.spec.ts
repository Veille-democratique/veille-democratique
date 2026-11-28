import { mkdirSync, writeFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { aUnFilAriane, ecartsCuisine, ecartsTypo, texteVisible, type Ecart } from '../shared/utils/cuisineInterne'

// Jalon 4, lot 1 : aucune page publique ne parle de sa fabrication ni n'affiche un code de travail ; depuis le
// 22/11/2026, aussi : guillemets protégés par des espaces insécables, fil d'Ariane sur toute page sauf l'accueil
// (docs/jalon4/etude-et-plan.md, § 2 et § 3.4). Lit le HTML rendu par le serveur de chaque adresse du sitemap
// (requêtes simples, sans navigateur). Rapport complet : test-results/cuisine-interne.md.
// Attendu en échec tant que les lots 2 à 6 ne sont pas faits : le nombre d'écarts mesure l'avancement.

test('aucune cuisine interne dans les pages publiques', async ({ request }, info) => {
  test.skip(info.project.name !== 'ordinateur', 'contrôle du HTML serveur : une seule fois')
  test.setTimeout(10 * 60_000)
  const sitemap = await (await request.get('/sitemap.xml')).text()
  const chemins = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]!).pathname)
  expect(chemins.length).toBeGreaterThan(20)

  const parPage = new Map<string, Ecart[]>()
  for (const chemin of chemins) {
    const r = await request.get(chemin)
    if (!r.ok()) { parPage.set(chemin, [{ regle: `réponse ${r.status()}`, extrait: '' }]); continue }
    const html = await r.text()
    const texte = texteVisible(html)
    const ecarts = [...ecartsCuisine(texte, chemin), ...ecartsTypo(texte)]
    if (chemin !== '/' && !aUnFilAriane(html)) ecarts.push({ regle: "fil d'Ariane absent", extrait: '' })
    if (ecarts.length) parPage.set(chemin, ecarts)
  }

  const total = [...parPage.values()].reduce((n, e) => n + e.length, 0)
  const parRegle = new Map<string, number>()
  for (const e of [...parPage.values()].flat()) parRegle.set(e.regle, (parRegle.get(e.regle) ?? 0) + 1)
  const lignes = [
    `# Cuisine interne : ${total} écart(s) sur ${parPage.size} page(s) / ${chemins.length}`, '',
    ...[...parRegle].map(([r, n]) => `- ${r} : ${n}`), '',
    ...[...parPage].flatMap(([c, e]) => [`## ${c} (${e.length})`, ...e.map(x => `- ${x.regle} : « ${x.extrait} »`), '']),
  ]
  mkdirSync('test-results', { recursive: true })
  writeFileSync('test-results/cuisine-interne.md', lignes.join('\n'))
  expect(total, `écarts : voir test-results/cuisine-interne.md (${[...parRegle].map(([r, n]) => `${r} ${n}`).join(', ')})`).toBe(0)
})
