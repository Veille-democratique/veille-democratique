<script setup lang="ts">
// Encadré « Comment lire ce chiffre » (gabarit du jalon 4, § 3.2, bloc 7) : cinq lignes au plus — ce qui est
// compté, ce qui ne l'est pas, la limite principale. La méthode complète est à un clic (pied de page).
// `replie` (pages Débats, réponse 5 du porteur du 27/11/2026) : en tête de page, replié, un seul titre ; le texte
// reste dans la page rendue côté serveur.
defineProps<{ replie?: boolean }>()
</script>

<template>
  <details v-if="replie" id="comment-lire" class="carte comment-lire">
    <summary>Comment lire ce chiffre</summary>
    <ul><slot /></ul>
  </details>
  <section v-else class="carte comment-lire" aria-labelledby="comment-lire">
    <h2 id="comment-lire">Comment lire ce chiffre</h2>
    <ul><slot /></ul>
  </section>
</template>

<style scoped>
.comment-lire { margin: 1.5rem 0 1rem; max-width: 50rem; }
.comment-lire h2 { font-size: 1.1rem; margin: 0 0 .5rem; }
.comment-lire ul { margin: 0; padding-left: 1.2rem; }
.comment-lire :deep(li) { margin: .25rem 0; }
details.comment-lire { margin: 0 0 1.5rem; padding-top: .6rem; padding-bottom: .6rem; }
details.comment-lire summary { font-weight: 600; cursor: pointer; min-height: 1.75rem; display: list-item; }
details.comment-lire[open] summary { margin-bottom: .5rem; }
</style>
