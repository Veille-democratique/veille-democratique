import { describe, expect, it } from 'vitest'
import { arretSource } from '../shared/utils/sourcesFigees'

const dossiers = { publie_le: '2026-12-13T01:16:41Z', pages: { '49-3': '', 'motions-de-censure': '', 'procedure-acceleree': '' } }
const scrutins = { publie_le: '2026-12-10T01:00:00Z', pages: { 'motions-de-censure': '' } }

describe('arretSource', () => {
  it('ne dit rien sans fichier figé, sans réponse de l\'API ou pour une autre page', () => {
    expect(arretSource([], ['49-3'])).toBeNull()
    expect(arretSource(null, ['49-3'])).toBeNull()
    expect(arretSource([scrutins], ['49-3'])).toBeNull()
  })
  it('nomme les seuls sujets touchés', () => {
    expect(arretSource([dossiers], ['49-3', 'motions-de-censure'])).toEqual({ date: dossiers.publie_le, sujets: 'le 49.3 et les motions de censure' })
    expect(arretSource([scrutins], ['49-3', 'motions-de-censure'])!.sujets).toBe('les motions de censure')
    expect(arretSource([dossiers], ['49-3', 'motions-de-censure', 'procedure-acceleree'])!.sujets).toBe('le 49.3, les motions de censure et les procédures accélérées')
  })
  it('retient la date du plus ancien fichier en cause', () => {
    expect(arretSource([dossiers, scrutins], ['motions-de-censure'])!.date).toBe(scrutins.publie_le)
    expect(arretSource([dossiers, scrutins], ['49-3'])!.date).toBe(dossiers.publie_le)
  })
})
