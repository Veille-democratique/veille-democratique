<script setup lang="ts">
// Tableau dans une zone à défilement horizontal (petits écrans), atteignable au clavier et nommée
// pour les lecteurs d'écran.
defineProps<{ libelle: string }>()
</script>

<template>
  <div class="defilant" role="region" tabindex="0" :aria-label="libelle">
    <table><slot /></table>
  </div>
</template>
