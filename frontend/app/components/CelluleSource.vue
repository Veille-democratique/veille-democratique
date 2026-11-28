<script setup lang="ts">
// Colonne « Source » identique dans toutes les listes (décision H5 du 06/11/2026) : identifiant lié vers la
// source primaire et date de dernière vérification (exigence de traçabilité du cadrage).
defineProps<{ source: { identifiant: string; url: string; verifie_le: string } }>()
</script>

<template>
  <td class="source"><a v-if="source.url" :href="source.url" rel="external">{{ source.identifiant }}</a><span v-else>{{ source.identifiant }}</span>,
    vérifié le {{ dateCourte(source.verifie_le) }}</td>
</template>
