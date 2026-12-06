<script setup lang="ts">
// Graphique à deux niveaux des pages L7 et expression (relecture du porteur du 20/11/2026) : niveau 1,
// occurrences par classe (classes non nulles) ; clic sur « emploi » (?detail=emploi) : emplois par législature,
// en barres et non en courbes (règles publiées : comptes par législature, sans série), répartis en catégories
// exclusives d'orateurs dont la somme fait le total (calculées par l'API). Termes de L6 seulement (décision du
// 20/11/2026) : clic sur une législature (?detail=<législature>) : emplois par année de cette législature.
// Sénat (jalon 5) : pas de législature ; le clic sur « emploi » mène droit aux emplois par année et par orateur.
import { CLASSES, NOMS_CLASSES, type Comptes, type ParAnnee, type ParLegislature } from '~/utils/listes'

const props = defineProps<{
  sujet: string // « L7 » ou « « gouvernement des juges » »
  comptes: Comptes
  parLegislature: ParLegislature[]
  parAnnee?: ParAnnee[] | null // termes de L6 : troisième niveau, par année
  tableau: string // ancre du tableau de données
  methode: string
  // Page sans liste d'extraits (L8 a, 21/11/2026) : au niveau par année, ni clic sur un segment ni nombres
  // reliés aux extraits
  sansExtraits?: boolean
  // Page d'extraits de la liste (audit des pages Débats, 27/11/2026) : les nombres du tableau par année y mènent
  extraits?: string
  // Titre du premier niveau : « Fiabilité du classement » sur les pages des listes (gabarit A, place 8)
  titre?: string
}>()
const route = useRoute()
const { senat, t } = useChambre()
const legAnnees = computed(() => {
  const leg = Number(route.query.detail)
  return props.parAnnee && props.parLegislature.some(l => l.legislature === leg) ? leg : null
})
// Toutes les années, toutes législatures (?detail=annees, demande du porteur du 21/11/2026) : les années de
// changement de législature, en deux lignes dans l'API, sont additionnées en une année civile
const toutesAnnees = computed(() => !!props.parAnnee && legAnnees.value === null
  && (route.query.detail === 'annees' || (senat.value && route.query.detail === 'emploi')))
const detail = computed(() => route.query.detail === 'emploi' || legAnnees.value !== null || toutesAnnees.value)
const annuel = computed<ParAnnee[]>(() => {
  const par = new Map<number, ParAnnee>()
  for (const a of props.parAnnee ?? []) {
    const c = par.get(a.annee)
    if (!c) { par.set(a.annee, { ...a, orateurs: { deputes: 0, interruptions: 0, gouvernement: 0, autres: 0, ...a.orateurs } }); continue }
    for (const k of ['emploi', 'mise_a_distance', 'hors_sujet', 'indecis', 'interruptions', 'gouvernement'] as const) c[k] += a[k]
    for (const k of ['deputes', 'interruptions', 'gouvernement', 'autres'] as const) c.orateurs![k] += a.orateurs?.[k] ?? 0
  }
  return [...par.values()].sort((x, y) => x.annee - y.annee)
})
// Années qui réunissent deux législatures (lues dans les données, pas écrites en dur)
const anneesDoubles = computed(() => {
  const n = new Map<number, number>()
  for (const x of props.parAnnee ?? []) n.set(x.annee, (n.get(x.annee) ?? 0) + 1)
  return [...n].filter(([, k]) => k > 1).map(([a]) => a).sort()
})
const portee = computed(() => senat.value ? t.value.nom : toutesAnnees.value ? 'toutes législatures' : `${legAnnees.value}e législature`)
const enumerer = (xs: number[]) => xs.length > 1 ? `${xs.slice(0, -1).join(', ')} et ${xs.at(-1)}` : String(xs[0] ?? '')
const annees = computed(() => toutesAnnees.value
  ? annuel.value
  : (props.parAnnee ?? []).filter(a => a.legislature === legAnnees.value))
