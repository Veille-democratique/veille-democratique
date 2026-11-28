<script setup lang="ts">
// Thèmes attribués par le Sénat à une loi (data.senat.fr) : étiquettes neutres, liées à la page du thème.
import type { ThemeSenat } from '~/composables/useObservatoire'

defineProps<{ themes: ThemeSenat[] }>()
</script>

<template>
  <span v-if="themes.length" class="etiquettes" aria-label="Thèmes attribués par le Sénat">
    <NuxtLink v-for="t in themes" :key="t.slug" :to="`/themes/${t.slug}`" class="etiquette">{{ t.libelle }}</NuxtLink>
  </span>
</template>

<style scoped>
.etiquettes { display: flex; flex-wrap: wrap; gap: .25rem; margin-top: .3rem; }
.etiquette { font-size: .75rem; line-height: 1.3; padding: .05rem .45rem; border: 1px solid var(--bordure); border-radius: .4rem;
  background: var(--fond-doux); color: var(--encre-douce); text-decoration: none; white-space: nowrap; }
.etiquette:hover, .etiquette:focus-visible { color: var(--accent); border-color: var(--accent); }
</style>
