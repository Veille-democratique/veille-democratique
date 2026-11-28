<script setup lang="ts">
// L1 : premier emploi depuis juin 2017 ; avant le 01/01/2018, ni date ni orateur (« dès le début du corpus »).
import type { PremierEmploi } from '~/utils/listes'

defineProps<{ p: PremierEmploi; court?: boolean }>()
</script>

<template>
  <span v-if="!p">aucun emploi</span>
  <span v-else-if="!p.date_donnee">dès le début du corpus</span>
  <span v-else>
    <a :href="p.url" rel="external"><time :datetime="p.jour">{{ court ? dateCourte(p.jour) : dateFr(p.jour) }}</time></a><template v-if="!court">, <NomOrateur :o="p" /></template>
  </span>
</template>
