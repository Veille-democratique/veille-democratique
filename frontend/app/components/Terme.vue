<script setup lang="ts">
// Terme du glossaire dans un texte : lien souligné en pointillés vers sa définition, infobulle avec la
// définition courte (au survol ; sur mobile, le lien mène à la page).
const props = defineProps<{ slug: string }>()
const t = termeParSlug(props.slug)
</script>

<template>
  <NuxtLink v-if="t" :to="`/glossaire/${t.slug}`" class="terme" :title="t.court"><slot>{{ t.terme }}</slot></NuxtLink>
  <span v-else><slot /></span>
</template>

<style scoped>
.terme { color: inherit; text-decoration: underline dotted; text-underline-offset: .2em; text-decoration-thickness: 1px; }
.terme:hover { color: var(--accent); }
</style>
