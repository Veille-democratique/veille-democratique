<script setup lang="ts">
// Liste des indicateurs d'une rubrique (jalon 4, lot 2) : nom, ce qu'il mesure en une phrase, chiffre clé
// éventuel (emplacement nommé par le code public, par exemple #G1), lien vers la page.
import { indicateursDeRubrique, type Rubrique } from '#shared/utils/indicateurs'

const props = defineProps<{ rubrique: Rubrique }>()
const liste = computed(() => indicateursDeRubrique(props.rubrique))
</script>

<template>
  <ul class="indicateurs">
    <li v-for="i in liste" :key="i.code" class="carte">
      <h2><NuxtLink :to="i.page">{{ i.nom }}</NuxtLink></h2>
      <p class="chiffre" v-if="$slots[i.code]"><slot :name="i.code" /></p>
      <p>{{ i.resume }}</p>
    </li>
  </ul>
</template>

<style scoped>
.indicateurs { list-style: none; padding: 0; display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr));
  margin-top: 1.5rem; }
.indicateurs h2 { margin: 0 0 .4rem; font-size: 1.15rem; }
.chiffre { margin: 0 0 .4rem; }
.indicateurs p:last-child { margin-bottom: 0; color: var(--encre-douce); }
</style>
