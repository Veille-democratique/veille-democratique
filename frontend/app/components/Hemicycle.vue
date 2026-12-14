<script setup lang="ts">
// Hémicycle aux couleurs publiées par l'AN. Ordre des groupes : placement réel (siège moyen des membres,
// AMO30), de gauche à droite vu du fauteuil du président ; ordre fourni par l'API.
import { use } from 'echarts/core'
import { PieChart } from 'echarts/charts'
import { AriaComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'
import type { ECElementEvent } from 'echarts/core'
import type { GroupeEffectif } from '~/composables/useObservatoire'

use([AriaComponent, LegendComponent, PieChart, TooltipComponent, SVGRenderer]) // légende déclarée (masquée) : évite l'avertissement d'ECharts
const props = defineProps<{ groupes: GroupeEffectif[]; titre: string; choisi?: string }>()
// Clic sur un secteur : filtre la liste sur le groupe (page Composition, demande du porteur du 05/11/2026)
const emit = defineEmits<{ choisir: [uid: string] }>()
// Clic sur un siège : identifiant du groupe porté par la donnée du secteur
const surClic = (e: ECElementEvent) => {
  const uid = (e.data as { uid?: string } | null)?.uid
  if (uid) emit('choisir', uid)
}
const animations = import.meta.client && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
const { style } = useStyleGraphique()
const option = computed(() => ({
  // Description en français pour les lecteurs d'écran : la description automatique d'ECharts est en
    // anglais et peu lisible (« the data for … is 1, 21, 21, NaN ») ; les valeurs sont dans le tableau (07/11/2026)
    aria: { enabled: true, label: { description: `Hémicycle : ${props.titre}. L'effectif de chaque groupe figure dans le tableau qui suit.` } },
  ...style.value.base,
  // Pas de légende : le tableau sous l'hémicycle donne les groupes et leurs couleurs. Sans cette ligne,
  // la légende du style commun apparaissait quand une autre page avait déjà chargé le composant
  // « légende » d'ECharts (arrivée par le menu), et chevauchait l'hémicycle.
  legend: { show: false },
  tooltip: { ...style.value.base.tooltip, trigger: 'item', formatter: '{b} : {c} députés' },
  series: [{
    // Rayons en % de la moitié du plus petit côté : avec un cadre de rapport 2:1 (plafonné à 300 px de haut),
    // le demi-cercle tient en largeur sur téléphone (avant : 300 px de haut fixes, rayon de 210 px, coupé
    // sur les côtés sous ~440 px de large, signalé par le porteur le 15/11/2026)
    type: 'pie', startAngle: 180, endAngle: 360, center: ['50%', '92%'], radius: ['65%', '170%'],
    label: { show: false },
    cursor: 'pointer',
    // Groupe choisi : les autres secteurs sont estompés (opacité), sans changer les couleurs publiées par l'AN
    data: props.groupes.map(g => ({ name: `${g.abrege} — ${typo(g.libelle)}`, value: g.effectif, uid: g.uid,
      itemStyle: { color: g.couleur || '#858585', borderColor: style.value.fond, borderWidth: 1, opacity: props.choisi && props.choisi !== g.uid ? 0.3 : 1 } })),
  }],
  animation: animations,
}))
</script>

<template>
  <ClientOnly>
    <VChart :option="option" :autoresize="true" @click="surClic" class="hemicycle" :aria-label="titre" />
  </ClientOnly>
</template>

<style scoped>
.hemicycle { width: 100%; aspect-ratio: 2 / 1; max-height: 300px; }
</style>
