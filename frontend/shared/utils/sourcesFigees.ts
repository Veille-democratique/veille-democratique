// Fichiers que la source n'a pas republiés depuis au moins 3 jours (/api/sources-figees) : ce que doivent dire les
// pages qui reprennent un total sans être la page de l'indicateur (accueil, rubrique, thèmes, synthèse). 24/12/2026 :
// l'accueil annonçait 11 recours au 49.3 « à jour au 23 décembre » alors que le fichier datait du 13.
export type PageFigee = '49-3' | 'motions-de-censure' | 'procedure-acceleree'
export const SUJETS_FIGES: Record<PageFigee, string> = {
  '49-3': 'le 49.3',
  'motions-de-censure': 'les motions de censure',
  'procedure-acceleree': 'les procédures accélérées',
}
type Figee = { publie_le: string; pages: Record<string, string> }

/** Parmi `pages`, celles dont la source est figée, et la date du plus ancien fichier en cause ; null si aucune. */
export function arretSource(figees: Figee[] | null | undefined, pages: PageFigee[]) {
  const utiles = (figees ?? []).filter(f => pages.some(p => p in f.pages))
  if (!utiles.length) return null
  const sujets = pages.filter(p => utiles.some(f => p in f.pages)).map(p => SUJETS_FIGES[p])
  return {
    date: utiles.map(f => f.publie_le).sort()[0]!,
    sujets: sujets.length > 1 ? `${sujets.slice(0, -1).join(', ')} et ${sujets.at(-1)}` : sujets[0]!,
  }
}
