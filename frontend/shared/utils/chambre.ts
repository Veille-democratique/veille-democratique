// Pages qui ont une vue Sénat (?chambre=senat, jalon 5) à indexer (décision du porteur du 06/12/2026) : robots.txt
// ouvre l'adresse exacte « ?chambre=senat » à tous les robots (shared/utils/robots.ts), le lien canonique garde le
// paramètre et le sitemap déclare ces adresses.
// Les autres pages (indicateurs de l'Assemblée, réception en séance, extraits en noindex) gardent le chemin seul.
const PAGES_SENAT = [
  /^\/debats$/,
  /^\/indicateurs\/listes-de-mots\/(disqualifier-les-arbitres|hors-de-la-communaute-politique|cadres-de-la-guerre-et-de-l-exception)$/,
  /^\/indicateurs\/listes-de-mots\/familles(\/[^/]+)?$/,
  /^\/indicateurs\/listes-de-mots\/expressions\/[^/]+$/,
]

export const PARAMETRE_SENAT = 'chambre=senat'

/** Vrai si la page (chemin sans barre finale) a une vue Sénat à indexer. */
export const vueSenat = (chemin: string) => PAGES_SENAT.some(rx => rx.test(chemin))
