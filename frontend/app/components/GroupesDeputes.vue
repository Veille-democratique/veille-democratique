<script setup lang="ts">
// Page Composition : groupes dépliables, avec la liste nominative de leurs députés (siège, nom, circonscription),
// demande du porteur du 05/11/2026. Couleurs publiées par l'AN ; aucun commentaire.
import type { Depute, GroupeEffectif } from '~/composables/useObservatoire'

const props = defineProps<{ groupes: GroupeEffectif[]; deputes: Depute[]; date: string; choisi?: string }>()
const emit = defineEmits<{ choisir: [uid: string | undefined] }>()
const total = computed(() => props.groupes.reduce((s, g) => s + g.effectif, 0))
const visibles = computed(() => props.groupes.filter(g => !props.choisi || g.uid === props.choisi))
const membres = (uid: string) => props.deputes.filter(d => d.groupe === uid)
// Qualité accordée d'après la civilité publiée par l'AN (« Mme » → apparentée)
const qualite = (d: Depute) => d.qualite === 'apparente' ? (d.civilite === 'Mme' ? 'apparentée' : 'apparenté') : ''
const sansSiege = computed(() => props.deputes.some(d => d.place_hemicycle === null))
</script>

<template>
  <figure class="composition">
    <figcaption>Composition de l'Assemblée au {{ dateFr(date) }} ({{ total }} députés)</figcaption>
    <div class="barre" role="img" :aria-label="`Composition de l'Assemblée au ${dateFr(date)}`">
      <span v-for="g in groupes" :key="g.uid" :style="{ flexGrow: g.effectif, background: g.couleur || '#999', opacity: choisi && choisi !== g.uid ? .3 : 1 }"
            :title="`${typo(g.libelle)} : ${g.effectif}`" />
    </div>
    <p v-if="choisi" class="filtre">Liste filtrée sur un groupe.
      <button type="button" class="lien" @click="emit('choisir', undefined)">Afficher tous les groupes</button></p>
    <p v-else class="invite">Cliquez sur un secteur de l'hémicycle ou sur un groupe pour afficher la liste de ses députés.</p>
    <div class="groupes">
      <details v-for="g in visibles" :key="g.uid + (choisi ?? '')" :open="g.uid === choisi" class="groupe">
        <summary>
          <span class="pastille" :style="{ background: g.couleur || '#999' }" aria-hidden="true" />
          <strong>{{ g.abrege }}</strong> <span class="libelle">— {{ typo(g.libelle) }}</span>
          <span class="effectif">{{ g.effectif }} {{ pl(g.effectif, 'député') }}</span>
        </summary>
        <TableauDefilant :libelle="`Députés du groupe ${g.abrege}`">
          <caption class="visuellement-cache">Députés du groupe {{ typo(g.libelle) }} au {{ dateFr(date) }}</caption>
          <thead><tr><th class="nombre">Siège</th><th>Député</th><th>Circonscription</th></tr></thead>
          <tbody>
            <tr v-for="d in membres(g.uid)" :key="d.uid">
              <td class="nombre">{{ d.place_hemicycle ?? '—' }}</td>
              <td><a v-if="d.url" :href="d.url" rel="external">{{ d.civilite }} {{ d.prenom }} {{ d.nom }}</a><span v-else>{{ d.prenom }} {{ d.nom }}</span>
                <span v-if="qualite(d)" class="source"> ({{ qualite(d) }})</span></td>
              <td>{{ d.circonscription || '—' }}</td>
            </tr>
          </tbody>
        </TableauDefilant>
      </details>
    </div>
    <p class="source">Source&nbsp;: mandats de groupe et de député datés (AMO30, Assemblée nationale)&nbsp;; couleurs publiées par l'Assemblée.
      <template v-if="sansSiege">«&nbsp;—&nbsp;»&nbsp;: numéro de siège non publié par l'Assemblée pour ce mandat (fréquent pour les législatures passées).</template></p>
  </figure>
</template>

<style scoped>
.composition { margin: 0; }
figcaption { font-weight: 600; margin-bottom: .5rem; }
.barre { display: flex; height: 1.4rem; border-radius: .2rem; overflow: hidden; }
.barre span { min-width: 2px; }
.groupe { border-bottom: 1px solid var(--bordure); padding: .4rem 0; }
.groupe summary { cursor: pointer; display: flex; align-items: baseline; gap: .4rem; flex-wrap: wrap; }
.groupe summary .effectif { margin-left: auto; font-variant-numeric: tabular-nums; }
.libelle { color: var(--encre-douce); }
.pastille { display: inline-block; width: .8rem; height: .8rem; border-radius: 50%; flex: none; }
.filtre { margin: .6rem 0; }
.lien { background: none; border: 0; padding: 0; color: var(--accent); text-decoration: underline; cursor: pointer; font: inherit; }
</style>
