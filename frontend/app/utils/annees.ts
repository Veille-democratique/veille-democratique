// Vue « toutes législatures, par année parlementaire » (demande du porteur du 04/12/2026) : au premier niveau
// d'un graphique par législature, l'icône « descendre » ouvre la même page avec ?detail=annees, une barre par
// année parlementaire de chaque législature (clé « 16/2022-2023 »). Une année partagée par deux législatures
// (année de dissolution ou d'élection) donne deux barres, chacune suivie de sa législature.
import type { RouteLocationNormalizedLoaded } from 'vue-router'

export const DETAIL_ANNEES = 'annees'
export const enVueAnnees = (route: RouteLocationNormalizedLoaded) => route.query.detail === DETAIL_ANNEES
export const versVueAnnees = (route: RouteLocationNormalizedLoaded) =>
  ({ query: { ...route.query, detail: DETAIL_ANNEES }, hash: '#graphique' })
export const sansVueAnnees = (route: RouteLocationNormalizedLoaded) => {
  const { detail: _, ...q } = route.query
  return { path: route.path, query: q, hash: '#graphique' }
}
export const LIBELLE_DESCENDRE = 'Voir par année parlementaire, toutes législatures'

/** Clés « législature/année » triées (législature puis année). */
export function clesAnnees(periodes: Iterable<string>, legislatures?: readonly (string | number)[]): string[] {
  const legs = legislatures?.map(String)
  return [...new Set(periodes)].filter(p => /^\d+\/\d{4}-\d{4}$/.test(p) && (!legs || legs.includes(p.split('/')[0]!)))
    .sort((a, b) => Number(a.split('/')[0]) - Number(b.split('/')[0]) || a.localeCompare(b))
}

/** Libellé d'une clé : l'année seule, suivie de la législature si l'année est partagée par deux législatures. */
export function libelleAnnee(cle: string, cles: readonly string[]): string {
  const [leg, annee] = cle.split('/')
  const double = cles.filter(c => c.endsWith(`/${annee}`)).length > 1
  return double ? `${annee} (${leg}e)` : annee!
}

/** Toutes les années parlementaires (1er octobre – 30 septembre) couvertes par chaque législature, même sans
 * événement : une année vide reste visible (barre nulle) au lieu de disparaître de l'axe. */
export function anneesDesLegislatures(
  liste: readonly { numero: number; date_debut: string; date_fin: string | null }[] | null | undefined,
  legs: readonly (string | number)[], aujourdhui = new Date().toISOString().slice(0, 10),
): string[] {
  const debutAnnee = (d: string) => { const a = Number(d.slice(0, 4)); return d.slice(5) >= '10-01' ? a : a - 1 }
  const res: string[] = []
  for (const l of liste ?? []) {
    if (!legs.map(String).includes(String(l.numero))) continue
    for (let a = debutAnnee(l.date_debut); a <= debutAnnee(l.date_fin ?? aujourdhui); a++) res.push(`${l.numero}/${a}-${a + 1}`)
  }
  return res
}
