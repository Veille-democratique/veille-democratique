import { describe, expect, it } from 'vitest'
import { vueSenat } from '#shared/utils/chambre'

describe('vueSenat (canonique et sitemap de la vue Sénat, 06/12/2026)', () => {
  it('retient les pages des listes de mots qui ont une vue Sénat', () => {
    for (const c of ['/debats', '/indicateurs/listes-de-mots/familles', '/indicateurs/listes-de-mots/familles/insecurite',
      '/indicateurs/listes-de-mots/expressions/ensauvagement', '/indicateurs/listes-de-mots/disqualifier-les-arbitres',
      '/indicateurs/listes-de-mots/hors-de-la-communaute-politique',
      '/indicateurs/listes-de-mots/cadres-de-la-guerre-et-de-l-exception']) expect(vueSenat(c), c).toBe(true)
  })
  it('écarte les autres pages', () => {
    for (const c of ['/', '/indicateurs/49-3', '/indicateurs/listes-de-mots/reception', '/indicateurs/listes-de-mots/registre',
      '/indicateurs/listes-de-mots/insecurite/extraits', '/debats/x']) expect(vueSenat(c), c).toBe(false)
  })
})
