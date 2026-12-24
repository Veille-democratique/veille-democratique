<script setup lang="ts">
// Réponse en tête de page d'indicateur (gabarit du jalon 4, § 3.2, bloc 3) : une ou deux phrases avec le chiffre
// clé, puis la date des données. Le texte est fourni par la page (contenu du composant).
// page, legislature : si la source de cette page est figée, la date du calcul induirait en erreur (« au 21 » alors que
// les faits s'arrêtent au 13) ; l'avis court placé dessous donne la bonne date (24/12/2026)
const props = defineProps<{ date?: string; page?: string; legislature?: number }>()
const { data: figees } = await useSourcesFigees()
const figee = computed(() => (figees.value ?? []).some(f => props.page && props.page in f.pages && (!props.legislature || props.legislature === f.legislature)))
</script>

<template>
  <p class="reponse"><slot /><template v-if="date && !figee">{{ ' ' }}<span class="date-donnees">Données au {{ dateFr(date) }}.</span></template></p>
</template>

<style scoped>
.reponse { font-size: 1.15rem; max-width: 50rem; margin: .6rem 0 1rem; }
.date-donnees { font-size: .9rem; color: var(--encre-douce); white-space: nowrap; }
</style>
