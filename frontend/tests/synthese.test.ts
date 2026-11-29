import { describe, expect, it } from 'vitest'
import { constat, nomLegislature } from '../app/utils/synthese'

const carte = (valeurs: (number | null)[], incompletes = valeurs.map(() => false), unite: 'part' | 'nombre' = 'part') =>
  ({ periodes: ['13', '14', '15', '16', '17'].slice(0, valeurs.length), incompletes, unite, series: [{ nom: 's', valeurs }] })

describe('phrase de comparaison de la synthèse', () => {
  it('dernière période complète, plus basse et plus haute des précédentes', () => {
    expect(constat(carte([0.2, 0.15, 0.3, 0.1]), nomLegislature))
      .toBe('10 % pendant la 16e, contre 15 % pendant la 14e au plus bas et 30 % pendant la 15e au plus haut auparavant.')
  })
  it('période incomplète signalée à part, jamais comparée', () => {
    expect(constat(carte([0.2, 0.1, 0.05], [false, false, true]), nomLegislature))
      .toBe('10 % pendant la 14e, contre 20 % pendant la 13e ; 5 % pendant la 15e, période encore ouverte ou incomplète.')
  })
  it('valeurs absentes ignorées, série vide sans phrase', () => {
    expect(constat(carte([null, null, 4, 21], undefined, 'nombre'), nomLegislature)).toBe('21 pendant la 16e, contre 4 pendant la 15e.')
    expect(constat(carte([null, null]), nomLegislature)).toBe('')
  })
  it('valeurs égales', () => {
    expect(constat(carte([1, 1, 1], undefined, 'nombre'), nomLegislature)).toBe('1 pendant la 15e, contre 1 à chaque période précédente.')
  })
  it('aucun mot qui juge l’écart', () => {
    const t = constat(carte([0.1, 0.9, 0.2, 0.5]), nomLegislature)
    expect(t).not.toMatch(/hausse|baisse|record|augment|recul|inquiét/)
  })
})