const niveau1 = computed(() => CLASSES.map(c => ({ nom: NOMS_CLASSES[c], n: props.comptes[c] })).filter(x => x.n > 0))
const nulles = computed(() => CLASSES.filter(c => !props.comptes[c]).map(c => NOMS_CLASSES[c]))
const TOUS_ORATEURS = [
  { cle: 'deputes', nom: 'Députés', couleur: 'principale', aucun: 'un député' },
  { cle: 'interruptions', nom: 'Interruptions', couleur: 'secondaire', aucun: 'interruption' },
  { cle: 'gouvernement', nom: 'Membres du Gouvernement', couleur: 'cat2', aucun: 'un membre du Gouvernement' },
  { cle: 'autres', nom: 'Autres orateurs', couleur: 'autre', aucun: 'un autre orateur' },
] as const
type Cle = typeof TOUS_ORATEURS[number]['cle']
// Sénat : sénateurs à la place des députés (même clé dans l'API) ; pas d'interruptions, que le Sénat ne marque pas
const ORATEURS = computed(() => senat.value
  ? TOUS_ORATEURS.filter(o => o.cle !== 'interruptions')
    .map(o => o.cle === 'deputes' ? { ...o, nom: 'Sénateurs', aucun: 'un sénateur' } : o)
  : TOUS_ORATEURS)
const lignes = computed<ParLegislature[]>(() => (legAnnees.value !== null || toutesAnnees.value ? annees.value : props.parLegislature))
const total = (k: Cle) => lignes.value.reduce((s, l) => s + (l.orateurs?.[k] ?? 0), 0)
const series = computed(() => ORATEURS.value.filter(o => total(o.cle) > 0)
  .map(o => ({ nom: o.nom, valeurs: lignes.value.map(l => l.orateurs?.[o.cle] ?? 0), couleur: o.couleur })))
const absents = computed(() => ORATEURS.value.filter(o => total(o.cle) === 0))
const nomLeg = (l: number) => `${l}e lég.`
// Les filtres des extraits (?classe, ?leg…) sont gardés quand on change de niveau du graphique
const versDetail = computed(() => ({ query: { ...route.query, detail: 'emploi' }, hash: '#graphique' }))
// Sénat : le niveau par année remonte droit au niveau 1
const versParent = computed(() => senat.value ? versNiveau1.value : versDetail.value)
const versNiveau1 = computed(() => {
  const { detail: _, ...query } = route.query
  return { path: route.path, query, hash: '#graphique' }
})
function choisir(c: string) {
  if (c === NOMS_CLASSES.emploi) navigateTo(versDetail.value)
}
const versToutesAnnees = computed(() => ({ query: { ...route.query, detail: 'annees' }, hash: '#graphique' }))
const versAnnees = (leg: number) => ({ query: { ...route.query, detail: String(leg) }, hash: '#graphique' })
function choisirLeg(c: string) {
  const l = props.parLegislature.find(x => nomLeg(x.legislature) === c)
  if (l && props.parAnnee) navigateTo(versAnnees(l.legislature))
}
// Niveau par année (relecture du porteur du 21/11/2026) : un clic sur un segment (année × orateur) filtre le
// tableau des années sur l'année, et les extraits sur les emplois de cette année et de cet orateur (catégorie
// exclusive, comme le graphique). Le tableau par législature de la page n'est pas filtré.
const anneeFiltre = computed(() => Number(route.query.annee) || null)
const anneesTableau = computed(() => {
  const sel = annees.value.filter(a => a.annee === anneeFiltre.value)
  return sel.length ? sel : annees.value
})
const sansAnnee = computed(() => {
  const { annee: _, page: __, ...query } = route.query
  return { query, hash: '#graphique' }
})
// Lien d'une case du tableau des années vers les extraits qu'elle compte (porteur, 21/11/2026) : mêmes filtres
// que le clic sur un segment ; colonne Total : tous les emplois de l'année
function versCase(annee: number, cle?: Cle) {
  if (props.extraits) {
    return {
      path: props.extraits,
      query: {
        ...(senat.value ? { chambre: 'senat' } : {}), classe: 'emploi',
        ...(legAnnees.value !== null ? { leg: String(legAnnees.value) } : {}), annee: String(annee), ...(cle ? { categorie: cle } : {}),
      },
    }
  }
  const { page: _, orateur: __, leg: ___, categorie: ____, ...query } = route.query
  return {
    query: {
      ...query, classe: 'emploi', ...(legAnnees.value !== null ? { leg: String(legAnnees.value) } : {}),
      annee: String(annee), ...(cle ? { categorie: cle } : {}),
    },
    hash: '#extraits',
  }
}
let anneeCliquee: string | null = null // le graphique émet la catégorie (l'année), puis la série (l'orateur)
function choisirAnnee(c: string) { anneeCliquee = c }
function choisirSegment(serie: string) {
  const o = ORATEURS.value.find(x => x.nom === serie)
  if (!o || !anneeCliquee || (legAnnees.value === null && !toutesAnnees.value)) return
  // Toutes législatures : pas de filtre de législature (une année de changement en compte deux)
  const { page: _, orateur: __, leg: ___, ...query } = route.query
  navigateTo({
    query: {
      ...query, classe: 'emploi', ...(legAnnees.value !== null ? { leg: String(legAnnees.value) } : {}),
      annee: anneeCliquee, categorie: o.cle,
    },
    hash: '#graphique',
  })
  anneeCliquee = null
}
</script>

