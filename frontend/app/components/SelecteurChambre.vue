<script setup lang="ts">
// Choix de la chambre des pages des listes de mots (jalon 5, décision du porteur du 22/11/2026 : chiffres séparés,
// au choix du lecteur). Changer de chambre retire les filtres, qui ne valent pas d'une chambre à l'autre.
const route = useRoute()
const { chambre } = useChambre()
const CHOIX = [
  { valeur: 'an', nom: 'Assemblée nationale' },
  { valeur: 'senat', nom: 'Sénat' },
] as const
</script>

<template>
  <nav class="chambres" aria-label="Chambre">
    <NuxtLink v-for="c in CHOIX" :key="c.valeur" :to="{ path: route.path, query: c.valeur === 'senat' ? { chambre: 'senat' } : {} }"
      class="choix" :aria-current="chambre === c.valeur ? 'page' : undefined">{{ c.nom }}</NuxtLink>
  </nav>
</template>

<style scoped>
.chambres { display: flex; flex-wrap: wrap; gap: .4rem; margin: .8rem 0 1rem; }
.choix {
  font-size: .95rem; padding: .3rem .8rem; border: 1px solid var(--bordure); border-radius: .4rem;
  background: var(--fond); color: var(--encre); text-decoration: none; min-height: 2.25rem;
  display: inline-flex; align-items: center;
}
.choix:hover { border-color: var(--accent); }
.choix[aria-current='page'] { background: var(--accent-clair); border-color: var(--accent); color: var(--accent); font-weight: 600; }
</style>
