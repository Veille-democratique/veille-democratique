<script setup lang="ts">
// Section « Depuis 1958 » des pages G1 (49.3) et G2 (motions de censure) : phase E du plan du 29/11/2026,
// docs/synthese/sources.md, fiche 5 ; réponses du porteur du 30/11/2026 (page de l'Assemblée jusqu'à la 14e
// législature, puis les données ouvertes ; année parlementaire ; section dans G1 et G2 ; corrections publiées).
// Indicateur HI (backend/indicateurs/historique49.py) et liste /api/historique-49 (législatures 1 à 14).
// Filtres dans l'adresse, étiquettes retirables au-dessus de la liste (modèle : page G4).
import type { RouteLocationRaw } from 'vue-router'

const props = defineProps<{ quoi: 'engagements' | 'motions' }>()

interface MotionH { date_depot: string; date_vote: string | null; majorite_requise: number | null; voix_pour: number | null; adoptee: boolean }
interface FaitH {
  alinea: 2 | 3; legislature: number; annee_parlementaire: string; date: string; gouvernement: string; texte: string
  auteurs: string; budgetaire: boolean | null; motions: MotionH[]; corrige: boolean; url: string
}

const { data: parAnnee, error: e1 } = await useIndicateur('HI', 'annee_parlementaire')
const { data: parLeg, error: e2 } = await useIndicateur('HI', 'legislature')
// nom de cache dans une constante : écrit en ligne, gitleaks le prenait pour une clé d'API (miroir du 01/12/2026)
const CACHE_FAITS = 'faits-depuis-1958'
const { data: faits, error: e3 } = await useFetch<FaitH[]>('/api/historique-49', { key: CACHE_FAITS })
exigerDonnees(e1, e2, e3)

// Législatures de la Ve République (dates de l'Assemblée nationale) : libellés du tableau
const ANNEES_LEG: Record<string, string> = {
  1: '1958-1962', 2: '1962-1967', 3: '1967-1968', 4: '1968-1973', 5: '1973-1978', 6: '1978-1981', 7: '1981-1986',
  8: '1986-1988', 9: '1988-1993', 10: '1993-1997', 11: '1997-2002', 12: '2002-2007', 13: '2007-2012',
  14: '2012-2017', 15: '2017-2022', 16: '2022-2024', 17: 'depuis 2024',
}
const PREMIERE_OUVERTE = 15
const ordinal = (l: string) => (l === '1' ? '1re' : `${l}e`)
const BASE = props.quoi === 'engagements' ? '/indicateurs/49-3' : '/indicateurs/motions-de-censure'
const n = (r: typeof parAnnee.value, p: string, v: string) => r?.valeurs.find(x => x.periode === p && x.ventilation === v)?.numerateur ?? 0
const incomplet = (r: typeof parAnnee.value, p: string) => !!r?.valeurs.find(x => x.periode === p)?.incomplet

// Toutes les années parlementaires de 1958-1959 à la dernière calculée, même sans engagement (axe régulier)
const annees = computed(() => {
  const fin = Math.max(1958, ...(parAnnee.value?.valeurs ?? []).map(x => Number(x.periode.slice(0, 4))))
  return Array.from({ length: fin - 1958 + 1 }, (_, i) => `${1958 + i}-${1959 + i}`)
})
const legislatures = Object.keys(ANNEES_LEG)
const SERIES = props.quoi === 'engagements'
  ? [{ v: 'engagements_budgetaires', nom: 'Textes budgétaires', couleur: 'principale' as const },
     { v: 'engagements_autres', nom: 'Autres textes', couleur: 'secondaire' as const }]
  : [{ v: 'motions_alinea_2', nom: 'Spontanées (alinéa 2)', couleur: 'principale' as const },
     { v: 'motions_alinea_3', nom: 'Après un 49.3 (alinéa 3)', couleur: 'secondaire' as const }]
const series = computed(() => SERIES.map(s => ({ nom: s.nom, couleur: s.couleur, valeurs: annees.value.map(a => n(parAnnee.value, a, s.v)) })))
const totalLeg = (l: string) => SERIES.reduce((t, s) => t + n(parLeg.value, l, s.v), 0)
const somme = (v: string) => legislatures.reduce((t, l) => t + n(parLeg.value, l, v), 0)
const REPERES = [{ categorie: '2008-2009', libelle: 'Révision de 2008' }]

