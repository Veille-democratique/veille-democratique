import { describe, expect, it } from 'vitest'
import { nombreFr } from '../app/utils/format'

describe('nombreFr', () => {
  it('formate les milliers à la française', () => {
    expect(nombreFr(17981).replace(/\s/g, ' ')).toBe('17 981')
  })
})

describe('niveauValide', async () => {
  // LEGISLATURES est importé par le composable ; on le teste via une copie locale de la règle.
  const { niveauValide } = await import('../app/composables/useObservatoire')
  it('accepte les niveaux connus', () => {
    expect(niveauValide([], 2)).toBe(true)
    expect(niveauValide(['17'], 2)).toBe(true)
    expect(niveauValide(['16', '2022-2023'], 2)).toBe(true)
  })
  it('refuse les niveaux inconnus ou trop profonds', () => {
    expect(niveauValide(['99'], 2)).toBe(false)
    expect(niveauValide(['17', '</script>'], 2)).toBe(false)
    expect(niveauValide(['17', '2024-2026'], 2)).toBe(false)
    expect(niveauValide(['17', '2024-2025'], 1)).toBe(false)
  })
})

describe('dateFr, pl et palette', async () => {
  const { dateFr, pl, couleursDonnees } = await import('../app/composables/useObservatoire')
  it('écrit « 1er » et ne décale pas les dates seules', () => {
    expect(dateFr('2026-11-01')).toBe('1er novembre 2026')
    expect(dateFr('2024-12-02')).toBe('2 décembre 2024')
    expect(dateFr('2021-03-31')).toBe('31 mars 2021')
  })
  it('affiche les horodatages à l\'heure de Paris', () => {
    expect(dateFr('2026-10-31T23:30:00Z')).toBe('1er novembre 2026')
  })
  it('donne l\'heure de Paris pour distinguer deux collectes du même jour', async () => {
    const { dateHeureFr } = await import('../app/composables/useObservatoire')
    expect(dateHeureFr('2026-11-01T20:17:12Z')).toBe('1er novembre 2026 à 21\u00a0h\u00a017')
    expect(dateHeureFr('2026-07-01T07:05:00Z')).toBe('1er juillet 2026 à 9\u00a0h\u00a005')
  })
  it('accorde en nombre (0 et 1 au singulier)', () => {
    expect(pl(0, 'motion')).toBe('motion')
    expect(pl(1, 'adoptée')).toBe('adoptée')
    expect(pl(24, 'motion')).toBe('motions')
  })
  it('fournit une palette par thème', () => {
    expect(couleursDonnees('sombre').principale).not.toBe(couleursDonnees('clair').principale)
    expect(couleursDonnees(null)).toEqual(couleursDonnees('clair'))
  })
})

describe('glossaire', async () => {
  const { GLOSSAIRE, termeParSlug } = await import('../shared/utils/glossaire')
  it('a 21 termes aux identifiants uniques', () => {
    expect(GLOSSAIRE).toHaveLength(21)
    expect(new Set(GLOSSAIRE.map(t => t.slug)).size).toBe(21)
  })
  it('ne renvoie (« voir aussi ») que vers des termes existants, avec au moins une référence', () => {
    for (const t of GLOSSAIRE) {
      expect(t.references.length).toBeGreaterThan(0)
      for (const s of t.voirAussi) expect(termeParSlug(s), `${t.slug} → ${s}`).toBeDefined()
    }
  })
})

