<script setup lang="ts">
// Fil d'Ariane commun (jalon 4, demande du porteur du 22/11/2026 : toujours un fil pour remonter d'un niveau).
// Accueil › rubrique du menu (déduite de l'adresse) › niveaux propres à la page (contenu du composant) ou, à défaut,
// nom de la page (`page`). Sur une page de rubrique, la rubrique est le dernier élément, sans lien.
import { MENU, entreeDuChemin } from '#shared/utils/indicateurs'

defineProps<{ page?: string }>()
const route = useRoute()
const entree = computed(() => MENU.find(m => m.cle === entreeDuChemin(route.path)) ?? null)
const surRubrique = computed(() => entree.value?.chemin === route.path)
// Rubrique Débats : le lien garde la chambre choisie (?chambre=senat), comme les liens entre pages des listes
const versRubrique = computed(() => entree.value?.cle === 'D' && route.query.chambre === 'senat'
  ? { path: entree.value.chemin, query: { chambre: 'senat' } } : entree.value?.chemin ?? '/')
</script>

<template>
  <nav class="fil-ariane" aria-label="Fil d'Ariane">
    <NuxtLink to="/">Accueil</NuxtLink>
    <template v-if="entree"> ›
      <span v-if="surRubrique" aria-current="page">{{ entree.libelle }}</span>
      <NuxtLink v-else :to="versRubrique">{{ entree.libelle }}</NuxtLink>
    </template>
    <template v-if="$slots.default"> › <slot /></template>
    <template v-else-if="page"> › <span aria-current="page">{{ page }}</span></template>
  </nav>
</template>
