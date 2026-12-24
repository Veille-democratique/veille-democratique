import type { Theme } from './useTheme'
// Import explicite (et non automatique) : le composable est aussi chargé par les tests unitaires, hors Nuxt
import { LEGISLATURES } from '#shared/utils/periode'
import { guillemets } from '#shared/utils/typographie'

// Accès à l'API Django (servie sous /api par le proxy Nuxt), rendu serveur compris.
export interface Valeur {
  periode_type: string; periode: string; ventilation: string; valeur: string; numerateur: number | null; denominateur: number | null
  // jalon 2 : série (QPC citant la loi / avec rattachements probables), marge de Wilson, partie QPC tronquée
  serie?: string; borne_basse?: string | null; borne_haute?: string | null; incomplet?: boolean
}
/** Décision de C5 (cavaliers, règle de l'entonnoir) dans les listes par législature et par année. */
export interface DecisionC5 { annee: string; decision: string; date: string; url: string; loi: string; loi_url: string; legislature: number; articles: Record<string, string[]>; total: number }
/** Part avec sa marge à 95 % (Wilson) et ses effectifs (jalon 2). */
export interface PointIntervalle { part: number; basse: number; haute: number; k: number; n: number; incomplet?: boolean }
/** Point d'une part du jalon 2 : valeur de `ventilation` dans `serie` pour `periode` (null si absente). */
export function pointPart(r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string, serie = ''): PointIntervalle | null {
  const v = r?.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)
  if (!v || v.numerateur == null || v.denominateur == null) return null
  return { part: Number(v.valeur), basse: Number(v.borne_basse ?? v.valeur), haute: Number(v.borne_haute ?? v.valeur), k: v.numerateur, n: v.denominateur, incomplet: !!v.incomplet }
}
/** Familles de normes de C1 (définitions du jalon 2, § 2) ; `h` : comptée dans H (familles 1, 2, 3 et 5). */
export const FAMILLES_NORMES = [
  { n: 1, nom: 'Libertés personnelles et publiques', normes: "respect de la vie privée, liberté individuelle (article 66 de la Constitution), liberté d'aller et venir, liberté d'expression et de communication, liberté d'association, liberté de conscience, droit de mener une vie familiale normale, inviolabilité du domicile", h: true },
  { n: 2, nom: 'Garanties pénales et procédurales', normes: "légalité des délits et des peines, nécessité et proportionnalité des peines, non-rétroactivité de la loi pénale plus sévère, présomption d'innocence, droits de la défense, droit à un recours juridictionnel effectif, individualisation des peines", h: true },
  { n: 3, nom: 'Égalité', normes: "égalité devant la loi, devant les charges publiques, devant la justice, égal accès aux emplois publics, égalité entre électeurs ou entre candidats", h: true },
  { n: 4, nom: 'Droits économiques', normes: "droit de propriété, liberté d'entreprendre, liberté contractuelle, garantie des droits (sécurité juridique)", h: false },
  { n: 5, nom: 'Droits sociaux et environnement', normes: "alinéas du Préambule de 1946 (santé, protection sociale, participation des travailleurs, droit de grève…), Charte de l'environnement", h: true },
  { n: 6, nom: 'Organisation des pouvoirs', normes: "incompétence négative du législateur (article 34), séparation des pouvoirs, dont l'indépendance de la justice et le statut des magistrats, libre administration des collectivités, organisation des élections, autres règles de compétence", h: false },
  { n: 7, nom: 'Norme non identifiée', normes: "censure dont la norme n'est pas lue par les règles : affichée comme telle, jamais répartie entre les autres familles", h: false },
]
/** Titre complet d'une loi (listes du jalon 2) : la liste du Sénat ne donne souvent que l'objet (« pour la
 * confiance… ») ; Légifrance commence par « LOI n° ». */
export const titreLoi = (l: { titre: string; numero: string | null; nature?: string; date: string }) => typo(
  /^loi\b/i.test(l.titre) || !l.numero ? l.titre
    // titres anciens de la liste du Sénat : « projet de loi relatif à… » (intitulé du texte déposé), gardé
    // tel quel après un tiret (le retirer fausserait l'accord : « loi relatif »)
    : `${l.nature === 'organique' ? 'Loi organique' : 'Loi'} n° ${l.numero} du ${dateFr(l.date)}${/^(projet|proposition) de loi/i.test(l.titre) ? ' — ' : ' '}${l.titre}`)
