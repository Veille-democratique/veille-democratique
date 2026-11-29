import { describe, expect, it } from 'vitest'
import { HORS_CHAMP, PREDICTIONS, SIGNES, predictionDe } from '#shared/utils/predictions'
import { INDICATEURS } from '#shared/utils/indicateurs'
import { ecartsCuisine, ecartsTypo } from '#shared/utils/cuisineInterne'

const textes = [
  ...SIGNES.flatMap(s => [s.titre, s.question, s.origine, ...s.nonMesure.flatMap(n => [n.texte, n.etat])]),
  ...PREDICTIONS.flatMap(p => [p.siGlissement, p.sinon, ...p.confondants]),
  ...HORS_CHAMP,
]

describe('prédictions de la synthèse', () => {
  it('une prédiction par indicateur, sur un indicateur qui a sa page', () => {
    const codes = PREDICTIONS.map(p => p.code)
    expect(new Set(codes).size).toBe(codes.length)
    for (const c of codes) expect(INDICATEURS.find(i => i.code === c)?.page, c).toBeTruthy()
  })
  it('cinq signes, chacun rattaché à au moins un indicateur ou à une piste', () => {
    expect(SIGNES.map(s => s.code)).toEqual(['S1', 'S2', 'S3', 'S4', 'S5'])
    for (const s of SIGNES) expect(PREDICTIONS.some(p => p.signe === s.code) || s.nonMesure.length > 0, s.code).toBe(true)
  })
  it('prédictions en sens, jamais en chiffres', () => {
    for (const p of PREDICTIONS) expect(`${p.siGlissement} ${p.sinon}`, p.code).not.toMatch(/\d+\s?%|\bseuil\b/)
  })
  it('typographie française et pas de cuisine interne', () => {
    for (const t of textes) {
      expect(ecartsTypo(t), t).toEqual([])
      expect(t, t).not.toMatch(/ [:;?!]/)
      expect(ecartsCuisine(t), t).toEqual([])
    }
  })
  it('recherche par code', () => {
    expect(predictionDe('C2')?.signe).toBe('S1')
    expect(predictionDe('G3')).toBeUndefined()
  })
})
