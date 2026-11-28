<script setup lang="ts">
// Orateur d'un extrait (27/11/2026) : le nom d'un député ou d'un sénateur mène à sa fiche sur le site de sa chambre
// (lien externe, flèche du site) ; groupe ou qualité à la suite, hors du lien.
import { orateur, suiteOrateur, type Extrait } from '~/utils/listes'

defineProps<{ o: Pick<Extrait, 'categorie' | 'orateur' | 'qualite' | 'groupe' | 'fiche'> }>()
</script>

<template>
  <span v-if="o.fiche && o.orateur"><a :href="o.fiche" rel="external">{{ o.orateur }}</a>{{ suiteOrateur(o) }}</span>
  <span v-else>{{ orateur(o as Extrait) }}</span>
</template>