/** « 12,2 % » ; « 7,4 – 19,4 % » pour une marge. */
export const marge = (p: PointIntervalle | null) => p ? `${pourcent(p.basse).replace(/\s%$/, '')} – ${pourcent(p.haute)}` : '—'
export interface ResultatsIndicateur {
  definition: { code: string; version: number; intitule: string; texte_methode: string }
  lot: string; date_calcul: string
  collectes: { source: string; nom_fichier: string; date_collecte: string; md5_calcule: string; url: string }[]
  valeurs: Valeur[]
}
// Contexte à la date d'un 49.3 ou d'une motion (phase C, 29/11/2026) : gouvernement en place, et sièges des groupes
// qui ne se sont pas déclarés d'opposition quand l'AN publie leur position (15e et 16e législatures seulement)
export interface ContexteGouvernement { gouvernement: string | null; sieges_hors_opposition: number | null; groupes_hors_opposition: string[] }
export function horsOpposition(c: ContexteGouvernement): string {
  if (c.sieges_hors_opposition == null) return 'non publiée'
  return `${c.sieges_hors_opposition}\u00a0(${c.groupes_hors_opposition.join(', ')})`
}
export interface Engagement extends ContexteGouvernement {
  uid: string; date: string; legislature: number; annee_parlementaire: string; session: string
  budgetaire: boolean; lecture: string; texte: string | null; texte_url: string | null; texte_uid: string | null; lois: string[]; nombre_motions: number
  themes: ThemeSenat[]
  source: { identifiant: string; url: string; verifie_le: string }
}
export interface GroupeEffectif { uid: string; libelle: string; abrege: string; couleur: string; effectif: number; place_moyenne: number | null }
// Membre du Conseil constitutionnel ayant siégé depuis 2010 (/api/conseil/membres) : pages Droits et libertés et Composition
export interface MembreConseil {
  nom: string; qualite: string; autorite_nomination: string; date_debut_officielle: string | null; date_fin_officielle: string | null
  source_officielle: string; premiere_seance: string | null; derniere_seance: string | null; decisions: number; presidences: number
}
// Composition du Sénat (/api/senat/composition, /api/senateurs ; 23/11/2026) : ni couleur ni place dans l'hémicycle
export interface GroupeSenat { code: string; abrege: string; libelle: string; effectif: number; membres: number; apparentes: number; rattaches: number }
export interface Senateur { matricule: string; civilite: string; prenom: string; nom: string; groupe: string; qualite: string; url: string }
export interface Depute { uid: string; civilite: string; prenom: string; nom: string; groupe: string; qualite: string; place_hemicycle: number | null; circonscription: string; url: string }

// Données indispensables à une page : si l'API ne répond pas, page d'erreur (503) plutôt qu'une page en 200 avec
// des chiffres à zéro, qui serait en outre mise en cache (revue du 04/11/2026, I1). Une réponse 400/422
// (paramètre refusé par l'API, ex. date invalide) donne une erreur 400.
export function exigerDonnees(...erreurs: Ref<{ statusCode?: number } | null | undefined>[]) {
  const verifier = () => {
    const e = erreurs.map(r => r.value).find(Boolean)
    if (!e) return
    const invalide = e.statusCode === 400 || e.statusCode === 422
    const erreur = createError({
      statusCode: invalide ? 400 : 503,
      statusMessage: invalide ? 'Bad Request' : 'Service Unavailable', // ligne d'état HTTP : ASCII ; texte français dans error.vue
      fatal: true,
    })
    if (import.meta.server) throw erreur
    showError(erreur)
  }
  verifier()
  // Navigation dans le navigateur (drill-down) : nouvelle requête, nouvelle erreur possible
  if (import.meta.client) watch(erreurs, verifier)
}

/** Niveau de drill-down inexistant (ex. /indicateurs/49-3/17/2099-2100) : vraie 404 plutôt qu'une page vide en
 * 200 (« soft 404 » pour les moteurs ; revue du 06/11/2026, M1). `existe` est évalué une fois les données reçues. */
export function exigerNiveau(existe: () => boolean, source: Ref<unknown>) {
  const verifier = () => {
    if (source.value == null || existe()) return
    const erreur = createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
    if (import.meta.server) throw erreur
    showError(erreur)
  }
  verifier()
  // Dans le navigateur : contrôle à l'arrivée des nouvelles données seulement (pendant une navigation, les
  // données du niveau précédent sont encore là et donneraient une fausse 404)
  if (import.meta.client) watch(source, verifier)
}

/** Date du jour à l'heure de Paris (AAAA-MM-JJ) ; toISOString donnait la veille entre minuit et 1 h (M2). */
export const aujourdhuiParis = () => new Intl.DateTimeFormat('fr-CA', { timeZone: 'Europe/Paris' }).format(new Date())

