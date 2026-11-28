import { describe, expect, it } from 'vitest'
import { decouperExtrait, idDepuisAncre, lireCategorie, motifLisible } from '../app/utils/listes'

const decoupe = (texte: string, mot: string) => {
  const debut = texte.indexOf(mot)
  return decouperExtrait({ extrait: texte, debut, fin: debut + mot.length })
}

describe('decouperExtrait', () => {
  it('marque les coupures en plein mot', () => {
    const r = decoupe('éponses, mais le parti de l’étranger revient dans le déb', 'parti de l’étranger')
    expect(r.avant).toBe('…mais le ')
    expect(r.mot).toBe('parti de l’étranger')
    expect(r.apres).toBe(' revient dans le…')
  })
  it('laisse intacts un extrait complet et un début déjà marqué', () => {
    const r = decoupe('…ceux qui ont parlé du parti de l’étranger.', 'parti de l’étranger')
    expect(r.avant).toBe('…ceux qui ont parlé du ')
    expect(r.apres).toBe('.')
  })
  it('rétablit l’espace entre deux paragraphes collés', () => {
    const r = decoupe('Il ne fera que confirmer.Or le gouvernement des juges.La directive est claire.', 'gouvernement des juges')
    expect(r.avant).toBe('Il ne fera que confirmer. Or le ')
    expect(r.apres).toBe('. La directive est claire.')
    expect(decoupe('(Applaudissements.)À cet égard, le parti de l’étranger.', 'parti').avant).toBe('(Applaudissements.) À cet égard, le ')
  })
})

describe('motifLisible', () => {
  it('retire la provenance interne', () => {
    expect(motifLisible('L8 a, relecture de tous les emplois par l’agent (19/11) : « ennemis de la République » : désignation prêtée (règle 3)'))
      .toBe('« ennemis de la République » : désignation prêtée (règle 3)')
    expect(motifLisible('I7, relecture de l\'agent : « ni gouvernement des juges » : citation.')).toBe('« ni gouvernement des juges » : citation')
  })
})

describe('lireCategorie', () => {
  it('accepte les quatre catégories', () => {
    for (const c of ['deputes', 'interruptions', 'gouvernement', 'autres']) expect(lireCategorie(c)).toBe(c)
  })
  it('refuse les noms hérités de l\'objet et les valeurs inconnues', () => {
    for (const c of ['toString', 'constructor', '__proto__', 'hasOwnProperty', '', 'Deputes'])
      expect(lireCategorie(c)).toBeUndefined()
    expect(lireCategorie(['deputes'])).toBeUndefined()
    expect(lireCategorie(undefined)).toBeUndefined()
  })
})

describe('decouperExtrait : note de réaction (D4)', () => {
  const texte = 'les khmers verts (LFI) sont là. (Huées.) Suite du propos'
  it('isole la note lue par la règle', () => {
    const p = decouperExtrait({ extrait: texte, debut: 4, fin: 16 }, [32, 40])
    expect(p.reaction).toBe('(Huées.)')
    expect(p.apres).toBe(' (LFI) sont là. ')
    expect(p.suite).toBe(' Suite du…')
  })
  it('sans note, rien ne change', () => {
    const p = decouperExtrait({ extrait: texte, debut: 4, fin: 16 })
    expect(p.reaction).toBe('')
    expect(p.apres).toBe(' (LFI) sont là. (Huées.) Suite du…')
  })
})

describe('idDepuisAncre', () => {
  it('décode une ancre et écarte les ancres vides ou mal encodées', () => {
    expect(idDepuisAncre('#i7-disqualifier-les-arbitres')).toBe('i7-disqualifier-les-arbitres')
    expect(idDepuisAncre('#caf%C3%A9')).toBe('café')
    expect(idDepuisAncre('')).toBeNull()
    expect(idDepuisAncre('#')).toBeNull()
    expect(idDepuisAncre('#%E0')).toBeNull()
  })
})
