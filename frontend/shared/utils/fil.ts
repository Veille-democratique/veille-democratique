// Fil Atom du site (porteur, 01/01/2027) : les événements récents de /api/evenements, pour un lecteur de flux.
import { NOM_SITE } from './identite'
import { LICENCE } from './licence'

export interface EvenementFil { id: string; libelle: string; date: string; texte: string; lien: string; tableau: string; source: string | null }

// Caractères interdits par XML 1.0 retirés : un seul rendrait tout le fil illisible
const xml = (t: string) => t
  // eslint-disable-next-line no-control-regex
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

// Seul le jour de l'événement est connu : midi en temps universel garde ce jour dans presque tous les fuseaux
const instant = (jour: string) => `${jour}T12:00:00Z`

/** `majDonnees` : dernier calcul des données. Un événement ancien peut arriver tard sur le site ; la date du fil doit
 * alors changer quand même, pour que les lecteurs de flux le relisent. */
export function texteFil(base: string, evenements: EvenementFil[], majDonnees: string | null): string {
  const maj = majDonnees ? new Date(majDonnees).toISOString() : instant(evenements[0]?.date ?? '2017-06-21')
  // Identifiants indépendants de l'adresse du site (RFC 4151) : ne jamais les changer, tout réapparaîtrait comme nouveau
  const tag = (s: string) => `tag:veille-democratique.fr,2027:${xml(s)}`
  const entrees = evenements.map(e => `  <entry>
    <id>${tag(e.id)}</id>
    <title>${xml(`${e.libelle} : ${e.texte}`)}</title>
    <published>${instant(e.date)}</published>
    <updated>${instant(e.date)}</updated>
    <link rel="alternate" type="text/html" href="${xml(base + e.tableau)}"/>${e.source ? `
    <link rel="via" href="${xml(e.source)}"/>` : ''}
    <content type="html">${xml(`<p>${xml(e.texte)}</p><p><a href="${xml(base + e.tableau)}">Voir dans le tableau du site</a>${
      e.source ? ` · <a href="${xml(e.source)}">Source officielle</a>` : ''}</p>`)}</content>
  </entry>`).join('\n')
  return `<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="fr">
  <id>${tag('evenements')}</id>
  <title>${NOM_SITE} (site non officiel)</title>
  <subtitle>49.3, motions de censure, décisions du Conseil constitutionnel, arrêts de la CEDH, ordonnances et dissolutions. Chaque entrée porte la date de l'événement, qui peut arriver sur le site quelques jours plus tard.</subtitle>
  <updated>${maj}</updated>
  <author><name>${NOM_SITE}</name></author>
  <rights>${xml(LICENCE.nom)}</rights>
  <link rel="self" type="application/atom+xml" href="${xml(base)}/fil.xml"/>
  <link rel="alternate" type="text/html" href="${xml(base)}/"/>
${entrees}
</feed>
`
}
