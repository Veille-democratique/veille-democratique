<script setup lang="ts">
// Nombre d'un tableau qui mène aux extraits qu'il compte (relecture du porteur du 20/11/2026) ; zéro reste du texte.
import type { RouteLocationRaw } from 'vue-router'
defineProps<{ n: number; to: RouteLocationRaw }>()
</script>

<template>
  <NuxtLink v-if="n > 0" :to="to" :aria-label="`${n.toLocaleString('fr-FR')}\u00a0: voir les extraits`">{{ n.toLocaleString('fr-FR') }}</NuxtLink>
  <span v-else>0</span>
</template>
