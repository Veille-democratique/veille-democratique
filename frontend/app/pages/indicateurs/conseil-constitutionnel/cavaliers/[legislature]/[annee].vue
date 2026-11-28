<script setup lang="ts">
// C5, niveau année : décisions d'une année parlementaire (dans la législature) avec au moins un article censuré
// comme cavalier ou pour la règle de l'entonnoir (demande du porteur du 14/11/2026).
import type { DecisionC5 } from '~/composables/useObservatoire'

// 13e à 17e législature (jalon 2) ; année « 2018-2019 » ; une année absente de la législature : 404 (exigerNiveau)
definePageMeta({ validate: route => ['13', '14', '15', '16', '17'].includes(String(route.params.legislature))
  && /^20\d\d-20\d\d$/.test(String(route.params.annee)) })

const BASE = '/indicateurs/conseil-constitutionnel/cavaliers'
const route = useRoute()
const legislature = computed(() => String(route.params.legislature))
const annee = computed(() => String(route.params.annee))
const { data: decisions, error } = await useFetch<DecisionC5[]>('/api/conseil-constitutionnel/cavaliers', {
  query: { legislature, annee }, key: computed(() => `cavaliers-${legislature.value}-${annee.value}`),
})
const { data: c5, error: eC5 } = await useIndicateur('C5', 'legislature_annee', v => v.ventilation === 'lois_deferees', 'annees')
exigerDonnees(error, eC5)
exigerNiveau(() => (c5.value?.valeurs ?? []).some(v => v.periode === `${legislature.value}/${annee.value}`), c5)
const titre = computed(() => `Cavaliers et règle de l'entonnoir — ${annee.value} (${legislature.value}e législature)`)
useSeoMeta({ title: titre, description: () => `Décisions du Conseil constitutionnel de l'année parlementaire ${annee.value} censurant des articles comme cavaliers ou pour la règle de l'entonnoir.` })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Cavaliers législatifs</NuxtLink> ›
      <NuxtLink :to="`${BASE}/${legislature}`">{{ legislature }}e législature</NuxtLink> › {{ annee }}
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Décisions DC rendues pendant l'année parlementaire {{ annee }} (octobre à septembre, limitée à la
      {{ legislature }}e législature) qui censurent au moins un article parce qu'il n'avait pas sa place dans la loi ou y
      avait été introduit trop tard. Les articles sont ceux que compte le calcul.</p>
    <ListeCavaliers :decisions="decisions ?? []" :periode="`de l'année ${annee}`" />
  </div>
</template>
