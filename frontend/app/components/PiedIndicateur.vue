<script setup lang="ts">
// Pied commun des pages d'indicateurs (gabarit du jalon 4, § 3.2) : source, date de calcul, méthode et version,
// export CSV. Code public de l'indicateur (G1, C3…), jamais l'ancien code de travail (§ 3.4).
import type { ResultatsIndicateur } from '~/composables/useObservatoire'
import { indicateurParAncien } from '#shared/utils/indicateurs'

const props = defineProps<{ indicateur: ResultatsIndicateur | null | undefined; donnees: string; csv: string }>()
const code = computed(() => {
  const d = props.indicateur?.definition
  return d ? indicateurParAncien(d.code)?.code ?? '' : ''
})
</script>

<template>
  <p class="source pied-indicateur">
    Source&nbsp;: {{ donnees }}&nbsp;; calcul du {{ indicateur ? dateFr(indicateur.date_calcul) : '' }}.
    <NuxtLink :to="`/methodologie#indicateur-${indicateur?.definition.code}`">Méthode et limites</NuxtLink>
    <template v-if="code"> (indicateur {{ code }}, version {{ indicateur?.definition.version }})</template>.
    <a :href="csv">Télécharger les données (CSV)</a>.
  </p>
</template>
