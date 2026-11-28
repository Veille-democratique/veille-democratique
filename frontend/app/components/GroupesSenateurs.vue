<script setup lang="ts">
// Composition du Sénat à une date (23/11/2026) : le Sénat ne publie ni couleur de groupe ni place dans l'hémicycle,
// et la charte interdit de choisir une couleur de parti : barres d'une seule couleur, triées par effectif (décision du
// porteur du 23/11/2026). Groupes dépliables avec la liste de leurs sénateurs ; tableau des effectifs.
import type { GroupeSenat, Senateur } from '~/composables/useObservatoire'

const props = defineProps<{ groupes: GroupeSenat[]; senateurs: Senateur[]; date: string }>()
const total = computed(() => props.groupes.reduce((s, g) => s + g.effectif, 0))
const max = computed(() => Math.max(1, ...props.groupes.map(g => g.effectif)))
const membres = (code: string) => props.senateurs.filter(s => s.groupe === code)
const accord = (s: Senateur, m: string, f: string) => s.civilite === 'Mme' ? f : m
const qualite = (s: Senateur) => s.qualite === 'apparente' ? accord(s, 'apparenté', 'apparentée')
  : s.qualite === 'rattache' ? accord(s, 'rattaché', 'rattachée') : ''
const nom = (g: GroupeSenat) => g.code === 'NI' ? 'Non-inscrits' : g.abrege
</script>

<template>
  <figure class="composition">
    <figcaption>Composition du Sénat au {{ dateFr(date) }} ({{ total }} sénateurs)</figcaption>
    <p class="invite">Cliquez sur un groupe pour afficher la liste de ses sénateurs.</p>
    <div class="groupes">
      <details v-for="g in groupes" :key="g.code" class="groupe">
        <summary>
          <span class="nom"><strong>{{ nom(g) }}</strong> <span class="libelle">— {{ typo(g.libelle) }}</span></span>
          <span class="barre" aria-hidden="true"><span :style="{ width: `${100 * g.effectif / max}%` }" /></span>
          <span class="effectif">{{ g.effectif }}</span>
        </summary>
        <TableauDefilant :libelle="`Sénateurs du groupe ${nom(g)}`">
          <caption class="visuellement-cache">Sénateurs du groupe {{ typo(g.libelle) }} au {{ dateFr(date) }}</caption>
          <thead><tr><th>Sénateur</th></tr></thead>
          <tbody>
            <tr v-for="s in membres(g.code)" :key="s.matricule">
              <td><a v-if="s.url" :href="s.url" rel="external">{{ s.civilite }} {{ s.prenom }} {{ s.nom }}</a><span
                v-else>{{ s.civilite }} {{ s.prenom }} {{ s.nom }}</span><span v-if="qualite(s)" class="source"> ({{ qualite(s) }})</span></td>
            </tr>
          </tbody>
        </TableauDefilant>
      </details>
    </div>
    <TableauDefilant libelle="Effectifs des groupes du Sénat">
      <caption>Effectifs des groupes du Sénat au {{ dateFr(date) }}</caption>
      <thead><tr><th>Groupe</th><th class="nombre">Effectif</th><th class="nombre">dont apparentés</th><th class="nombre">dont rattachés</th></tr></thead>
      <tbody>
        <tr v-for="g in groupes" :key="g.code">
          <td>{{ nom(g) }}</td><td class="nombre">{{ g.effectif }}</td><td class="nombre">{{ g.apparentes }}</td><td class="nombre">{{ g.rattaches }}</td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total</th><td class="nombre">{{ total }}</td>
        <td class="nombre">{{ groupes.reduce((s, g) => s + g.apparentes, 0) }}</td>
        <td class="nombre">{{ groupes.reduce((s, g) => s + g.rattaches, 0) }}</td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Source&nbsp;: appartenances aux groupes et mandats de sénateur datés, base des sénateurs
      (data.senat.fr, Licence ouverte)&nbsp;; chaque nom mène à la fiche du sénateur sur senat.fr. Nom de chaque groupe
      à la date choisie. Le Sénat ne publie ni couleur de groupe ni
      place dans l'hémicycle&nbsp;: les groupes sont rangés par effectif, d'une seule couleur, non-inscrits en dernier. Les
      sièges vacants ne sont pas comptés.</p>
  </figure>
</template>

<style scoped>
.composition { margin: 0; }
figcaption { font-weight: 600; margin-bottom: .5rem; }
.groupe { border-bottom: 1px solid var(--bordure); padding: .4rem 0; }
.groupe summary { cursor: pointer; display: grid; grid-template-columns: minmax(0, 1fr) minmax(4rem, 12rem) 2.5rem; gap: .6rem; align-items: center; }
.nom { min-width: 0; }
.libelle { color: var(--encre-douce); }
.barre { display: block; height: .9rem; background: var(--fond-doux); border-radius: .2rem; overflow: hidden; }
.barre span { display: block; height: 100%; background: var(--p-principale); }
.effectif { text-align: right; font-variant-numeric: tabular-nums; }
@media (max-width: 40rem) {
  .groupe summary { grid-template-columns: minmax(0, 1fr) 2.5rem; }
  .barre { grid-column: 1 / -1; grid-row: 2; }
  .libelle { display: none; }
}
</style>
