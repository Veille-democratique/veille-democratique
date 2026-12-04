// Cartes de la vue d'ensemble (/synthese) : pour chaque indicateur, une série courte et son tableau. Fonctions
// pures ; les données sont lues par useCartesSynthese.
import type { ResultatsIndicateur } from '~/composables/useObservatoire'

export type Unite = 'nombre' | 'part' | 'par_million'

/** `tableauSeul` : série d'une autre unité ou comprise dans la première (« dont »), jamais empilée dans le graphique. */
export interface SerieCarte { nom: string; valeurs: (number | null)[]; tableauSeul?: boolean }
export interface Carte {
  code: string
  /** Ce que montre la série, en une ligne (titre du petit graphique et légende du tableau). */
  mesure: string
  unite: Unite
  /** Périodes (« 15e », « 2019 »). */
  periodes: string[]
  /** Période encore ouverte ou incomplète (point à lire avec prudence). */
  incompletes: boolean[]
  series: SerieCarte[]
  /** Précision sur la série (unité, période couverte). */
  note?: string
  /** Séries dessinées en courbes côte à côte, jamais empilées (deux grandeurs qui ne s'additionnent pas, G6). */
  courbes?: boolean
}

const nb = (x: number) => x.toLocaleString('fr-FR', { maximumFractionDigits: 1 })
export const formatValeur = (x: number | null, unite: Unite) => {
  if (x === null) return '—'
  if (unite === 'part') return `${nb(100 * x)} %`
  if (unite === 'par_million') return `${nb(x)} pour 1 million de mots`
  return nb(x)
}

// ---------- lecture des indicateurs (API /api/indicateurs) ----------

export const valeur = (r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string, serie = '') => {
  const v = r?.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)
  return v ? Number(v.valeur) : null
}
export const incomplet = (r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string, serie = '') =>
  !!r?.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)?.incomplet

