<script setup lang="ts">
// Réserve en une ligne, à la suite de « Chiffres à jour au … », tant qu'un fichier de l'Assemblée est figé
import type { PageFigee } from '#shared/utils/sourcesFigees'
const props = defineProps<{ pages: PageFigee[] }>()
const { data } = await useSourcesFigees()
const arret = computed(() => arretSource(data.value, props.pages))
</script>

<template>
  <span v-if="arret" class="reserve">, sauf ceux de l'Assemblée sur {{ arret.sujets }}, arrêtés au {{ dateFr(arret.date) }}</span>
</template>
