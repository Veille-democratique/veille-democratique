<script setup lang="ts">
// Filtres des extraits (pages L7 et expression) : filtres appliqués en étiquettes retirables, « Tout afficher »,
// boutons de classe comptés parmi les extraits qui passent les autres filtres (relecture du 20/11/2026).
import type { RouteLocationRaw } from 'vue-router'
import type { Classe } from '~/utils/listes'
import type { FiltresExtraits } from '~/composables/useFiltresExtraits'

defineProps<{
  filtres: FiltresExtraits
  actifs: { nom: string; sans: FiltresExtraits }[]
  comptes: Record<Classe, number>
  vers: (f: FiltresExtraits) => RouteLocationRaw
}>()
</script>

<template>
  <p class="source">Chaque nombre des tableaux mène aux extraits qu'il compte.</p>
  <div v-if="actifs.length" class="filtres-actifs" role="group" aria-label="Filtres appliqués">
    <span>Filtres&nbsp;:</span>
    <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
      {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
    <NuxtLink :to="vers({})">Tout afficher</NuxtLink>
  </div>
  <FiltreClasses :model-value="filtres.classe ?? ''" :comptes="comptes" :lien="c => vers({ ...filtres, classe: c || undefined })" />
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
