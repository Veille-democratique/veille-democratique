import { describe, expect, it } from 'vitest'
import { FABRIQUES, chiffresCles, cleApercu, type Lus, type ValeurLue } from '#shared/utils/chiffresCles'

const v = (periode: string, ventilation: string, n: number, plus: Partial<ValeurLue> = {}): ValeurLue =>
  ({ periode, ventilation, valeur: String(n), numerateur: n, ...plus })
const ind = (...valeurs: ValeurLue[]) => ({ date_calcul: '2026-12-22T04:42:39Z', valeurs })
const LUS: Lus = {
  HI: ind(v('9', 'engagements', 39), v('16', 'engagements', 23), v('17', 'engagements', 11, { incomplet: true }),
    v('1', 'motions_alinea_2', 4), v('1', 'motions_alinea_3', 5), v('1', 'motions_adoptees', 1), v('17', 'motions_adoptees', 1), v('17', 'motions_alinea_3', 18)),
  I1: ind(v('16', 'total', 23), v('16', 'textes_distincts', 6), v('16', 'budgetaire', 21)),
  I3: ind(v('16', 'deferees', 29), v('16', 'censures', 19), v('16', 'lois_promulguees', 98)),
  PA: ind(v('16', 'acceleree', 69), v('16', 'lois', 90)),
  C5: ind(v('15', 'articles/total', 254), v('16', 'articles/total', 120), v('15', 'lois_avec/total', 30), v('16', 'lois_avec/total', 15), v('15', 'lois_deferees', 81), v('16', 'lois_deferees', 29)),
  C3a: ind(v('ensemble', 'lois', 804), v('ensemble', 'jamais', 484, { serie: 'decision_cite_loi' }), v('ensemble', 'jamais', 461, { serie: 'avec_lois_visees' })),
  OR: ind(v('2021', 'ordonnances', 90), v('2021', 'ratifiees_3_ans', 26), v('2024', 'ordonnances', 9), v('2024', 'ratifiees_3_ans', 0, { incomplet: true })),
  RE: ind(v('2016', 'jours_urgence', 366), v('2020', 'jours_sanitaire', 200)),
  DS: ind(v('2020', 'groupements', 3), v('2020', 'decrets', 2)),
}
const phrase = (cle: string, lus = LUS) => chiffresCles(lus, [cle])[0]?.phrase.replace(/[\u00a0\u202f]/g, ' ')

describe('chiffres clés', () => {
  it('dix phrases, clés uniques, chacune avec son champ, sa source et sa page', () => {
    const c = chiffresCles(LUS)
    expect(c).toHaveLength(10)
    expect(new Set(c.map(x => x.cle)).size).toBe(10)
    for (const x of c) for (const k of ['grand', 'legende', 'phrase', 'champ', 'source', 'page'] as const) expect(x[k], `${x.cle} ${k}`).toBeTruthy()
  })
  it('la législature en cours ne compte pas dans les 49.3 ni dans les motions', () => {
    expect(phrase('49-3-depuis-1958')).toContain('engagé 62 fois')
    expect(phrase('motions-de-censure')).toContain('9 motions de censure')
  })
  it('ordonnances : seulement les années dont le délai de trois ans est écoulé', () => {
    expect(phrase('ordonnances')).toContain('Sur les 90 ordonnances')
    expect(phrase('ordonnances')).toContain('26 (28,9 %)')
  })
  it('lois jamais examinées : la fourchette des deux séries', () => {
    // Phrases citées seules : le périmètre y figure (22/12/2026, 90 et 98 lois pour la même législature)
    for (const cle of ['procedure-acceleree', 'controle-des-lois', 'lois-jamais-examinees']) expect(phrase(cle)).toContain('hors traités')
    expect(phrase('lois-jamais-examinees')).toContain('entre 461 et 484 (57,3 % à 60,2 %)')
    expect(chiffresCles(LUS, ['lois-jamais-examinees'])[0]?.grand).toBe('57 à 60\u00a0%')
  })
  it('une valeur ou un indicateur manquant retire la phrase, sans zéro', () => {
    expect(phrase('controle-des-lois', { I3: ind(v('16', 'deferees', 29)) })).toBeUndefined()
    expect(chiffresCles({})).toEqual([])
  })
  it('aperçu : adresse exacte de la page principale seulement', () => {
    expect(cleApercu('/indicateurs/ordonnances')).toBe('ordonnances')
    expect(cleApercu('/indicateurs/ordonnances/')).toBe('ordonnances')
    expect(cleApercu('/indicateurs/49-3')).toBe('49-3-depuis-1958')
    expect(cleApercu('/indicateurs/49-3/16')).toBeUndefined()
    expect(cleApercu('/')).toBeUndefined()
    const pages = FABRIQUES.filter(f => f.apercu).map(f => f.page)
    expect(new Set(pages).size).toBe(pages.length)
  })
})
