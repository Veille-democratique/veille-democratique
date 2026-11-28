<script setup lang="ts">
// En-tête commun des pages Débats (audit des pages Débats, gabarits, places 1 à 4 ; réponses 1 et 5 du porteur du
// 27/11/2026) : titre (nom du menu), choix de la chambre ou, à sa place, la chambre seule mesurée, réponse en une
// phrase avec la date des données, avertissement, puis « Comment lire ce chiffre » replié, avant le premier graphique.
defineProps<{ titre: string; date?: string; seuleChambre?: string }>()
</script>

<template>
  <h1>{{ titre }}</h1>
  <SelecteurChambre v-if="!seuleChambre" />
  <p v-else class="chambre-seule" role="note">{{ seuleChambre }}</p>
  <ReponseIndicateur :date="date"><slot /></ReponseIndicateur>
  <p v-if="$slots.avertissement" class="avertissement" role="note"><slot name="avertissement" /></p>
  <CommentLire v-if="$slots['comment-lire']" replie><slot name="comment-lire" /></CommentLire>
</template>

<style scoped>
/* Même cadre et même place que le choix de la chambre, sans être un bouton (rien à choisir) */
.chambre-seule {
  display: inline-flex; align-items: center; min-height: 2.25rem; margin: .8rem 0 1rem; padding: .3rem .8rem;
  font-size: .95rem; border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond-doux); color: var(--encre);
}
</style>
