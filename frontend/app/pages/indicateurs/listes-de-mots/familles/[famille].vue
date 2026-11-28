<script setup lang="ts">
// Page d'une famille de termes (L6 ; audit des pages Débats, réponse 3 du porteur du 27/11/2026) : en-tête commun,
// parts de chaque terme par année, emplois pour un million de mots, tableau sourcé, puis le classement des occurrences.
// Les extraits sont sur la page de chaque terme.
import type { Contexte, FamilleL6 as Famille } from '~/utils/listes'

type L6 = Contexte & { seuil_famille: number; seuil_terme: number; familles: Famille[] }
const route = useRoute()
const { senat, requete, t, lien } = useChambre()
const { data, error } = await useFetch<L6>('/api/listes/familles', {
  key: computed(() => `listes-l6-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
const f = computed(() => data.value?.familles.find(x => x.slug === route.params.famille) ?? null)
if (data.value && !f.value) throw createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
const n = (x: number) => x.toLocaleString('fr-FR')
const titre = (x: Famille) => x.famille.charAt(0).toUpperCase() + x.famille.slice(1)
const autres = computed(() => (data.value?.familles ?? []).filter(x => x.slug !== f.value?.slug))

useSeoMeta({
  title: () => f.value ? `Famille «\u00a0${f.value.famille}\u00a0»${senat.value ? ' (Sénat)' : ''}` : 'Famille de termes',
  description: () => f.value
    ? `Part de chaque terme de la famille «\u00a0${f.value.famille}\u00a0» (${f.value.termes.slice(0, 4).map(x => x.expression).join(', ')}…), par année, dans les débats ${t.value.de} depuis 2017.`
    : '',
})
</script>

<template>
  <div v-if="data && f">
    <FilAriane>
      <NuxtLink :to="lien('/indicateurs/listes-de-mots/familles')">Familles de termes</NuxtLink> ›
      <span aria-current="page">{{ titre(f) }}</span>
    </FilAriane>
    <EnTeteListe :titre="`Famille « ${f.famille} »`" :date="data.import">
      Depuis juin 2017, les {{ f.termes.length }} termes de la famille ont été employés <strong>{{ n(f.emploi) }}</strong>
      fois dans {{ t.hemicycle }}, dont {{ n(f.gouvernement) }} par un membre du Gouvernement, et mis à distance
      {{ n(f.mise_a_distance) }} fois.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque passage est classé par un
        modèle d'intelligence artificielle. Les parts ne sont données que si la famille
        compte au moins {{ data.seuil_famille }} emplois dans l'année, et pour les termes d'au moins
        {{ data.seuil_terme }} emplois sur toute la période&nbsp;; sinon, le nombre d'emplois est donné entre
        parenthèses. <NuxtLink to="/methodologie/listes-de-mots#indicateurs">Méthode</NuxtLink>.</template>
      <template #comment-lire><LignesCommentLireFamilles /></template>
    </EnTeteListe>

    <h2 id="parts">Part de chaque terme, par année</h2>
    <FamilleTermes :f="f" :seuil-famille="data.seuil_famille" :seuil-terme="data.seuil_terme" />
    <p class="source">2017 et l'année en cours sont incomplètes.</p>

    <h2 id="classement">Fiabilité du classement</h2>
    <p>Occurrences classées par le modèle&nbsp;: {{ n(f.emploi) }} emplois, {{ n(f.mise_a_distance) }} mises à distance,
      {{ n(f.hors_sujet) }} hors sujet<template v-if="f.indecis">, {{ f.indecis }} {{ pl(f.indecis, 'indécis', 'indécis') }}</template>.
      Seuls les emplois sont comptés&nbsp;; les extraits de chaque terme, avec leur classement, sont sur sa page.</p>

    <nav class="autres" aria-label="Autres familles">
      <span>Autres familles&nbsp;:</span>
      <NuxtLink v-for="x in autres" :key="x.slug" :to="lien(`/indicateurs/listes-de-mots/familles/${x.slug}`)">{{ titre(x) }}</NuxtLink>
    </nav>
    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.autres { display: flex; flex-wrap: wrap; gap: .4rem 1.2rem; margin: 2rem 0 1rem; }
</style>