/** `garder` (jalon 2) : ne conserve que les valeurs utiles à la page, pour alléger les données embarquées dans
 * le HTML (C1 : 136 Ko sinon) ; `nom` distingue alors la clé de cache. */
export const useIndicateur = (code: string, periodeType = 'legislature', garder?: (v: Valeur) => boolean, nom = '') =>
  useFetch<ResultatsIndicateur>(`/api/indicateurs/${code}`, {
    query: { periode_type: periodeType }, key: `${code}-${periodeType}${nom && `-${nom}`}`,
    ...(garder && { transform: (r: ResultatsIndicateur) => ({ ...r, valeurs: r.valeurs.filter(garder) }) }),
  })

// Clés de cache dépendant des paramètres : sans cela, une navigation dans le navigateur (drill-down)
// réutilisait les données du niveau précédent (correctif du 02/11/2026).
export const useEngagements = (legislature: Ref<number | undefined>) =>
  useFetch<Engagement[]>('/api/engagements', {
    query: { legislature }, key: computed(() => `engagements-${legislature.value ?? 'toutes'}`),
  })

export const useComposition = (date: Ref<string | undefined>) =>
  useFetch<GroupeEffectif[]>('/api/composition', {
    query: { date }, key: computed(() => `composition-${date.value ?? 'aucune'}`), immediate: !!date.value,
  })

/** Date de la composition affichée à côté d'un graphique (même règle sur les trois indicateurs, 05/11/2026) :
 * premier élément du niveau affiché ; niveau sans élément : sa FIN (au début d'une législature, l'Assemblée
 * n'est pas encore constituée : 76 députés le 1er juillet 2024), sans dépasser aujourd'hui. */
export function dateComposition(premiere: string | undefined, legislature: number | undefined, annee: string | undefined,
  liste: Legislature[] | null | undefined): string | undefined {
  if (!legislature) return undefined
  if (premiere) return premiere
  const aujourdhui = aujourdhuiParis()
  const finLegislature = liste?.find(l => l.numero === legislature)?.date_fin ?? aujourdhui
  const fin = annee && `${annee.slice(5)}-09-30` < finLegislature ? `${annee.slice(5)}-09-30` : finLegislature
  return fin < aujourdhui ? fin : aujourdhui
}

// Date en toutes lettres (« 1er novembre 2026 »). Une date seule (AAAA-MM-JJ) est lue telle quelle, sans
// décalage de fuseau ; un horodatage est affiché à l'heure de Paris.
export function dateFr(iso: string | null | undefined): string {
  if (!iso) return ''
  const seule = /^\d{4}-\d{2}-\d{2}$/.test(iso)
  const d = seule ? new Date(`${iso}T00:00:00Z`) : new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const texte = d.toLocaleDateString('fr-FR', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: seule ? 'UTC' : 'Europe/Paris',
  })
  return texte.replace(/^1 /, '1er ')
}

/** Date et heure de Paris (« 1er novembre 2026 à 21 h 17 ») : collectes d'un même jour (13/12/2026). */
export function dateHeureFr(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const [h, m] = d.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Paris' }).split(':')
  return `${dateFr(iso)} à ${Number(h)}\u00a0h\u00a0${m}`
}

/** Typographie française à l'affichage des textes venus de l'API (méthodes, corrections, libellés) : espace
 * insécable avant « : ; ! ? » (règle du porteur, 07/11/2026) et à l'intérieur des guillemets (22/11/2026). Les textes en base ne sont pas modifiés : une
 * méthode réécrite créerait une nouvelle version de la définition. */
export const typo = (texte: string | null | undefined): string =>
  // guillemets français : espace insécable à l'intérieur (demande du porteur du 22/11/2026)
  guillemets((texte ?? '').replace(/[ \t\n]+([:;!?])(?=\s|$)/g, '\u00a0$1'))

/** Date courte des tableaux (charte § 6, décision H10 du 06/11/2026) : « 04/12/2024 ». */
export function dateCourte(iso: string): string {
  const seule = /^\d{4}-\d{2}-\d{2}$/.test(iso)
  const d = seule ? new Date(`${iso}T00:00:00Z`) : new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', timeZone: seule ? 'UTC' : 'Europe/Paris' })
}

// Accord en nombre : singulier pour 0 et 1 (usage français), pluriel au-delà.
export const pl = (n: number, mot: string, pluriel = `${mot}s`) => (Math.abs(n) < 2 ? mot : pluriel)

