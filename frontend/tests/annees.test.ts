import { describe, expect, it } from 'vitest'
import { clesAnnees, libelleAnnee } from '../app/utils/annees'

describe('vue par année, toutes législatures', () => {
  it('trie par législature puis par année et filtre les législatures', () => {
    expect(clesAnnees(['16/2022-2023', '15/2021-2022', '16/2021-2022', '15/2017-2018', '14/2016-2017', '16'], [15, 16]))
      .toEqual(['15/2017-2018', '15/2021-2022', '16/2021-2022', '16/2022-2023'])
  })
  it("précise la législature d'une année partagée", () => {
    const c = ['15/2021-2022', '16/2021-2022', '16/2022-2023']
    expect(c.map(x => libelleAnnee(x, c))).toEqual(['2021-2022 (15e)', '2021-2022 (16e)', '2022-2023'])
  })
})

describe('années des législatures', () => {
  it('couvre chaque année parlementaire, de la première à la dernière', async () => {
    const { anneesDesLegislatures } = await import('../app/utils/annees')
    const legs = [{ numero: 15, date_debut: '2017-06-21', date_fin: '2022-06-21' }, { numero: 17, date_debut: '2024-07-18', date_fin: null }]
    expect(anneesDesLegislatures(legs, [15, 17], '2026-12-04')).toEqual(['15/2016-2017', '15/2017-2018', '15/2018-2019',
      '15/2019-2020', '15/2020-2021', '15/2021-2022', '17/2023-2024', '17/2024-2025', '17/2025-2026', '17/2026-2027'])
  })
})
