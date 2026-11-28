<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'
// Raccourcis de navigation sous un graphique : remonter d'un niveau, aller au tableau de détail,
// lire la méthode de l'indicateur. Icônes dessinées (SVG), libellés pour les lecteurs d'écran et infobulles.
defineProps<{
  // Descente sans filtre (page d'un terme de L6, demande du porteur du 21/11/2026) : à gauche de « remonter »
  descendre?: RouteLocationRaw
  descendreLibelle?: string
  parent?: RouteLocationRaw // niveau précédent du fil d'Ariane (absent au premier niveau)
  tableau: string // ancre du tableau de détail, ex. « #detail »
  methode: string // page de méthodologie, ancre de l'indicateur comprise
}>()
</script>

<template>
  <nav class="actions" aria-label="Raccourcis du graphique">
    <NuxtLink v-if="descendre" :to="descendre" class="action" :title="descendreLibelle" :aria-label="descendreLibelle">
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
        <path d="M6 6.5l6 6 6-6M6 12.5l6 6 6-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </NuxtLink>
    <NuxtLink v-if="parent" :to="parent" class="action" title="Remonter au niveau précédent" aria-label="Remonter au niveau précédent">
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
        <path d="M12 19V5M5.5 11.5 12 5l6.5 6.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </NuxtLink>
    <a :href="tableau" class="action" title="Aller au tableau de détail" aria-label="Aller au tableau de détail">
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
        <rect x="3.5" y="4.5" width="17" height="15" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8" />
        <path d="M3.5 9.5h17M3.5 14.5h17M9.5 9.5v10" fill="none" stroke="currentColor" stroke-width="1.6" />
      </svg>
    </a>
    <NuxtLink :to="methode" class="action" title="Comment cet indicateur est calculé (méthodologie)" aria-label="Méthodologie de cet indicateur">
      <!-- Livre ouvert : la méthode publiée, plutôt qu'un « ? » qui évoque une aide générale -->
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
        <path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5v13"
          fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" />
      </svg>
    </NuxtLink>
  </nav>
</template>

<style scoped>
.actions { display: flex; gap: .6rem; margin: .5rem 0 0; }
.action { display: inline-flex; align-items: center; justify-content: center; width: 2.75rem; height: 2.75rem;
  border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond); color: var(--accent); }
.action:hover { background: var(--accent-clair); }
</style>