export interface Motion extends ContexteGouvernement {
  identifiant: string; date_depot: string; legislature: number; annee_parlementaire: string; alinea: number; statut: string
  engagement: string | null; rattachement_engagement: string; rattachement_scrutin: string
  scrutin: { uid: string; numero: number; url: string; date: string; sort: string; pour: number; seuil: number | null; ecart_au_seuil: number | null } | null
  source: { identifiant: string; url: string; verifie_le: string }
}
export interface ThemeSenat { slug: string; libelle: string }
export interface Decision {
  numero: string; titre: string; ecli: string; date: string; legislature: number; annee_parlementaire: string; nature: string; issue: string; reserves: boolean
  solution_source: string; annexe: string; loi: string | null; loi_titre: string | null; loi_url: string | null; url: string; themes: ThemeSenat[]; source: { identifiant: string; url: string; verifie_le: string }
}
export interface Definition { code: string; version: number; date: string; intitule: string; texte_methode: string; reference_journal: string }
export interface Correction { entite: string; identifiant: string; champ: string; valeur_source: string; valeur_retenue: string; justification: string; preuve: string }
// Dernier téléchargement vérifié d'un fichier dont la dernière collecte est en anomalie (13/12/2026)
export interface CollecteReussie { nom_fichier: string; url: string; date_collecte: string; md5_publie: string; md5_calcule: string }
// Fichier que la source n'a pas republié depuis au moins 3 jours (/api/sources-figees, 17/12/2026)
export interface SourceFigee { source: string; fichier: string; legislature: number; publie_le: string; jours: number; pages: Record<string, string>; manque: string }
export function useSourcesFigees() {
  return useFetch<SourceFigee[]>('/api/sources-figees', { key: 'sources-figees' })
}
export interface Collecte { source: string; source_libelle: string; legislature: number | null; nom_fichier: string; url: string; date_collecte: string; last_modified: string | null; md5_publie: string; md5_calcule: string; statut: string; message: string; echecs_successifs: number; derniere_reussie: CollecteReussie | null }


// Dates des législatures (API), pour les afficher sous le numéro dans les graphiques.
export interface Legislature { numero: number; date_debut: string; date_fin: string | null }
// Gouvernements publiés par l'Assemblée (/api/gouvernements) : repères des périodes (phase C, 29/11/2026)
export interface Gouvernement { uid: string; nom: string; date_debut: string; date_fin: string | null }
export function useGouvernements() {
  return useFetch<Gouvernement[]>('/api/gouvernements', { key: 'gouvernements' })
}
// Bornes d'une période des pages 49.3 et motions : législature, année parlementaire (1er octobre – 30 septembre) ou
// session (ordinaire : 1er octobre – 30 juin ; extraordinaire : juillet à septembre), dans les bornes de la législature
export function bornesPeriode(legislature: number, liste: Legislature[] | null | undefined, annee?: string, session?: string): [string, string] {
  const l = liste?.find(x => x.numero === legislature)
  let debut = l?.date_debut ?? '0000-01-01'
  let fin = l?.date_fin ?? '9999-12-31'
  if (annee) {
    const [a, b] = [annee.slice(0, 4), annee.slice(5)]
    const [d, f] = session === 'extraordinaire' ? [`${b}-07-01`, `${b}-09-30`]
      : session === 'ordinaire' ? [`${a}-10-01`, `${b}-06-30`] : [`${a}-10-01`, `${b}-09-30`]
    debut = d > debut ? d : debut
    fin = f < fin ? f : fin
  }
  return [debut, fin]
}
// Noms des gouvernements en place pendant une période (au moins un jour en commun), dans l'ordre
export function gouvernementsDe(liste: Gouvernement[] | null | undefined, [debut, fin]: [string, string]): string {
  return (liste ?? []).filter(g => g.date_debut <= fin && (g.date_fin ?? '9999-12-31') >= debut).map(g => g.nom).join(', ') || '—'
}
export function useLegislatures() {
  const r = useFetch<Legislature[]>('/api/legislatures', { key: 'legislatures' })
  // Filet de sécurité : si le rendu serveur (ou une page en cache) n'a pas obtenu les dates,
  // le navigateur les redemande, sans quoi elles disparaîtraient silencieusement des graphiques.
  onMounted(() => { if (!r.data.value?.length) r.refresh() })
  return r
}
/** « 17e » suivi, à la ligne, des années de début et de fin (« 2017–2022 », « depuis 2024 »). */
// numero : chaîne ou nombre (les pages G7 et G8 passent un nombre : avant la vérification des types du 14/12/2026,
// la comparaison échouait et l'axe n'affichait que « 17e », sans les années)
export function libelleLegislature(numero: string | number, liste: Legislature[] | null | undefined): string {
  const l = liste?.find(x => String(x.numero) === String(numero))
  if (!l) return `${numero}e`
  const debut = l.date_debut.slice(0, 4)
  return `${numero}e\n${l.date_fin ? `${debut}–${l.date_fin.slice(0, 4)}` : `depuis ${debut}`}`
}
export const nombre = (r: ResultatsIndicateur | null | undefined, periode: string, ventilation: string) =>
  Number(r?.valeurs.find(v => v.periode === periode && v.ventilation === ventilation)?.valeur ?? 0)
