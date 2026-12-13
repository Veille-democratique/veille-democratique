import { describe, expect, it } from 'vitest'
import { texteRobots } from '#shared/utils/robots'

// Lecture des règles à la manière de Google (RFC 9309) : « * » vaut toute suite, « $ » la fin de l'adresse ;
// la règle la plus longue l'emporte, « Allow » en cas d'égalité.
const regles = (texte: string, agent: string) => {
  const groupes = texte.split('\n\n').map(g => g.split('\n'))
  const groupe = groupes.find(g => g.includes(`User-agent: ${agent}`)) ?? groupes.find(g => g.includes('User-agent: *'))!
  return groupe.filter(l => /^(Allow|Disallow): /.test(l)).map((l) => {
    const [type, motif] = l.split(': ') as [string, string]
    const rx = new RegExp('^' + motif.replace(/[.?+^()[\]{}|\\]/g, '\\$&').replace(/\*/g, '.*'))
    return { autorise: type === 'Allow', motif, rx }
  })
}
const autorise = (adresse: string, agent = 'Googlebot') => {
  const applicables = regles(texteRobots('https://exemple.fr'), agent).filter(r => r.rx.test(adresse))
  applicables.sort((a, b) => b.motif.length - a.motif.length || Number(b.autorise) - Number(a.autorise))
  return applicables[0]?.autorise ?? true
}

describe('robots.txt (vue Sénat exacte, 13/12/2026)', () => {
  it('ouvre les pages et la vue Sénat exacte', () => {
    expect(autorise('/indicateurs/49-3')).toBe(true)
    expect(autorise('/debats?chambre=senat')).toBe(true)
    expect(autorise('/indicateurs/listes-de-mots/expressions/delinquance?chambre=senat')).toBe(true)
  })
  it('ferme les filtres, même derrière « ?chambre=senat »', () => {
    expect(autorise('/indicateurs/49-3?groupe=RN')).toBe(false)
    expect(autorise('/indicateurs/listes-de-mots/expressions/delinquance?chambre=senat&classe=emploi&page=2'))
      .toBe(false)
    expect(autorise('/admin/')).toBe(false)
  })
  it('laisse les assistants lire les adresses à paramètres', () => {
    expect(autorise('/indicateurs/49-3?groupe=RN', 'Claude-User')).toBe(true)
    expect(autorise('/admin/', 'Claude-User')).toBe(false)
  })
  it('déclare le sitemap', () => {
    expect(texteRobots('https://exemple.fr')).toContain('Sitemap: https://exemple.fr/sitemap.xml\n')
  })
})