<template>
  <section id="graphique" aria-label="Graphique">
    <template v-if="!detail">
      <h2>{{ titre ?? 'Occurrences par classe' }}</h2>
      <p v-if="comptes.emploi" class="invite">Cliquez sur la barre «&nbsp;emploi&nbsp;» ou sur
        <NuxtLink :to="versDetail">détail des emplois</NuxtLink> pour voir les emplois par
        {{ senat ? 'année' : 'législature' }} et par orateur.</p>
      <GraphiqueBarres :titre="`${sujet} : occurrences par classe, depuis 2010`" :cliquable="!!comptes.emploi"
        sans-legende toutes-etiquettes @choisir="choisir"
        :categories="niveau1.map(x => x.nom)" :series="[{ nom: 'Occurrences', valeurs: niveau1.map(x => x.n), couleur: 'principale' }]" />
      <p class="source"><template v-if="nulles.length">Classes nulles non affichées (aucune occurrence
        {{ nulles.join(', ') }}). </template>Les emplois et les mises à distance ne s'additionnent pas&nbsp;: les deux
        usages s'opposent.</p>
      <ActionsGraphique :tableau="tableau" :methode="methode" />
    </template>
    <template v-else-if="legAnnees === null && !toutesAnnees">
      <h2>Emplois par législature et par orateur</h2>
      <p v-if="parAnnee" class="invite">Cliquez sur une législature pour voir ses emplois année par année.</p>
      <GraphiqueBarres :titre="`${sujet} : emplois par législature et par orateur`" toutes-etiquettes
        :cliquable="!!parAnnee" @choisir="choisirLeg"
        :categories="parLegislature.map(l => nomLeg(l.legislature))" :series="series" />
      <p class="source"><template v-for="(o, i) in absents" :key="o.cle">{{ i ? ' ' : '' }}Aucun emploi par
        {{ o.aucun }}.</template> Les interruptions sont comptées à part des interventions des députés&nbsp;; les
        autres orateurs sont les personnes qui ne sont ni députés ni membres du Gouvernement. Avant juin 2017 (13e et
        14e législatures), les comptes rendus ne marquent pas les interruptions&nbsp;: elles sont comptées avec les
        députés. La 13e législature est lue à partir du 1er janvier 2010&nbsp;; la 17e est en cours.</p>
      <ActionsGraphique :parent="versNiveau1" :tableau="tableau" :methode="methode"
        :descendre="parAnnee ? versToutesAnnees : undefined" descendre-libelle="Voir les emplois par année, toutes législatures" />
    </template>
    <template v-else>
      <h2 v-if="senat">Emplois par année et par orateur</h2>
      <h2 v-else-if="toutesAnnees">Emplois par année et par orateur, toutes législatures</h2>
      <h2 v-else>Emplois par année et par orateur, {{ legAnnees }}e législature</h2>
      <p v-if="extraits" class="invite">Cliquez sur une partie de barre pour filtrer le tableau et l'encart des extraits sur
        cette année et cet orateur&nbsp;; chaque nombre du tableau mène à ses extraits.</p>
      <p v-else-if="!sansExtraits" class="invite">Cliquez sur une partie de barre pour filtrer le tableau sur l'année et les extraits sur
        cette année et cet orateur.</p>
      <GraphiqueBarres :titre="`${sujet} : emplois par année et par orateur, ${portee}`" toutes-etiquettes
        :cliquable="!sansExtraits" @choisir="choisirAnnee" @choisir-serie="choisirSegment"
        :categories="annees.map(a => String(a.annee))" :series="series" />
      <p class="source"><template v-for="(o, i) in absents" :key="o.cle">{{ i ? ' ' : '' }}Aucun emploi par
        {{ o.aucun }}.</template> <template v-if="senat">Le Sénat ne marque pas les interruptions&nbsp;: elles sont
        comptées avec les {{ t.parlementaires }}. L'année en cours est incomplète.</template><template v-else-if="toutesAnnees"><template v-if="anneesDoubles.length">{{ anneesDoubles.length > 1
        ? `Les années ${enumerer(anneesDoubles)} réunissent` : `L'année ${anneesDoubles[0]} réunit` }} deux législatures.
        </template>Avant juin 2017, les comptes rendus ne marquent pas les interruptions&nbsp;: elles sont comptées
        avec les députés. L'année en cours est incomplète.</template><template v-else>La première et la dernière année d'une législature sont incomplètes.</template></p>
      <ActionsGraphique :parent="versParent" :tableau="tableau" :methode="methode" />
      <div v-if="anneeFiltre && anneesTableau.length < annees.length" class="filtres-actifs" role="group" aria-label="Filtre du tableau">
        <span>Filtre&nbsp;:</span>
        <NuxtLink :to="sansAnnee" class="filtre" :title="`Retirer le filtre année ${anneeFiltre}`">
          année {{ anneeFiltre }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      </div>
      <TableauDefilant :libelle="`Emplois par année, ${portee}`">
        <caption>Emplois par année et par orateur, {{ portee }}</caption>
        <thead><tr><th>Année</th><th v-for="o in ORATEURS" :key="o.cle" class="nombre">{{ o.nom }}</th><th class="nombre">Total</th></tr></thead>
        <tbody>
          <tr v-for="a in anneesTableau" :key="a.annee">
            <th scope="row">{{ a.annee }}</th>
            <template v-if="sansExtraits">
              <td v-for="o in ORATEURS" :key="o.cle" class="nombre">{{ a.orateurs?.[o.cle] ?? 0 }}</td>
              <td class="nombre">{{ a.emploi }}</td>
            </template>
            <template v-else>
              <td v-for="o in ORATEURS" :key="o.cle" class="nombre"><LienNombre :n="a.orateurs?.[o.cle] ?? 0" :to="versCase(a.annee, o.cle)" /></td>
              <td class="nombre"><LienNombre :n="a.emploi" :to="versCase(a.annee)" /></td>
            </template>
          </tr>
        </tbody>
      </TableauDefilant>
    </template>
  </section>
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
