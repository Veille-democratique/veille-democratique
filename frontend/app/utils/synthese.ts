// Cartes de la page /synthese (docs/synthese/etude.md, § 6) : pour chaque indicateur, une série courte, son
// tableau et une phrase de comparaison factuelle (réponse 2 du porteur du 29/11/2026 : ni « plutôt H1 », ni score).
// Fonctions pures, testées dans tests/synthese.test.ts ; les données sont lues par la page.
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
  /** Phrase de comparaison, sans adjectif ni verdict ; vide si la série manque. */
  constat: string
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

/**
 * Phrase de comparaison de la première série : dernière période complète, puis les valeurs la plus basse et la
 * plus haute des périodes précédentes, avec leur période. Factuelle : aucun mot sur le sens de l'écart.
 */
export function constat(c: Pick<Carte, 'periodes' | 'incompletes' | 'series' | 'unite'>, nomPeriode: (p: string) => string) {
  const v = c.series[0]?.valeurs ?? []
  const idx = c.periodes.map((_, i) => i).filter(i => v[i] !== null && v[i] !== undefined)
  const completes = idx.filter(i => !c.incompletes[i])
  const derniere = completes.at(-1)
  if (derniere === undefined) return ''
  const f = (i: number) => `${formatValeur(v[i]!, c.unite)} ${nomPeriode(c.periodes[i]!)}`
  const avant = completes.filter(i => i < derniere)
  let t = `${f(derniere)}`
  if (avant.length === 1) t += `, contre ${f(avant[0]!)}`
  else if (avant.length > 1) {
    const bas = avant.reduce((a, b) => (v[b]! < v[a]! ? b : a))
    const haut = avant.reduce((a, b) => (v[b]! > v[a]! ? b : a))
    t += v[bas] === v[haut]
      ? `, contre ${formatValeur(v[bas]!, c.unite)} à chaque période précédente`
      : `, contre ${f(bas)} au plus bas et ${f(haut)} au plus haut auparavant`
  }
  // périodes encore ouvertes ou incomplètes après la dernière complète : toutes citées, jamais comparées
  const ouvertes = idx.filter(i => c.incompletes[i] && i > derniere)
  if (ouvertes.length) {
    const l = ouvertes.map(f)
    const liste = l.length > 1 ? `${l.slice(0, -1).join(', ')} et ${l.at(-1)}` : l[0]
    t += ` ; ${liste}, ${ouvertes.length > 1 ? 'périodes encore ouvertes ou incomplètes' : 'période encore ouverte ou incomplète'}`
  }
  return `${t}.`
}

// ---------- lecture des indicateurs (API /api/indicateurs) ----------

export const valeur = (r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string, serie = '') => {
  const v = r?.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)
  return v ? Number(v.valeur) : null
}
export const incomplet = (r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string, serie = '') =>
  !!r?.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)?.incomplet

export const nomLegislature = (p: string) => `pendant la ${p}e`
export const nomAnnee = (p: string) => `en ${p}`
