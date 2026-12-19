// Cartes de la vue d'ensemble (/synthese) : série courte et tableau de chaque indicateur. La phrase de comparaison
// « Observé » est retirée avec la refonte de la partie analyse (04/12/2026, docs/synthese/refonte-analyse.md).
// Chaque carte ne charge que les données dont elle a besoin.
import type { ResultatsIndicateur, Valeur } from '~/composables/useObservatoire'
import type { ParAnnee, ParLegislature } from '~/utils/listes'
import { incomplet, valeur, type Carte } from '~/utils/synthese'

// par_annee des listes D3 et D5 : avec le volume de mots prononcés de l'année (listes/calculs.py)
type Liste = { par_legislature: ParLegislature[]; par_annee?: (ParAnnee & { mots?: number })[]; import: string }
// R1 : années seulement (la liste des arrêts reste sur la page de l'indicateur)
type Cedh = { annees: { annee: number; en_cours: boolean; total: number; violation: number }[] }
type Donnee = ResultatsIndicateur | Liste | Cedh | null | undefined

const CITE = 'decision_cite_loi'
const LEGS = ['13', '14', '15', '16', '17']
const EN_COURS = '17' // législature en cours : ses comptes ne sont pas finis

// Seules les séries affichées sont gardées dans la page (avertissement NUXT_E8006 : 361 Ko embarqués sinon)
const garder = (ventilations: string[], serie = '') => (v: Valeur) =>
  ventilations.includes(v.ventilation) && (v.serie ?? '') === serie
const resume = (l: Liste) => ({ par_legislature: l.par_legislature, par_annee: l.par_annee, import: l.import }) as Liste
const liste = (slug: string, cle: string) => () =>
  useFetch<Liste>(`/api/listes/${slug}`, { key: `listes-${cle}-an-synthese`, transform: resume })

const SOURCES = {
  i1: () => useIndicateur('I1', 'legislature', garder(['autres', 'budgetaire', 'total']), 'synthese'),
  i2: () => useIndicateur('I2', 'legislature', garder(['deposees', 'adoptees']), 'synthese'),
  i3: () => useIndicateur('I3', 'legislature', garder(['deferees', 'lois_promulguees']), 'synthese'),
  h: () => useIndicateur('H', 'legislature', garder(['ensemble_5ans/part_promulguees'], CITE), 'synthese'),
  c1: () => useIndicateur('C1', 'legislature', garder(['ensemble_5ans/1/part_promulguees', 'ensemble_5ans/6/part_promulguees'], CITE), 'synthese'),
  c3a: () => useIndicateur('C3a', 'annee_promulgation', garder(['jamais_5ans'], CITE), 'synthese'),
  c5: () => useIndicateur('C5', 'legislature', garder(['lois_avec/total/part_deferees']), 'synthese'),
  l7: liste('disqualifier-les-arbitres', 'l7'),
  l8a: liste('hors-de-la-communaute-politique', 'l8a'),
  l9: liste('cadres-de-la-guerre-et-de-l-exception', 'l9'),
  ds: () => useIndicateur('DS', 'annee', garder(['groupements', 'decrets']), 'synthese'),
  pa: () => useIndicateur('PA', 'legislature', garder(['part_acceleree']), 'synthese'),
  or: () => useIndicateur('OR', 'annee', garder(['ordonnances', 'ratifiees_3_ans']), 'synthese'),
  re: () => useIndicateur('RE', 'annee', garder(['jours_urgence', 'jours_sanitaire']), 'synthese'),
  cedh: () => useFetch<Cedh>('/api/cedh', { key: 'cedh-synthese', transform: (x: Cedh) => ({ annees: x.annees }) }),
}
type Cle = keyof typeof SOURCES
type Lu = Partial<Record<Cle, Donnee>>

