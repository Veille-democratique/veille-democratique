<script setup lang="ts">
// Composition de l'Assemblée à une date, sans commentaire (cadrage 3.1) ; couleurs publiées par l'AN.
import type { GroupeEffectif } from '~/composables/useObservatoire'

const props = defineProps<{ groupes: GroupeEffectif[]; date: string; sansLegende?: boolean; sansBarre?: boolean }>() // titre ou bande portés par le parent
const total = computed(() => props.groupes.reduce((s, g) => s + g.effectif, 0))
</script>

<template>
  <figure class="composition">
    <figcaption v-if="!sansLegende">Composition de l'Assemblée au {{ dateFr(date) }} ({{ total }} députés)</figcaption>
    <div v-if="!sansBarre" class="barre" role="img" :aria-label="`Composition de l'Assemblée au ${dateFr(date)}`">
      <span v-for="g in groupes" :key="g.uid" :style="{ flexGrow: g.effectif, background: g.couleur || '#999' }"
            :title="`${typo(g.libelle)} : ${g.effectif}`" />
    </div>
    <table>
      <thead><tr><th>Groupe</th><th class="nombre">Députés</th></tr></thead>
      <tbody>
        <tr v-for="g in groupes" :key="g.uid">
          <td><span class="pastille" :style="{ background: g.couleur || '#999' }" /> {{ g.abrege }}
            <span class="source">— {{ typo(g.libelle) }}</span></td>
          <td class="nombre">{{ g.effectif }}</td>
        </tr>
      </tbody>
    </table>
    <p class="source">Source&nbsp;: mandats de groupe datés (AMO30, Assemblée nationale)&nbsp;; couleurs publiées par l'Assemblée.</p>
  </figure>
</template>

<style scoped>
.composition { margin: 0; }
figcaption { font-weight: 600; margin-bottom: .5rem; }
.barre { display: flex; height: 1.4rem; border-radius: .2rem; overflow: hidden; }
.barre span { min-width: 2px; }
.pastille { display: inline-block; width: .8rem; height: .8rem; border-radius: 50%; vertical-align: middle; }
table { font-size: .85rem; }
</style>