// ---------- Filtres de la liste (législatures 1 à 14) ----------
type Type = 'budgetaire' | 'autres' | '2' | '3' | 'adoptee'
interface Filtres { annee?: string; legislature?: string; type?: Type }
const TYPES: Record<Type, string> = { budgetaire: 'textes budgétaires', autres: 'autres textes', 2: 'motions spontanées', 3: 'motions après un 49.3', adoptee: 'motions adoptées' }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: annees.value.includes(q('annee') ?? '') ? q('annee') : undefined,
  legislature: legislatures.includes(q('legislature') ?? '') ? q('legislature') : undefined,
  type: (Object.keys(TYPES) as Type[]).find(t => t === q('type')),
}))
const vers = (f: Filtres): RouteLocationRaw => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#liste-1958' })
const actifs = computed(() => {
  const f = filtres.value
  const res: { nom: string; sans: Filtres }[] = []
  if (f.legislature) res.push({ nom: `${ordinal(f.legislature)} législature`, sans: { ...f, legislature: undefined } })
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.type) res.push({ nom: TYPES[f.type], sans: { ...f, type: undefined } })
  return res
})

// Une ligne par engagement (G1) ou par motion (G2), mêmes règles que le calcul : année du dépôt pour une motion
interface Ligne { cle: string; fait: FaitH; date: string; motion?: MotionH; alinea: 2 | 3 }
const lignes = computed<Ligne[]>(() => {
  const fs = faits.value ?? []
  if (props.quoi === 'engagements') return fs.filter(f => f.alinea === 3).map(f => ({ cle: `${f.url}${f.date}${f.texte}`, fait: f, date: f.date, alinea: 3 }))
  return fs.flatMap(f => f.motions.map((m, i) => ({ cle: `${f.date}${f.texte}${i}`, fait: f, date: m.date_depot, motion: m, alinea: f.alinea })))
    .sort((a, b) => b.date.localeCompare(a.date))
})
const anneeParl = (iso: string) => { const a = Number(iso.slice(0, 4)); return Number(iso.slice(5, 7)) >= 10 ? `${a}-${a + 1}` : `${a - 1}-${a}` }
const retenue = (l: Ligne) => {
  const f = filtres.value
  if (f.legislature && String(l.fait.legislature) !== f.legislature) return false
  if (f.annee && anneeParl(l.date) !== f.annee) return false
  if (f.type === 'budgetaire' || f.type === 'autres') return l.fait.budgetaire === (f.type === 'budgetaire')
  if (f.type === '2' || f.type === '3') return String(l.alinea) === f.type
  if (f.type === 'adoptee') return !!l.motion?.adoptee
  return true
}
const liste = computed(() => lignes.value.filter(retenue))
// Filtre qui ne porte que sur les données ouvertes (15e législature et suivantes) : la liste est sur leurs pages
const horsListe = computed(() => (filtres.value.legislature && Number(filtres.value.legislature) >= PREMIERE_OUVERTE)
  || (filtres.value.annee && Number(filtres.value.annee.slice(0, 4)) >= 2017))
const choisir = (a: string) => navigateTo(vers({ annee: a }))
const lienLeg = (l: string, type?: Type): RouteLocationRaw | string =>
  Number(l) >= PREMIERE_OUVERTE ? `${BASE}/${l}` : vers({ legislature: l, type })
const quoiLien = (l: string) => Number(l) >= PREMIERE_OUVERTE ? 'voir la législature' : 'filtrer la liste'
const TYPE_SERIE: Record<string, Type> = { engagements_budgetaires: 'budgetaire', engagements_autres: 'autres', motions_alinea_2: '2', motions_alinea_3: '3' }
const unite = props.quoi === 'engagements' ? 'engagement' : 'motion'
const vote = (m: MotionH) => m.voix_pour == null ? 'pas de vote'
  : `${nombreFr(m.voix_pour)} voix pour, ${nombreFr(m.majorite_requise ?? 0)} requises${m.adoptee ? ' : adoptée' : ''}`
</script>

