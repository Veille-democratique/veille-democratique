<script setup lang="ts">
// Prédictions écrites avant les données, en tête de chaque page d'indicateur (décision du porteur du 29/11/2026,
// docs/synthese/etude.md § 7, question 3) : même source que la page /synthese (shared/utils/predictions.ts).
import { VERSION_PREDICTIONS, predictionDe, signeDe } from '#shared/utils/predictions'

const props = defineProps<{ code: string }>()
const p = computed(() => predictionDe(props.code))
const signe = computed(() => p.value ? signeDe(p.value.signe) : null)
const titre = `predictions-${props.code}`
// Phrase de comparaison de la synthèse (phase C, 29/11/2026) : même calcul que la carte de /synthese
const { cartes } = await useCartesSynthese([props.code])
const observe = computed(() => cartes.value[props.code]?.constat ?? '')
const mesure = computed(() => cartes.value[props.code]?.mesure ?? '')
// Vue Sénat d'une liste de mots (épreuve du 02/12/2026) : la phrase « Observé » est celle de la synthèse, qui ne
// lit que l'Assemblée ; on le dit, plutôt que de laisser croire à des chiffres du Sénat.
const { senat } = useChambre()
</script>

<template>
  <section v-if="p && signe" class="predictions" :aria-labelledby="titre">
    <h2 :id="titre" class="titre-predictions">Ce qu'on devrait observer</h2>
    <p class="question">{{ signe.titre }}&nbsp;: {{ signe.question }}</p>
    <dl>
      <dt>Si le pouvoir glisse vers l'autoritarisme</dt>
      <dd>{{ p.siGlissement }}.</dd>
      <dt>Sinon</dt>
      <dd>{{ p.sinon }}.</dd>
      <dt>Ce qui peut faire varier la série</dt>
      <dd>{{ p.confondants.join(' ; ') }}.</dd>
      <template v-if="observe">
        <dt>Observé</dt>
        <dd>{{ mesure }}.<br>{{ observe }}<template v-if="senat"><br>Ces chiffres sont ceux de l'Assemblée
          nationale, comme sur la page de synthèse&nbsp;; ceux du Sénat sont dans la série ci-dessous.</template></dd>
      </template>
    </dl>
    <p class="source">Prédictions écrites avant de lire les données nouvelles (version {{ VERSION_PREDICTIONS.version }}
      du {{ dateFr(VERSION_PREDICTIONS.date) }}). Le site ne conclut pas&nbsp;: comparez-les à ce qui est observé et à la série ci-dessous.
      <NuxtLink :to="`/synthese#${p.signe.toLowerCase()}`">Tous les indicateurs de ce signe</NuxtLink>.</p>
  </section>
</template>

<style scoped>
.predictions { max-width: 50rem; border: 1px solid var(--bordure); border-radius: .4rem; padding: .6rem 1rem; margin: 0 0 1.2rem; }
.titre-predictions { font-size: 1rem; margin: 0 0 .3rem; }
.question { margin: 0 0 .4rem; color: var(--encre-douce); }
dl { margin: 0; }
dt { font-weight: 600; margin-top: .4rem; }
dd { margin: 0; }
dd::first-letter { text-transform: uppercase; }
</style>
