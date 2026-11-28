<script setup lang="ts">
// Ancienne page « Listes de mots », fusionnée dans la rubrique Débats (audit des pages Débats, réponse 1 du porteur
// du 27/11/2026) : redirection permanente, en gardant la chambre choisie (?chambre=senat).
const route = useRoute()
await navigateTo({ path: '/debats', query: route.query, hash: route.hash }, { redirectCode: 301 })
</script>

<template>
  <div />
</template>
