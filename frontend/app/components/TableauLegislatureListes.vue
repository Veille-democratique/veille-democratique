<script setup lang="ts">
// Occurrences par législature et par classe (pages L7 et expression) ; chaque nombre non nul mène aux extraits
// qu'il compte (relecture du porteur du 20/11/2026). Sénat (jalon 5) : par année, sans colonne des interruptions
// (le Sénat ne les marque pas).
import type { RouteLocationRaw } from 'vue-router'
import type { Comptes, ParAnnee, ParLegislature } from '~/utils/listes'
import type { FiltresExtraits } from '~/composables/useFiltresExtraits'

const props = defineProps<{
  titre: string; parLegislature: ParLegislature[]; parAnnee?: ParAnnee[] | null; vers: (f: FiltresExtraits) => RouteLocationRaw
}>()
const { senat } = useChambre()
interface Ligne extends Comptes { cle: number; libelle: string; f: FiltresExtraits }
const lignes = computed<Ligne[]>(() => senat.value
  ? (props.parAnnee ?? []).map(a => ({ ...a, cle: a.annee, libelle: String(a.annee), f: { annee: a.annee } }))
  : props.parLegislature.map(l => ({ ...l, cle: l.legislature, libelle: `${l.legislature}e`, f: { leg: l.legislature } })))
// Ligne « Total » (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const somme = (x: 'emploi' | 'gouvernement' | 'interruptions' | 'mise_a_distance' | 'hors_sujet' | 'indecis') =>
  lignes.value.reduce((t, l) => t + (l[x] ?? 0), 0)
</script>

<template>
  <TableauDefilant id="par-legislature" class="figee" :libelle="titre">
    <caption>{{ titre }}&nbsp;: occurrences par classe</caption>
    <thead><tr><th>{{ senat ? 'Année' : 'Législature' }}</th><th class="nombre">Emplois</th><th class="nombre">dont Gouvernement</th>
      <th v-if="!senat" class="nombre">dont interruptions</th><th class="nombre">Mises à distance</th>
      <th class="nombre">Hors sujet</th><th class="nombre">Indécis</th></tr></thead>
    <tbody>
      <tr v-for="l in lignes" :key="l.cle">
        <td>{{ l.libelle }}</td>
        <td class="nombre"><LienNombre :n="l.emploi" :to="vers({ classe: 'emploi', ...l.f })" /></td>
        <td class="nombre"><LienNombre :n="l.gouvernement" :to="vers({ classe: 'emploi', ...l.f, orateur: 'gouvernement' })" /></td>
        <td v-if="!senat" class="nombre"><template v-if="l.cle < 15">–</template><LienNombre v-else :n="l.interruptions" :to="vers({ classe: 'emploi', ...l.f, orateur: 'interruptions' })" /></td>
        <td class="nombre"><LienNombre :n="l.mise_a_distance" :to="vers({ classe: 'mise_a_distance', ...l.f })" /></td>
        <td class="nombre"><LienNombre :n="l.hors_sujet" :to="vers({ classe: 'hors_sujet', ...l.f })" /></td>
        <td class="nombre"><LienNombre :n="l.indecis" :to="vers({ classe: 'indecis', ...l.f })" /></td>
      </tr>
    </tbody>
    <tfoot v-if="lignes.length > 1"><tr><th scope="row">Total</th>
      <td class="nombre"><LienNombre :n="somme('emploi')" :to="vers({ classe: 'emploi' })" /></td>
      <td class="nombre"><LienNombre :n="somme('gouvernement')" :to="vers({ classe: 'emploi', orateur: 'gouvernement' })" /></td>
      <td v-if="!senat" class="nombre"><LienNombre :n="somme('interruptions')" :to="vers({ classe: 'emploi', orateur: 'interruptions' })" /></td>
      <td class="nombre"><LienNombre :n="somme('mise_a_distance')" :to="vers({ classe: 'mise_a_distance' })" /></td>
      <td class="nombre"><LienNombre :n="somme('hors_sujet')" :to="vers({ classe: 'hors_sujet' })" /></td>
      <td class="nombre"><LienNombre :n="somme('indecis')" :to="vers({ classe: 'indecis' })" /></td></tr></tfoot>
  </TableauDefilant>
  <p v-if="senat" class="source">Années sans occurrence non affichées. L'année en cours est incomplète.</p>
  <p v-else class="source">La 13e législature est lue à partir du 1er janvier 2010&nbsp;; la 14e et la 15e ont duré
    cinq ans, la 16e deux ans, la 17e est en cours. Avant juin 2017 (13e et 14e législatures), les comptes rendus ne
    marquent pas les interruptions («&nbsp;–&nbsp;»)&nbsp;: elles sont comptées avec les autres emplois.</p>
</template>
