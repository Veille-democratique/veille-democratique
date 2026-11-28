<script setup lang="ts">
// Navigation entre les pages « droits et libertés » (C2 à C5) et leur méthode. Noms en mots, sans code
// (jalon 4, lot 4) : ils viennent du lexique commun (shared/utils/indicateurs.ts).
import { indicateurParCode } from '#shared/utils/indicateurs'

const PAGES = [
  ...['C2', 'C3', 'C4', 'C5'].map(c => indicateurParCode(c)!).map(i => ({ to: i.page!, nom: i.nom })),
  { to: '/methodologie/droits-et-libertes', nom: 'Question étudiée et méthode' },
]
const route = useRoute()
</script>

<template>
  <nav class="sous-menu" aria-label="Pages sur les droits et libertés">
    <NuxtLink v-for="p in PAGES" :key="p.to" :to="p.to" :aria-current="route.path === p.to ? 'page' : undefined">{{ p.nom }}</NuxtLink>
  </nav>
</template>

<style scoped>
.sous-menu { display: flex; flex-wrap: wrap; gap: .4rem .6rem; margin: .4rem 0 1rem; font-size: .9rem; }
.sous-menu a { padding: .2rem .6rem; border: 1px solid var(--bordure); border-radius: .4rem; text-decoration: none; }
.sous-menu a[aria-current="page"] { background: var(--accent-clair); font-weight: 600; }
/* Téléphone : une seule ligne qui défile, pour que la réponse reste visible sans faire défiler la page (lot 7) */
@media (max-width: 40rem) {
  .sous-menu { flex-wrap: nowrap; overflow-x: auto; padding-bottom: .3rem; scrollbar-width: thin; }
  .sous-menu a { white-space: nowrap; flex: none; }
}
</style>
