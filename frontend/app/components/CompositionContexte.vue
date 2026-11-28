<script setup lang="ts">
// Composition de l'Assemblée à côté du graphique, sans commentaire (cadrage 3.1), sur les trois indicateurs
// (décisions du porteur du 05/11/2026) : repliée par défaut, sur ordinateur comme sur téléphone. Seules la date
// et la bande de couleur sont visibles ; un clic fait apparaître le tableau « groupe | députés ».
// Le détail reste dans le HTML servi (référencement, lecteurs d'écran).
const props = defineProps<{ date?: string }>()
const date = computed(() => props.date)
const { data: groupes, error } = await useComposition(date)
const total = computed(() => (groupes.value ?? []).reduce((n, g) => n + g.effectif, 0))
</script>

<template>
  <details v-if="date && groupes?.length" class="composition-contexte">
    <summary>
      <span class="titre">Composition de l'Assemblée au {{ dateFr(date) }} ({{ total }} députés)</span>
      <span class="barre" aria-hidden="true">
        <span v-for="g in groupes" :key="g.uid" :style="{ flexGrow: g.effectif, background: g.couleur || '#999' }" :title="`${typo(g.libelle)} : ${g.effectif}`" />
      </span>
      <span class="aide">Détail par groupe</span>
    </summary>
    <CompositionBarre :groupes="groupes" :date="date" sans-legende sans-barre />
    <p class="source"><NuxtLink :to="`/composition?date=${date}`">Voir la page Composition à cette date</NuxtLink></p>
  </details>
  <p v-else-if="date && error" class="source">Composition de l'Assemblée momentanément indisponible
    (<NuxtLink to="/composition">page Composition</NuxtLink>).</p>
  <p v-else class="source">Choisissez une législature pour afficher la composition de l'Assemblée, ou consultez la page
    <NuxtLink to="/composition">Composition</NuxtLink>.</p>
</template>

<style scoped>
summary { cursor: pointer; list-style: none; display: block; }
summary::-webkit-details-marker { display: none; }
.titre { display: block; font-weight: 600; margin-bottom: .4rem; }
.barre { display: flex; height: 1.4rem; border-radius: .2rem; overflow: hidden; }
.barre span { min-width: 2px; }
.aide { display: block; margin-top: .3rem; font-size: .9rem; color: var(--accent); }
.aide::before { content: "▸ "; }
details[open] .aide::before { content: "▾ "; }
summary:hover .barre, summary:focus-visible .barre { outline: 2px solid var(--accent); outline-offset: 2px; }
</style>
