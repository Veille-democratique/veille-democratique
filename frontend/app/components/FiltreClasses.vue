<script setup lang="ts">
// Filtre des extraits par classe (jalon 3, revue UX du 19/11/2026) : un bouton par classe présente, avec son nombre.
// Avec `lien`, chaque choix est un lien (adresse stable, page d'expression) ; sinon un bouton lié à v-model.
import type { RouteLocationRaw } from 'vue-router'
import { CLASSES, NOMS_CLASSES, type Classe } from '~/utils/listes'

const props = defineProps<{ comptes: Record<Classe, number>; lien?: (c: Classe | '') => RouteLocationRaw }>()
const modele = defineModel<Classe | ''>({ default: '' })
const total = computed(() => CLASSES.reduce((s, c) => s + props.comptes[c], 0))
const choix = computed(() => [
  { valeur: '' as const, nom: 'toutes', nombre: total.value },
  ...CLASSES.filter(c => props.comptes[c] > 0).map(c => ({ valeur: c, nom: NOMS_CLASSES[c], nombre: props.comptes[c] })),
])
const n = (x: number) => x.toLocaleString('fr-FR')
</script>

<template>
  <div class="filtre-classes" role="group" aria-label="Classe des extraits">
    <template v-for="c in choix" :key="c.valeur">
      <NuxtLink v-if="lien" :to="lien(c.valeur)" class="choix" :aria-current="modele === c.valeur ? 'true' : undefined">
        {{ c.nom }} <span class="nombre">{{ n(c.nombre) }}</span>
      </NuxtLink>
      <button v-else type="button" class="choix" :aria-pressed="modele === c.valeur" @click="modele = c.valeur">
        {{ c.nom }} <span class="nombre">{{ n(c.nombre) }}</span>
      </button>
    </template>
  </div>
</template>

<style scoped>
.filtre-classes { display: flex; flex-wrap: wrap; gap: .4rem; margin: .8rem 0; }
.choix {
  font: inherit; font-size: .95rem; padding: .3rem .7rem; border: 1px solid var(--bordure); border-radius: .4rem;
  background: var(--fond); color: var(--encre); text-decoration: none; cursor: pointer; min-height: 2.25rem;
  display: inline-flex; align-items: center; gap: .4rem;
}
.choix:hover { border-color: var(--accent); }
.choix[aria-pressed='true'], .choix[aria-current='true'] { background: var(--accent-clair); border-color: var(--accent); color: var(--accent); font-weight: 600; }
.nombre { font-variant-numeric: tabular-nums; color: var(--encre-douce); font-weight: 400; }
</style>
