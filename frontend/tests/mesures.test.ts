import { describe, expect, it } from 'vitest'
import { ETAGES, LIBELLE_SENS, MESURES, etageDe, mesureDe } from '#shared/utils/mesures'
import { INDICATEURS } from '#shared/utils/indicateurs'
import { ecartsCuisine, ecartsTypo } from '#shared/utils/cuisineInterne'

const textes = [
  ...Object.values(LIBELLE_SENS),
  ...MESURES.flatMap(m => [m.mesure, m.neMesurePas, ...m.variations, m.regle ?? '', m.bilan ?? '', m.repere ?? '']),
  ...ETAGES.flatMap(e => [e.titre, e.texte]),
]

describe('mesure et limites des indicateurs (refonte du 04/12/2026)', () => {
  it('un texte par indicateur, sur un indicateur qui a sa page', () => {
    const codes = MESURES.map(m => m.code)
    expect(new Set(codes).size).toBe(codes.length)
    for (const c of codes) expect(INDICATEURS.find(i => i.code === c)?.page, c).toBeTruthy()
  })
  it('chaque indicateur dans un étage et un seul ; les règles sans série (registre en préparation)', () => {
    const codes = ETAGES.flatMap(e => e.codes)
    expect(new Set(codes).size).toBe(codes.length)
    expect([...codes].sort()).toEqual(MESURES.map(m => m.code).sort())
    expect(ETAGES.map(e => e.code)).toEqual(['regles', 'usage', 'contre-pouvoirs', 'paroles'])
    expect(ETAGES[0]!.codes).toEqual([])
    expect(etageDe('G1')?.code).toBe('usage')
    expect(mesureDe('C2')?.sens).toBe('ambigu')
    expect(MESURES.filter(m => m.bilan).map(m => m.code)).toEqual(['C2', 'C3', 'C4', 'G5'])
    expect(MESURES.filter(m => m.repere).map(m => m.code)).toEqual(['G1', 'G2', 'G7', 'G8'])
  })
  it('les trois rubriques remplies pour chaque série', () => {
    for (const m of MESURES) {
      expect(m.mesure.length, m.code).toBeGreaterThan(20)
      expect(m.neMesurePas.length, m.code).toBeGreaterThan(20)
      expect(m.variations.length, m.code).toBeGreaterThan(0)
    }
  })
  it('liste de contrôle : ni prédiction, ni hypothèse, ni conclusion, ni adjectif sans repère', () => {
    for (const t of textes) {
      expect(t, t).not.toMatch(/prédiction|hypoth|glissement|autoritari|inquiét|record|alarm/i)
      expect(t, t).not.toMatch(/\b(rares?|stables?|faibles?|forte?s?|massi(f|ve)s?)\b/i)
    }
  })
  it('typographie française et pas de cuisine interne', () => {
    for (const t of textes) {
      expect(ecartsTypo(t), t).toEqual([])
      expect(t, t).not.toMatch(/ [:;?!]/)
      expect(ecartsCuisine(t), t).toEqual([])
    }
  })
})
