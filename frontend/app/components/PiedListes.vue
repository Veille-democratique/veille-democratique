<script setup lang="ts">
// Source et méthode sous chaque page du jalon 3.
import type { Contexte } from '~/utils/listes'

defineProps<{ contexte: Contexte }>()
const { t } = useChambre()
</script>

<template>
  <p class="source pied">Source&nbsp;: {{ t.source }}. Classement automatisé&nbsp;: {{ contexte.modele }},
    consignes {{ contexte.consignes }}&nbsp;; dernier import le {{ dateFr(contexte.import) }}.
    <NuxtLink to="/methodologie/listes-de-mots">Méthode, fiabilité et limites</NuxtLink> ·
    <a href="/api/listes/export/occurrences.csv" download>toutes les occurrences classées (CSV)</a>.</p>
</template>

<style scoped>
.pied { margin-top: 2rem; border-top: 1px solid var(--bordure); padding-top: .6rem; }
</style>
