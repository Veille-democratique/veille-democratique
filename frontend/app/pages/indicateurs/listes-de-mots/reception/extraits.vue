<script setup lang="ts">
// D4 : extraits comptés par un nombre de la page Réception en séance (adresse stable :
// ?liste=…&leg=…&reaction=applaudissements|protestations&page=…). Chaque nombre mène aux extraits qu'il compte,
// la note de réaction lue par la règle est mise en évidence (porteur, 26/11/2026 : remonter à la source).
import type { Contexte, Extrait } from '~/utils/listes'

type Reaction = 'applaudissements' | 'protestations'
interface Reponse extends Contexte {
  liste: { liste: string; code: string; adresse: string; intitule: string; famille: boolean; slug: string }
  legislature: number; emplois: number; reaction: Reaction; total: number; page: number; par_page: number
  occurrences: (Extrait & { reaction: [number, number] | null })[]
}
const NOMS: Record<Reaction, string> = {
  applaudissements: "suivis d'applaudissements",
  protestations: 'suivis de protestations ou exclamations',
}

const route = useRoute()
const q = (k: string) => String(route.query[k] ?? '')
const page = computed(() => Math.max(1, Number.parseInt(q('page') || '1', 10) || 1))
const requete = computed(() => ({ liste: q('liste'), leg: q('leg'), reaction: q('reaction'), page: page.value }))
const { data, error } = await useFetch<Reponse>('/api/listes/reception/extraits', {
  key: computed(() => `listes-reception-extraits-${requete.value.liste}-${requete.value.leg}-${requete.value.reaction}-${page.value}`),
  query: requete,
})
// Liste ou réaction inconnue : page introuvable
if (error.value?.statusCode === 404) throw createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
exigerDonnees(error)

const nom = computed(() => {
  const l = data.value?.liste
  return l ? (l.famille ? `famille « ${l.intitule} »` : l.intitule) : ''
})
const pageListe = computed(() => {
  const l = data.value?.liste
  return l?.famille ? `/indicateurs/listes-de-mots/familles/${l.slug}` : `/indicateurs/listes-de-mots/${l?.adresse ?? ''}`
})
const vers = (reaction: Reaction, p = 1) => ({
  path: '/indicateurs/listes-de-mots/reception/extraits',
  query: { liste: q('liste'), leg: q('leg'), reaction, ...(p > 1 ? { page: p } : {}) },
})
const autre = computed<Reaction>(() => data.value?.reaction === 'applaudissements' ? 'protestations' : 'applaudissements')
const pages = computed(() => data.value ? Math.max(1, Math.ceil(data.value.total / data.value.par_page)) : 1)
const n = (x: number) => x.toLocaleString('fr-FR')

useSeoMeta({
  title: () => data.value ? `Emplois ${NOMS[data.value.reaction]} — ${nom.value}, ${data.value.legislature}e législature` : 'Réception en séance',
  description: () => data.value
    ? `Extraits des comptes rendus de l'Assemblée nationale où un emploi de la liste ${nom.value} est ${NOMS[data.value.reaction].replace('suivis', 'suivi')}, ${data.value.legislature}e législature.`
    : '',
  robots: 'noindex, follow',
})
// Canonique : le chemin seul (app.vue) ne désigne aucun extrait ; on garde la liste, la législature et la réaction,
// sans la page (revue de nuit du 27/11/2026, S2). Unhead ne garde qu'un lien canonique : celui-ci remplace l'autre.
const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
useHead({
  link: [{
    rel: 'canonical',
    href: () => data.value
      ? `${site}/indicateurs/listes-de-mots/reception/extraits?${new URLSearchParams({
        liste: q('liste'), leg: String(data.value.legislature), reaction: data.value.reaction })}`
      : `${site}${route.path}`,
  }],
})
</script>

<template>
  <div v-if="data">
    <FilAriane>
      <NuxtLink to="/indicateurs/listes-de-mots/reception">Réception en séance</NuxtLink> ›
      {{ nom }}, {{ data.legislature }}e législature
    </FilAriane>
    <h1>Emplois {{ NOMS[data.reaction] }}</h1>
    <p class="chapo"><NuxtLink :to="pageListe">{{ nom.charAt(0).toUpperCase() + nom.slice(1) }}</NuxtLink>,
      {{ data.legislature }}e législature, Assemblée nationale&nbsp;: <strong>{{ n(data.total) }}</strong> emplois sur
      {{ n(data.emplois) }} sont {{ NOMS[data.reaction] }}. La note de réaction lue par la règle est soulignée
      dans chaque extrait.</p>
    <p class="source">Voir aussi les emplois <NuxtLink :to="vers(autre)">{{ NOMS[autre] }}</NuxtLink>.
      <NuxtLink to="/methodologie/listes-de-mots#reception">Règle de lecture des notes de réaction</NuxtLink>.</p>

    <h2 id="extraits">Extraits</h2>
    <p class="source">{{ n(data.total) }} {{ data.total > 1 ? 'extraits' : 'extrait' }}, du plus ancien au plus
      récent<template v-if="pages > 1">&nbsp;; page {{ data.page }} sur {{ pages }}</template>.</p>
    <ExtraitListe v-for="o in data.occurrences" :key="o.uid" :o="o" :reaction="o.reaction" />
    <nav v-if="pages > 1" class="pagination" aria-label="Pages des extraits">
      <NuxtLink v-if="data.page > 1" :to="vers(data.reaction, data.page - 1)">‹ page précédente</NuxtLink>
      <span>page {{ data.page }} sur {{ pages }}</span>
      <NuxtLink v-if="data.page < pages" :to="vers(data.reaction, data.page + 1)">page suivante ›</NuxtLink>
    </nav>
    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.pagination { display: flex; gap: 1.5rem; flex-wrap: wrap; margin: 1rem 0; }
</style>
