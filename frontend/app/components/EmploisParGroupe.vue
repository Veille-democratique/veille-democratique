<script setup lang="ts">
// Emplois d'une liste par groupe politique, rapportés aux sièges du groupe (refonte de l'analyse, 04/12/2026 ;
// rapport de lecture, § 5.6 ; décision du porteur : les groupes sont nommés, la règle M16 est levée). Un groupe
// de 120 députés emploie plus de mots qu'un groupe de 20 : le taux pour 100 sièges corrige cet effet de taille.
// Assemblée seulement ; une législature affichée à la fois (la dernière par défaut).
import type { ParGroupe } from '~/utils/listes'

const props = defineProps<{ lignes: ParGroupe[]; titre: string }>()
const legs = computed(() => [...new Set(props.lignes.map(l => l.legislature))].sort((a, b) => b - a))
const choisie = ref<number | undefined>()
const leg = computed(() => choisie.value ?? legs.value[0])
const lignes = computed(() => props.lignes.filter(l => l.legislature === leg.value))
const nb = (x: number) => x.toLocaleString('fr-FR', { maximumFractionDigits: 1 })
</script>

<template>
  <section v-if="lignes.length" class="par-groupe" aria-labelledby="par-groupe">
    <h2 id="par-groupe">Emplois par groupe, pour 100 sièges</h2>
    <p>Emplois par les députés de chaque groupe, rapportés au nombre moyen de sièges du groupe les jours de séance.
      Un groupe renommé compte avec le groupe qu'il suit&nbsp;; les non-inscrits et le Gouvernement ne sont pas
      comptés ici.</p>
    <div class="choix" role="group" aria-label="Législature">
      <button v-for="l in legs" :key="l" type="button" :aria-pressed="l === leg" @click="choisie = l">{{ l }}e</button>
    </div>
    <TableauDefilant :libelle="titre">
      <caption>{{ titre }}, {{ leg }}e législature</caption>
      <thead><tr><th>Groupe</th><th class="nombre">Sièges (moyenne)</th><th class="nombre">Emplois</th><th class="nombre">Pour 100 sièges</th></tr></thead>
      <tbody>
        <tr v-for="g in lignes" :key="g.groupe">
          <td><span class="pastille" :style="{ background: g.couleur || '#999' }" aria-hidden="true" /> <abbr :title="g.libelle">{{ g.groupe }}</abbr></td>
          <td class="nombre">{{ nb(g.sieges_moyens) }}</td><td class="nombre">{{ g.emplois }}</td><td class="nombre">{{ nb(g.pour_100_sieges) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Petits nombres&nbsp;: quelques emplois de plus ou de moins changent nettement le taux d'un petit
      groupe. Le taux ne tient pas compte du temps de parole de chaque groupe. Sièges&nbsp;: mandats de groupe datés
      (AMO30, Assemblée nationale)&nbsp;; couleurs publiées par l'Assemblée.</p>
  </section>
</template>

<style scoped>
.par-groupe { margin-top: 2rem; }
.choix { display: flex; gap: .4rem; flex-wrap: wrap; margin: .4rem 0 .8rem; }
.choix button { border: 1px solid var(--bordure); background: var(--fond); color: var(--encre); border-radius: .4rem; padding: .2rem .7rem; cursor: pointer; }
.choix button[aria-pressed="true"] { background: var(--accent-clair); border-color: var(--accent); color: var(--accent); font-weight: 600; }
.pastille { display: inline-block; width: .8rem; height: .8rem; border-radius: 50%; vertical-align: -.05rem; }
abbr { text-decoration: none; }
</style>
