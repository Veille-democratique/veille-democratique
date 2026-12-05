<script setup lang="ts">
// Parcours d'un membre du Conseil constitutionnel, tel que sa fiche l'écrit (rubriques et titres du Conseil),
// chargé à l'ouverture : la liste des 92 nominations resterait sinon lourde (400 Ko avec les fiches).
interface Rubrique { rubrique: string; sous_rubrique: string; lignes: string[] }

const props = defineProps<{ membre: string; nom: string; rubriques: number }>()
const fiche = ref<Rubrique[] | null>(null)
const erreur = ref(false)
async function ouvrir(e: Event) {
  if (!(e.target as HTMLDetailsElement).open || fiche.value) return
  try {
    fiche.value = (await $fetch<{ fiche: Rubrique[] }>('/api/conseil/nominations/fiche', { query: { membre: props.membre } })).fiche
  } catch {
    erreur.value = true
  }
}
</script>

<template>
  <details v-if="rubriques" class="parcours" @toggle="ouvrir">
    <summary>Parcours<span class="visuellement-cache"> de {{ nom }}</span></summary>
    <p v-if="erreur" class="source">Parcours indisponible pour le moment.</p>
    <p v-else-if="!fiche" class="source">Chargement…</p>
    <template v-else>
      <template v-for="(r, i) in fiche" :key="i">
        <p class="titre-rubrique">{{ r.sous_rubrique ? `${r.rubrique} — ${r.sous_rubrique}` : r.rubrique }}</p>
        <ul><li v-for="(l, j) in r.lignes" :key="j">{{ typo(l) }}</li></ul>
      </template>
    </template>
  </details>
  <span v-else class="source">fiche sans parcours</span>
</template>

<style scoped>
.parcours summary { cursor: pointer; color: var(--accent); }
.titre-rubrique { font-weight: 600; margin: .5rem 0 .1rem; }
ul { margin: 0; padding-left: 1.2rem; }
li { margin: .1rem 0; }
</style>