describe('Content-Security-Policy', async () => {
  const { empreintesScripts, politique } = await import('../server/utils/csp')
  const { SCRIPT_THEME, jsonLd } = await import('../shared/utils/scripts')
  const config = 'window.__NUXT__={};window.__NUXT__.config={public:{siteUrl:"https://exemple.org"},app:{baseURL:"/"}}'
  const html = `<html><script type="importmap">{"imports":{"#entry":"/_nuxt/BAlxwCYF.js"}}</script>
    <script>${SCRIPT_THEME}</script><script>${config}</script>
    <script src="/_nuxt/x.js"></script><script type="application/json">{"d":1}</script>
    <script type="application/ld+json">{"@type":"Dataset"}</script></html>`
  it('empreinte les trois scripts en ligne du site (carte d\'import, thème, configuration)', () => {
    expect(empreintesScripts(html)).toHaveLength(3)
  })
  it('refuse et signale un script en ligne inattendu (injection)', () => {
    const signalements: string[] = []
    const injecte = html.replace('</html>', '<script>alert(document.domain)</script></html>')
    expect(empreintesScripts(injecte, m => signalements.push(m))).toHaveLength(3)
    expect(signalements).toHaveLength(1)
    expect(signalements[0]).toContain('alert(document.domain)')
    // configuration de Nuxt détournée (balise fermée puis rouverte) : refusée aussi
    expect(empreintesScripts(`<script>window.__NUXT__={};window.__NUXT__.config={a:"</script><script>x"}</script>`)).toHaveLength(0)
  })
  it('n\'autorise ni unsafe-inline pour les scripts, ni les cadres', () => {
    const p = politique(html)
    expect(p).toMatch(/script-src 'self'( 'sha256-[^']+'){3};/)
    expect(p).not.toMatch(/script-src[^;]*unsafe-inline/)
    expect(p).toContain("frame-ancestors 'none'")
  })
  it('échappe « < » dans le JSON-LD', () => {
    expect(jsonLd({ t: '</script><script>alert(1)</script>' })).not.toContain('<')
    expect(JSON.parse(jsonLd({ t: '<b>' }))).toEqual({ t: '<b>' })
  })
})

describe('dates des tableaux et de la composition', async () => {
  const { dateCourte, dateComposition } = await import('../app/composables/useObservatoire')
  const legs = [{ numero: 16, date_debut: '2022-06-22', date_fin: '2024-06-09' }, { numero: 17, date_debut: '2024-07-01', date_fin: null }]
  it('date courte au format de la charte', () => {
    expect(dateCourte('2024-12-04')).toBe('04/12/2024')
  })
  it('composition : premier élément du niveau, sinon fin du niveau', () => {
    expect(dateComposition('2024-12-02', 17, undefined, legs)).toBe('2024-12-02')
    expect(dateComposition(undefined, 17, '2023-2024', legs)).toBe('2024-09-30') // pas le 01/07/2024 (76 députés)
    expect(dateComposition(undefined, 16, undefined, legs)).toBe('2024-06-09')
    expect(dateComposition(undefined, undefined, undefined, legs)).toBeUndefined()
  })
})

describe('typographie française', async () => {
  const { typo } = await import('../app/composables/useObservatoire')
  const { GLOSSAIRE } = await import('../shared/utils/glossaire')
  const fs = await import('node:fs')
  const path = await import('node:path')
  const FAUTE = /[ \t\n]+[:;!?](?=\s|$)/
  it('espace insécable avant : ; ! ? dans les textes de l’API', () => {
    expect(typo('Unité de compte : l’engagement ; voir ?')).toBe('Unité de compte\u00a0: l’engagement\u00a0; voir\u00a0?')
    expect(typo('https://x.fr/a?b=1 : ok')).toBe('https://x.fr/a?b=1\u00a0: ok')
  })
  it('aucune espace ordinaire avant : ; ! ? dans le glossaire', () => {
    for (const t of GLOSSAIRE) for (const v of Object.values(t).flat()) if (typeof v === 'string') expect(v, `${t.slug}`).not.toMatch(FAUTE)
  })
  it('aucune espace ordinaire avant : ; ! ? dans le texte des gabarits', () => {
    const fichiers = (d: string): string[] => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? fichiers(path.join(d, e.name)) : e.name.endsWith('.vue') ? [path.join(d, e.name)] : [])
    for (const f of fichiers('app')) {
      const m = /<template>([\s\S]*)<\/template>/.exec(fs.readFileSync(f, 'utf8'))
      if (!m) continue
      const texte = m[1]!.split(/(<!--[\s\S]*?-->|<[^>]*>|\{\{[\s\S]*?\}\})/).filter((_, i) => i % 2 === 0).join('')
      expect(texte, f).not.toMatch(FAUTE)
    }
  })
})

describe('titre complet des lois (listes du jalon 2)', async () => {
  const { titreLoi } = await import('../app/composables/useObservatoire')
  it('complète l’objet seul ; garde « projet de loi » après un tiret', () => {
    expect(titreLoi({ titre: 'pour la confiance dans la vie politique', numero: '2017-1338', nature: 'organique', date: '2017-09-15' }))
      .toBe('Loi organique n° 2017-1338 du 15 septembre 2017 pour la confiance dans la vie politique')
    expect(titreLoi({ titre: 'projet de loi relatif au règlement de l\'indemnisation des rapatriés', numero: '87-549', date: '1987-07-16' }))
      .toBe('Loi n° 87-549 du 16 juillet 1987 — projet de loi relatif au règlement de l\'indemnisation des rapatriés')
    expect(titreLoi({ titre: 'LOI n° 2017-1339 du 15 septembre 2017', numero: '2017-1339', date: '2017-09-15' })).toBe('LOI n° 2017-1339 du 15 septembre 2017')
  })
})
