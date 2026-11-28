<script setup lang="ts">
// Filtre d'une liste par thème du Sénat (premier temps des thèmes, décision du porteur du 06/11/2026) :
// les thèmes proposés sont ceux des lignes de la liste, avec leur nombre.
import type { ThemeSenat } from '~/composables/useObservatoire'

const props = defineProps<{ lignes: { themes: ThemeSenat[] }[] }>()
const modele = defineModel<string>({ default: '' })
const options = computed(() => {
  const n = new Map<string, { libelle: string; nombre: number }>()
  for (const l of props.lignes) for (const t of l.themes) n.set(t.slug, { libelle: t.libelle, nombre: (n.get(t.slug)?.nombre ?? 0) + 1 })
  return [...n.entries()].map(([slug, o]) => ({ slug, ...o })).sort((a, b) => a.libelle.localeCompare(b.libelle, 'fr'))
})
</script>

<template>
  <p v-if="options.length" class="filtre-theme">
    <label>Thème (attribué par le Sénat)&nbsp;:
      <select v-model="modele">
        <option value="">tous ({{ lignes.length }})</option>
        <option v-for="o in options" :key="o.slug" :value="o.slug">{{ o.libelle }} ({{ o.nombre }})</option>
      </select>
    </label>
    <NuxtLink to="/themes" class="source">tous les thèmes</NuxtLink>
  </p>
</template>

<style scoped>
.filtre-theme { display: flex; flex-wrap: wrap; gap: .4rem 1rem; align-items: baseline; margin: .5rem 0; }
select { font: inherit; padding: .2rem .4rem; border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond); color: var(--encre); max-width: 100%; }
</style>
