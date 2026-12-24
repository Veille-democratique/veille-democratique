<script setup lang="ts">
// Encadré en tête de chaque page d'indicateur (refonte de la partie analyse, 04/12/2026 ;
// docs/synthese/refonte-analyse.md, réponse 3) : ce que mesure la série, ce qu'elle ne mesure pas, ce qui peut la
// faire varier, au même niveau ; le sens de la série et, s'il y a lieu, la règle de droit qui en change la lecture.
// Même source que la vue d'ensemble (shared/utils/mesures.ts). Remplace l'encadré des prédictions (29/11/2026).
import { LIBELLE_SENS, mesureDe } from '#shared/utils/mesures'

const props = defineProps<{ code: string }>()
const m = computed(() => mesureDe(props.code))
const titre = `mesure-${props.code}`
</script>

<template>
  <section v-if="m" class="mesure-indicateur" :aria-labelledby="titre">
    <h2 :id="titre" class="titre-mesure">Ce que mesure cette série</h2>
    <p class="sens">{{ LIBELLE_SENS[m.sens] }}.</p>
    <dl>
      <dt>Elle mesure</dt>
      <dd>{{ m.mesure }}.</dd>
      <dt>Elle ne mesure pas</dt>
      <dd>{{ m.neMesurePas }}.</dd>
      <dt>Ce qui peut la faire varier</dt>
      <dd>{{ m.variations.join(' ; ') }}.</dd>
      <template v-if="m.regle">
        <dt>Règle à connaître</dt>
        <dd>{{ m.regle }}.</dd>
      </template>
      <template v-if="m.repere">
        <dt>Repère</dt>
        <dd>{{ m.repere }}.</dd>
      </template>
      <template v-if="m.bilan">
        <dt>Quand la lire</dt>
        <dd>{{ m.bilan }}.</dd>
      </template>
    </dl>
    <p class="source"><NuxtLink to="/synthese">Toutes les séries&nbsp;: vue d'ensemble</NuxtLink>.</p>
  </section>
</template>

<style scoped>
.mesure-indicateur { max-width: 50rem; border: 1px solid var(--bordure); border-radius: .4rem; padding: .6rem 1rem; margin: 1rem 0 1.2rem; }
.titre-mesure { font-size: 1rem; margin: 0 0 .3rem; }
.sens { margin: 0 0 .4rem; color: var(--encre-douce); }
dl { margin: 0; }
dt { font-weight: 600; margin-top: .4rem; }
dd { margin: 0; }
dd::first-letter { text-transform: uppercase; }
</style>
