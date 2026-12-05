<script setup lang="ts">
// Voix « pour » de chaque motion comparées à son seuil d'adoption (lu dans chaque scrutin).
// Deux séries de barres superposées (rejetée / adoptée) pour que la légende explique la couleur.
import { use } from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import { AriaComponent, GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'

use([AriaComponent, BarChart, LineChart, GridComponent, LegendComponent, TooltipComponent, SVGRenderer])

// Libellés réglables (nominations au Conseil constitutionnel, 05/12/2026 : votes contre et seuil des trois cinquièmes) ;
// par défaut, ceux des motions de censure.
const props = withDefaults(defineProps<{
  titre: string; etiquettes: string[]; pour: number[]; seuils: (number | null)[]; adoptees: boolean[]
  barres?: string; barresAtteint?: string; seuil?: string; description?: string
}>(), {
  barres: 'Voix pour (motion rejetée)', barresAtteint: 'Voix pour (motion adoptée)', seuil: "Seuil d'adoption",
  description: "Graphique des voix pour et du seuil d'adoption",
})
const animations = import.meta.client && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
const { theme, style } = useStyleGraphique()

const option = computed(() => {
  const palette = couleursDonnees(theme.value)
  return {
    // Description en français pour les lecteurs d'écran : la description automatique d'ECharts est en
    // anglais et peu lisible (« the data for … is 1, 21, 21, NaN ») ; les valeurs sont dans le tableau (07/11/2026)
    aria: { enabled: true, label: { description: `${props.description} : ${props.titre}. Les valeurs figurent dans le tableau qui suit.` } },
    ...style.value.base,
    tooltip: { ...style.value.base.tooltip, trigger: 'axis' },
    grid: { left: 40, right: 16, top: 40, bottom: 70 },
    xAxis: { type: 'category', data: props.etiquettes, ...style.value.axe,
      axisLabel: { ...style.value.axe.axisLabel, rotate: 45, fontSize: 10 } },
    yAxis: { type: 'value', min: 0, ...style.value.axe },
    series: [
      { type: 'bar', name: props.barres, stack: 'voix', itemStyle: { color: palette.principale },
        data: props.pour.map((v, i) => (props.adoptees[i] ? null : v)) },
      { type: 'bar', name: props.barresAtteint, stack: 'voix', itemStyle: { color: palette.adoptee },
        data: props.pour.map((v, i) => (props.adoptees[i] ? v : null)) },
      { type: 'line', name: props.seuil, data: props.seuils, step: 'middle', symbol: 'none',
        itemStyle: { color: palette.seuil }, lineStyle: { type: 'dashed', width: 2, color: palette.seuil } },
    ],
    animation: animations,
    animationDuration: 500,
  }
})
</script>

<template>
  <ClientOnly>
    <VChart :option="option" :autoresize="true" style="height: 360px; width: 100%" :aria-label="titre" />
  </ClientOnly>
</template>
