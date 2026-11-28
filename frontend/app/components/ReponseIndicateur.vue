<script setup lang="ts">
// Réponse en tête de page d'indicateur (gabarit du jalon 4, § 3.2, bloc 3) : une ou deux phrases avec le chiffre
// clé, puis la date des données. Le texte est fourni par la page (contenu du composant).
defineProps<{ date?: string }>()
</script>

<template>
  <p class="reponse"><slot /><template v-if="date">{{ ' ' }}<span class="date-donnees">Données au {{ dateFr(date) }}.</span></template></p>
</template>

<style scoped>
.reponse { font-size: 1.15rem; max-width: 50rem; margin: .6rem 0 1rem; }
.date-donnees { font-size: .9rem; color: var(--encre-douce); white-space: nowrap; }
</style>