export const pourcent = (x: number) => `${(100 * x).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
// Palette des données (charte § 4), en deux variantes : contraste vérifié sur fond clair et sur fond sombre.
const PALETTES = {
  clair: { principale: '#1f3a93', secondaire: '#6f86c9', conformite: '#6f86c9', nc_partielle: '#c0612b', nc_totale: '#7a1f1f', autre: '#858585', seuil: '#c0612b', adoptee: '#7a1f1f',
    cat1: '#2a78d6', cat2: '#eb6834', cat3: '#1baf7a', cat4: '#eda100', cat5: '#e87ba4', cat6: '#008300', autres: '#858585' },
  sombre: { principale: '#9db1f5', secondaire: '#4d63b0', conformite: '#4d63b0', nc_partielle: '#e8925a', nc_totale: '#c94a4a', autre: '#8c8c8c', seuil: '#e8925a', adoptee: '#c94a4a',
    cat1: '#3987e5', cat2: '#d95926', cat3: '#199e70', cat4: '#c98500', cat5: '#d55181', cat6: '#0ca30c', autres: '#8c8c8c' },
} as const
export type CouleurDonnee = keyof typeof PALETTES.clair
export const couleursDonnees = (theme: Theme | null) => PALETTES[theme === 'sombre' ? 'sombre' : 'clair']

export const ISSUES: Record<string, { libelle: string; couleur: CouleurDonnee }> = {
  conformite: { libelle: 'Conformité', couleur: 'conformite' },
  nc_partielle: { libelle: 'Non-conformité partielle', couleur: 'nc_partielle' },
  nc_totale: { libelle: 'Non-conformité totale', couleur: 'nc_totale' },
  autre: { libelle: 'Autre', couleur: 'autre' },
}

export const STATUTS_COLLECTE: Record<string, string> = {
  ok: 'Vérifiée',
  md5_discordant: 'Empreinte discordante : archive précédente conservée',
  echec: 'Échec du téléchargement',
}

// Métadonnées structurées schema.org (Dataset) d'une page d'indicateur (adresse canonique : app.vue).
export function useDataset(o: { nom: () => string; description: () => string; csv: string; methode?: () => string | undefined }) {
  const route = useRoute()
  const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
  useHead(() => ({
    script: [{
      type: 'application/ld+json',
      innerHTML: jsonLd({
        '@context': 'https://schema.org', '@type': 'Dataset',
        name: o.nom(), description: o.description(), url: `${site}${route.path}`,
        inLanguage: 'fr', isAccessibleForFree: true,
        license: LICENCE.url,
        creator: { '@type': 'Organization', name: NOM_COMPLET },
        temporalCoverage: '2017-06-21/..', spatialCoverage: 'France',
        isBasedOn: ['https://data.assemblee-nationale.fr', 'https://echanges.dila.gouv.fr/OPENDATA/'],
        measurementTechnique: o.methode?.(),
        distribution: [{ '@type': 'DataDownload', encodingFormat: 'text/csv', contentUrl: `${site}${o.csv}` }],
      }),
    }],
  }))
}

// Validation des paramètres de drill-down : toute URL inconnue renvoie 404 (pas de page vide en 200,
// pas de remplissage du cache serveur par des URL arbitraires).
export function niveauValide(niveau: unknown, profondeurMax: number): boolean {
  const n = (Array.isArray(niveau) ? niveau : []).filter(Boolean) as string[]
  if (n.length > profondeurMax) return false
  if (n[0] !== undefined && !LEGISLATURES.includes(n[0])) return false
  if (n[1] !== undefined) {
    const m = /^(\d{4})-(\d{4})$/.exec(n[1])
    if (!m || Number(m[2]) !== Number(m[1]) + 1 || Number(m[1]) < 2016) return false
  }
  return true
}