function parLegislature(code: string, mesure: string, unite: Carte['unite'], series: { nom: string; v: (l: string) => number | null }[],
  o: { legs?: string[]; incomplete?: (l: string) => boolean; note?: string } = {}): Carte {
  const legs = o.legs ?? LEGS
  const incompletes = legs.map(l => o.incomplete ? o.incomplete(l) : l === EN_COURS)
  const c = { code, mesure, unite, periodes: legs, incompletes, series: series.map(s => ({ nom: s.nom, valeurs: legs.map(s.v) })), note: o.note }
  return c
}
function parAnnee(code: string, mesure: string, l: Liste | null | undefined, note: string): Carte {
  const annee = aujourdhuiParis().slice(0, 4)
  const lignes = (l?.par_annee ?? []).map(a => ({ ...a, a: String(a.annee) }))
  const periodes = [...new Set(lignes.map(a => a.a))]
  // une année à cheval sur deux législatures a deux lignes : emplois et mots additionnés
  const somme = (p: string, k: 'emploi' | 'mots' | 'gouvernement') => lignes.filter(a => a.a === p).reduce((t, a) => t + (a[k] ?? 0), 0)
  const c = {
    code, mesure, unite: 'par_million' as const, periodes, note,
    // depuis 2010 (débats de 2010 à juin 2017 lus dans les pages HTML, 06/12/2026) : 2017 est complète
    incompletes: periodes.map(p => p === annee),
    series: [
      { nom: 'Emplois pour 1 million de mots prononcés', valeurs: periodes.map(p => somme(p, 'mots') ? Math.round(1e8 * somme(p, 'emploi') / somme(p, 'mots')) / 100 : null) },
      { nom: 'dont emplois au banc du Gouvernement (nombre)', valeurs: periodes.map(p => somme(p, 'gouvernement')) },
    ],
  }
  return c
}
const leg = (l: Liste | null | undefined, n: string, k: 'emploi' | 'gouvernement') =>
  l?.par_legislature.find(x => String(x.legislature) === n)?.[k] ?? null
const R = (d: Donnee) => d as ResultatsIndicateur | null | undefined
const L = (d: Donnee) => d as Liste | null | undefined

