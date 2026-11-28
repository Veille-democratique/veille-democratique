<script setup lang="ts">
// Texte de méthode (définitions lues dans l'API ou écrites dans les pages) : chaque « marge à 95 % (Wilson) » mène à
// l'explication du glossaire (demande du porteur du 22/11/2026). Typographie et codes publics appliqués ici.
import { codesPublics } from '#shared/utils/indicateurs'

const props = defineProps<{ texte: string }>()
const MARGE = /(marges? à 95[  ]?%(?:[  ]\(Wilson\))?)/giu
const parties = computed(() => typo(codesPublics(props.texte)).split(MARGE))
</script>

<template>
  <template v-for="(p, i) in parties" :key="i"><Terme v-if="i % 2" slug="marge-d-incertitude">{{ p }}</Terme><template v-else>{{ p }}</template></template>
</template>
