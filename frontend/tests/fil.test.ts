import { describe, expect, it } from 'vitest'
import { texteFil, type EvenementFil } from '#shared/utils/fil'

const BASE = 'https://exemple.fr'
const evenement: EvenementFil = {
  id: '49-3:L17-VD1', libelle: 'Recours au 49.3', date: '2026-12-11', texte: 'Loi « A & B » <2027>\u0002',
  lien: '/indicateurs/49-3', tableau: '/indicateurs/cedh?annee=2026&classe=x#arrets', source: 'https://source.fr/?a=1&b=2',
}

describe('texteFil (fil Atom, 01/01/2027)', () => {
  it('échappe le texte et les adresses, sans caractère interdit par XML', () => {
    const t = texteFil(BASE, [evenement], '2027-01-01T04:50:00Z')
    expect(t).toContain('<title>Recours au 49.3 : Loi « A &amp; B » &lt;2027&gt;</title>')
    expect(t).toContain(`href="${BASE}/indicateurs/cedh?annee=2026&amp;classe=x#arrets"`)
    expect(t).not.toContain('\u0002')
    expect(t.replace(/&(amp|lt|gt|quot);/g, '')).not.toContain('&')
  })
  it('identifie chaque entrée sans dépendre de l\'adresse du site', () => {
    const id = '<id>tag:veille-democratique.fr,2027:49-3:L17-VD1</id>'
    expect(texteFil(BASE, [evenement], null)).toContain(id)
    expect(texteFil('http://127.0.0.1:3012', [evenement], null)).toContain(id)
  })
  it('date les entrées du jour de l\'événement et le fil du dernier calcul', () => {
    const t = texteFil(BASE, [evenement], '2027-01-01T04:50:00Z')
    expect(t).toContain('<updated>2027-01-01T04:50:00.000Z</updated>')
    expect(t).toContain('<published>2026-12-11T12:00:00Z</published>')
  })
  it('se passe de la source quand elle manque', () => {
    const t = texteFil(BASE, [{ ...evenement, source: null }], null)
    expect(t).not.toContain('rel="via"')
    expect(t).not.toContain('Source officielle')
  })
})