const CARTES: Record<string, { besoins: Cle[]; carte: (d: Lu) => Carte }> = {
  C1: { besoins: ['i3'], carte: d => parLegislature('C1', 'Part des lois promulguées soumises au Conseil constitutionnel avant leur promulgation', 'part', [
    { nom: 'Lois soumises au Conseil', v: l => { const x = valeur(R(d.i3), l, 'deferees'), n = valeur(R(d.i3), l, 'lois_promulguees'); return x !== null && n ? x / n : null } },
  ], { legs: ['15', '16', '17'] }) },
  C2: { besoins: ['h'], carte: d => parLegislature('C2', 'Part des lois promulguées censurées pour atteinte aux droits et libertés (avant promulgation ou dans les 5 ans)', 'part', [
    { nom: 'Lois censurées (la décision cite la loi)', v: l => valeur(R(d.h), l, 'ensemble_5ans/part_promulguees', CITE) },
  ], { incomplete: l => incomplet(R(d.h), l, 'ensemble_5ans/part_promulguees', CITE), note: 'Lois promulguées depuis le 1er janvier 2010.' }) },
  C3: { besoins: ['c1'], carte: d => parLegislature('C3', 'Part des lois promulguées censurées, dans deux familles de normes (avant promulgation ou dans les 5 ans)', 'part', [
    { nom: 'Libertés personnelles et publiques', v: l => valeur(R(d.c1), l, 'ensemble_5ans/1/part_promulguees', CITE) },
    { nom: 'Organisation des pouvoirs', v: l => valeur(R(d.c1), l, 'ensemble_5ans/6/part_promulguees', CITE) },
  ], { incomplete: l => incomplet(R(d.c1), l, 'ensemble_5ans/1/part_promulguees', CITE), note: 'Lois promulguées depuis le 1er janvier 2010.' }) },
  C4: { besoins: ['c3a'], carte: (d) => {
    const r = R(d.c3a)
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].filter(p => p !== 'ensemble').sort()
    const c = {
      code: 'C4', mesure: "Part des lois promulguées jamais examinées par le Conseil constitutionnel dans les 5 ans, par année de promulgation", unite: 'part' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'jamais_5ans', CITE)),
      series: [{ nom: 'Lois jamais examinées', valeurs: periodes.map(p => valeur(r, p, 'jamais_5ans', CITE)) }],
      note: "Par année de promulgation, et non par législature : une loi a 5 ans pour être contestée.",
    }
    return c
  } },
  D2: { besoins: ['l7'], carte: d => parLegislature('D2', "Emplois en séance à l'Assemblée nationale (nombre)", 'nombre', [
    { nom: 'Emplois', v: l => leg(L(d.l7), l, 'emploi') },
    { nom: 'dont au banc du Gouvernement', v: l => leg(L(d.l7), l, 'gouvernement') },
  ], { incomplete: l => l === '13' || l === EN_COURS,
    note: 'La 13e législature (2007-2012) n’est comptée qu’à partir de 2010. Nombres bruts : les législatures n’ont pas la même durée.' }) },
  G1: { besoins: ['i1'], carte: d => parLegislature('G1', 'Engagements de responsabilité (49.3), nombre', 'nombre', [
    { nom: 'Hors textes budgétaires', v: l => valeur(R(d.i1), l, 'autres') ?? (valeur(R(d.i1), l, 'total') !== null ? 0 : null) },
    { nom: 'Textes budgétaires', v: l => valeur(R(d.i1), l, 'budgetaire') ?? (valeur(R(d.i1), l, 'total') !== null ? 0 : null) },
  ], { legs: ['15', '16', '17'], note: 'Nombres bruts : les législatures n’ont pas la même durée.' }) },
  G7: { besoins: ['pa'], carte: d => parLegislature('G7', 'Part des lois promulguées adoptées en procédure accélérée (hors traités et lois financières)', 'part', [
    { nom: 'Procédure accélérée', v: l => valeur(R(d.pa), l, 'part_acceleree') },
  ], { legs: ['15', '16', '17'] }) },
  G2: { besoins: ['i2'], carte: d => parLegislature('G2', 'Motions de censure, nombre', 'nombre', [
    { nom: 'Déposées', v: l => valeur(R(d.i2), l, 'deposees') },
    { nom: 'dont adoptées', v: l => valeur(R(d.i2), l, 'adoptees') ?? (valeur(R(d.i2), l, 'deposees') !== null ? 0 : null) },
  ], { legs: ['15', '16', '17'], note: 'Nombres bruts : les législatures n’ont pas la même durée.' }) },
  C6: { besoins: ['c5'], carte: d => parLegislature('C6', 'Part des lois soumises au Conseil dont au moins un article est censuré comme sans place dans la loi', 'part', [
    { nom: 'Lois avec au moins un tel article', v: l => valeur(R(d.c5), l, 'lois_avec/total/part_deferees') },
  ], { note: 'Décisions depuis 2010 (13e législature à partir de 2010).' }) },
  D5: { besoins: ['l9'], carte: d => parAnnee('D5', "Cadres de la guerre et de l'exception appliqués à la vie civile, à l'Assemblée nationale", L(d.l9), 'Par année, depuis 2010 ; l’année en cours est incomplète.') },
  G4: { besoins: ['ds'], carte: (d) => {
    const r = R(d.ds)
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].sort()
    const c = {
      code: 'G4', mesure: "Associations et groupements de fait dissous par décret, par année du décret", unite: 'nombre' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'groupements')),
      series: [
        { nom: 'Groupements dissous', valeurs: periodes.map(p => valeur(r, p, 'groupements')) },
        { nom: 'Décrets', valeurs: periodes.map(p => valeur(r, p, 'decrets')), tableauSeul: true },
      ],
      note: 'Depuis 2000, hors associations de supporters (série à part). Recours devant le Conseil d’État : sur la page de l’indicateur.',
    }
    return c
  } },
  // G5 : nombre d'ordonnances, et part ratifiée dans les 3 ans en tableau seul (autre unité ; délai encore ouvert
  // pour les années récentes, écrit dans la note)
  G5: { besoins: ['or'], carte: (d) => {
    const r = R(d.or)
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].sort()
    const delai = (p: string) => incomplet(r, p, 'ratifiees_3_ans')
    const pct = (x: number | null) => x === null ? null : Math.round(1000 * x) / 10
    const c = {
      code: 'G5', mesure: "Ordonnances de l'article 38, par année de l'ordonnance", unite: 'nombre' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'ordonnances')),
      series: [
        { nom: 'Ordonnances', valeurs: periodes.map(p => valeur(r, p, 'ordonnances')) },
        { nom: 'Part ratifiée dans les 3 ans (%)', valeurs: periodes.map(p => delai(p) ? null : pct(valeur(r, p, 'ratifiees_3_ans'))), tableauSeul: true },
      ],
      note: 'Depuis 2000, hors outre-mer (article 74-1, série à part). Part ratifiée : années dont le délai de 3 ans est écoulé.',
    }
    return c
  } },
  // G6 : jours sous l'état d'urgence et sous l'état d'urgence sanitaire, deux régimes en courbes jamais empilées
  G6: { besoins: ['re'], carte: (d) => {
    const r = R(d.re)
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].sort()
    const c = {
      code: 'G6', mesure: "Jours de l'année sous un régime d'exception, sur tout ou partie du territoire", unite: 'nombre' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'jours_urgence')), courbes: true,
      series: [
        { nom: "État d'urgence", valeurs: periodes.map(p => valeur(r, p, 'jours_urgence')) },
        { nom: "État d'urgence sanitaire", valeurs: periodes.map(p => p < '2020' ? null : valeur(r, p, 'jours_sanitaire')) },
      ],
      note: "Depuis 1990. Deux régimes distincts, jamais additionnés ; l'état d'urgence sanitaire existe depuis 2020.",
    }
    return c
  } },
  // R1 : arrêts de la Cour européenne des droits de l'homme contre la France, par année de l'arrêt
  R1: { besoins: ['cedh'], carte: (d) => {
    const a = (d.cedh as Cedh | null | undefined)?.annees ?? []
    const c = {
      code: 'R1', mesure: "Arrêts de la Cour européenne des droits de l'homme contre la France", unite: 'nombre' as const,
      periodes: a.map(x => String(x.annee)), incompletes: a.map(x => x.en_cours),
      series: [
        { nom: 'Arrêts', valeurs: a.map(x => x.total) },
        { nom: 'dont au moins une violation', valeurs: a.map(x => x.violation) },
      ],
      note: "Depuis 2010 : tableaux annuels de la Cour, puis nos fiches HUDOC pour l'année que la Cour n'a pas encore publiée.",
    }
    return c
  } },
  D3: { besoins: ['l8a'], carte: d => parAnnee('D3', "Expressions qui placent un adversaire hors de la communauté politique, à l'Assemblée nationale", L(d.l8a), 'Par année, depuis 2010 ; l’année en cours est incomplète.') },
}

export const aCarte = (code: string) => code in CARTES

/** Cartes des codes demandés (toutes par défaut), recalculées quand les données arrivent. Une erreur de chargement
 * d'une source est renvoyée dans `erreurs` (la page décide : 503 pour la synthèse, phrase absente ailleurs). */
export async function useCartesSynthese(codes: string[] = Object.keys(CARTES)) {
  const cles = [...new Set(codes.filter(aCarte).flatMap(c => CARTES[c]!.besoins))]
  const lus = await Promise.all(cles.map(k => SOURCES[k]()))
  const cartes = computed<Record<string, Carte>>(() => {
    const d: Lu = Object.fromEntries(cles.map((k, i) => [k, lus[i]!.data.value as Donnee]))
    return Object.fromEntries(codes.filter(aCarte).map(c => [c, CARTES[c]!.carte(d)]))
  })
  return { cartes, erreurs: lus.map(x => x.error) }
}