<template>
  <section aria-labelledby="depuis-1958">
    <h2 id="depuis-1958">Depuis 1958</h2>
    <p>De la 1re à la 14e législature (1958-2017), les chiffres viennent de la liste que tient l'Assemblée nationale
      sur son site&nbsp;; à partir de la 15e, des mêmes données ouvertes que plus haut. Depuis la
      révision constitutionnelle du 23 juillet 2008, le Gouvernement ne peut
      engager sa responsabilité que sur les textes budgétaires et sur un autre texte par session&nbsp;: les périodes
      ne se comparent pas sans ce repère.</p>
    <p class="invite">Cliquez sur une barre, ou sur un nombre du tableau, pour filtrer la liste.</p>
    <GraphiqueBarres :titre="`${quoi === 'engagements' ? 'Engagements 49.3' : 'Motions de censure déposées'} par année parlementaire, depuis 1958`"
      :categories="annees" :series="series" :reperes="REPERES" cliquable @choisir="choisir" />
    <p class="source">Année parlementaire&nbsp;: d'octobre à septembre. Ligne tiretée&nbsp;: révision constitutionnelle de
      2008. L'année {{ annees.at(-1) }} est en cours.</p>

    <TableauDefilant id="donnees-1958" :libelle="`${quoi === 'engagements' ? 'Engagements' : 'Motions'} par législature depuis 1958`">
      <caption>{{ quoi === 'engagements' ? 'Engagements 49.3' : 'Motions de censure' }} par législature, depuis 1958</caption>
      <thead><tr><th>Législature</th>
        <th v-for="s in SERIES" :key="s.v" class="nombre">{{ s.nom }}</th><th class="nombre">Total</th>
        <th v-if="quoi === 'motions'" class="nombre">Adoptées</th></tr></thead>
      <tbody>
        <tr v-for="l in legislatures" :key="l">
          <td>{{ ordinal(l) }} ({{ ANNEES_LEG[l] }})<span v-if="incomplet(parLeg, l)" class="source"> (en cours)</span></td>
          <td v-for="s in SERIES" :key="s.v" class="nombre"><LienNombre :n="n(parLeg, l, s.v)"
            :to="lienLeg(l, TYPE_SERIE[s.v])"
            :quoi="quoiLien(l)" /></td>
          <td class="nombre"><LienNombre :n="totalLeg(l)" :to="lienLeg(l)" :quoi="quoiLien(l)" /></td>
          <td v-if="quoi === 'motions'" class="nombre"><LienNombre :n="n(parLeg, l, 'motions_adoptees')" :to="lienLeg(l, 'adoptee')" :quoi="quoiLien(l)" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 1958</th>
        <td v-for="s in SERIES" :key="s.v" class="nombre">{{ nombreFr(somme(s.v)) }}</td>
        <td class="nombre">{{ nombreFr(SERIES.reduce((t, s) => t + somme(s.v), 0)) }}</td>
        <td v-if="quoi === 'motions'" class="nombre">{{ somme('motions_adoptees') }}</td></tr></tfoot>
    </TableauDefilant>

    <h3 id="liste-1958">{{ quoi === 'engagements' ? 'Engagements' : 'Motions' }} de la 1re à la 14e législature</h3>
    <p>Du plus récent au plus ancien, tels que l'Assemblée les écrit. Pour la 15e législature et les suivantes, la liste
      est dans la page de chaque législature&nbsp;:
      <NuxtLink :to="`${BASE}/15`">15e</NuxtLink>, <NuxtLink :to="`${BASE}/16`">16e</NuxtLink>,
      <NuxtLink :to="`${BASE}/17`">17e</NuxtLink>.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} {{ pl(liste.length, unite) }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <p v-if="!liste.length" class="source">
      <template v-if="horsListe">À partir de la 15e législature, la liste est dans la page de chaque législature (liens ci-dessus).</template>
      <template v-else>Aucun élément ne correspond à ces filtres.</template></p>
    <TableauDefilant v-else class="large" :libelle="`${quoi === 'engagements' ? 'Engagements' : 'Motions'} de 1958 à 2017`">
      <thead v-if="quoi === 'engagements'"><tr><th>Date</th><th>Gouvernement</th><th>Type de texte</th><th>Texte et lecture</th><th>Motions</th><th>Source</th></tr></thead>
      <thead v-else><tr><th>Dépôt</th><th>Type</th><th>Objet ou texte</th><th>Gouvernement</th><th>Vote</th><th>Source</th></tr></thead>
      <tbody>
        <tr v-for="l in liste" :key="l.cle">
          <td class="date">{{ dateCourte(l.date) }}<span v-if="l.fait.corrige && l.date === l.fait.date" class="source"> (date corrigée, voir les <NuxtLink to="/sources-et-corrections">corrections</NuxtLink>)</span></td>
          <template v-if="quoi === 'engagements'">
            <td>{{ l.fait.gouvernement }}</td>
            <td :class="l.fait.budgetaire ? 'serie-principale' : 'serie-secondaire'" class="type-texte"><span class="pastille-serie" aria-hidden="true" />{{ l.fait.budgetaire ? 'Budgétaire' : 'Autre texte' }}</td>
            <td>{{ l.fait.texte }}</td>
            <td><template v-if="!l.fait.motions.length">aucune</template>
              <template v-for="(m, i) in l.fait.motions" :key="i"><template v-if="i">&nbsp;; </template>{{ vote(m) }}</template></td>
          </template>
          <template v-else>
            <td>{{ l.alinea === 3 ? 'Après un 49.3 (al. 3)' : 'Spontanée (al. 2)' }}</td>
            <td>{{ l.fait.texte }}<span v-if="l.fait.auteurs" class="source"> — {{ l.fait.auteurs }}</span></td>
            <td>{{ l.fait.gouvernement }}</td>
            <td>{{ vote(l.motion!) }}</td>
          </template>
          <td><a :href="l.fait.url" rel="external">Assemblée nationale</a></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Liste de 1958 à 2017&nbsp;: <a href="/api/export/historique-49.csv">télécharger (CSV)</a>.
      Série par année et par législature&nbsp;: <a href="/api/export/indicateurs/HI.csv">télécharger (CSV)</a>.
      <NuxtLink to="/methode/49-3-et-motions-depuis-1958">Comment ces chiffres sont produits</NuxtLink>.</p>
  </section>
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
