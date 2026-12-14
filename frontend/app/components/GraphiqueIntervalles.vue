<script setup lang="ts">
// Parts avec marge à 95 % (Wilson) : un point par période et par série, prolongé d'un trait vertical de la
// borne basse à la borne haute (jalon 2, décision du porteur du 10/11/2026). Point plutôt que barre : la
// fourchette se lit mieux, et rien n'exagère l'écart (principe 2.6). Axe des parts à zéro, maximum fixé par la
// page (même échelle pour tous les graphiques qu'elle compare). Période incomplète (partie QPC tronquée) :
// point creux et mention dans le libellé, jamais par la seule couleur.
import { use } from 'echarts/core'
import type { ECElementEvent } from 'echarts/core'
import { CustomChart } from 'echarts/charts'
import { AriaComponent, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'
import type { PointIntervalle } from '~/composables/useObservatoire'

use([AriaComponent, CustomChart, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent, SVGRenderer])

const props = defineProps<{
  titre: string
  categories: string[]
  series: { nom: string; points: (PointIntervalle | null)[]; couleur: CouleurDonnee }[]
  max: number // borne haute de l'axe, en part (0,3 = 30 %)
  unite?: string // « lois » par défaut
  cliquable?: boolean // clic sur un point : événement « choisir » avec l'indice de la catégorie
  // indices (réception en séance, D4) : valeurs et `max` lus tels quels, sans pourcentage ; `reference` : ligne
  // horizontale tiretée (1 = passage ordinaire)
  indice?: boolean
  reference?: number
}>()
// indice de la catégorie ; rang de la série cliquée (absent pour un clic sur le libellé de l'axe)
const emit = defineEmits<{ choisir: [indice: number, serie?: number] }>()
// Clic sur un point (valeur [indice, …]) ou sur le libellé de l'axe (valeur = libellé) : cible plus large
function surClic(p: ECElementEvent) {
  if (!props.cliquable || p.value == null) return
  if (typeof p.value === 'string') {
    const i = props.categories.indexOf(p.value)
    if (i >= 0) emit('choisir', i)
  } else if (Array.isArray(p.value) && typeof p.value[0] === 'number') emit('choisir', p.value[0], p.seriesIndex)
}

const animations = import.meta.client && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
const { theme, style } = useStyleGraphique()
const etroit = ref(false)
onMounted(() => {
  const media = window.matchMedia('(max-width: 480px)')
  etroit.value = media.matches
  const suivre = () => { etroit.value = media.matches }
  media.addEventListener('change', suivre)
  onBeforeUnmount(() => media.removeEventListener('change', suivre))
})
const echelle = props.indice ? 1 : 100
const incline = computed(() => !!props.indice && etroit.value && props.categories.length > 4)
const pc = (x: number) => props.indice
  ? x.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  : `${(100 * x).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
// infobulle : libellé entier pour les indices (noms de listes sur deux lignes), première ligne sinon
const nomCategorie = (i: number) => props.indice ? props.categories[i]!.replace(/\n/g, ' ') : props.categories[i]!.split('\n')[0]

const option = computed(() => {
  const palette = couleursDonnees(theme.value)
  const nb = props.series.length
  return {
    aria: { enabled: true, label: { description: `Graphique : ${props.titre}. Chaque point est ${props.indice ? 'un indice, prolongé' : 'une part, prolongée'} de sa marge à 95 %. Les valeurs figurent dans le tableau de données qui suit.` } },
    ...style.value.base,
    legend: { ...style.value.base.legend, data: props.series.map(s => ({ name: s.nom, icon: 'circle' })) },
    tooltip: {
      ...style.value.base.tooltip, trigger: 'item',
      formatter: (p: { seriesName: string; value: number[] }) => {
        const [i, part, basse, haute, k, n, inc] = p.value as number[]
        return `${p.seriesName}<br>${nomCategorie(i!)} : <b>${props.indice ? 'indice ' : ''}${pc(part!)}</b> (${k} ${props.unite ?? 'lois'} sur ${n})`
          + `<br>marge à 95 % : ${pc(basse!)} à ${pc(haute!)}${inc ? '<br>partie QPC incomplète' : ''}`
      },
    },
    grid: { left: 40, right: 8, top: etroit.value && props.series.length > 1 ? 70 : 48, bottom: incline.value ? 120 : props.categories.some(c => c.split('\n').length > 2) ? 64 : 48 },
    // Tous les libellés, même sur mobile (législatures peu nombreuses) ; police réduite sous 480 px
    xAxis: { type: 'category', data: props.categories, ...style.value.axe, splitLine: { show: false }, triggerEvent: !!props.cliquable,
      // sur mobile, au-delà de 9 catégories (années de C3a), un libellé sur deux ou trois : sinon ils se chevauchent
      axisLabel: { ...style.value.axe.axisLabel, interval: etroit.value ? Math.ceil(props.categories.length / 9) - 1 : 0, fontSize: etroit.value ? 9 : 12,
        // mobile : mention entre parenthèses retirée (point creux et avertissement de la page la portent)
        // indices sur mobile : libellés (noms de listes) inclinés sur une ligne, sinon ils se chevauchent
        ...(incline.value ? { rotate: 45 } : {}),
        formatter: (c: string) => incline.value ? c.replace(/\n/g, ' ') : etroit.value ? c.split('\n').filter(x => !x.startsWith('(')).join('\n') : c } },
    yAxis: { type: 'value', min: 0, max: Math.round(props.max * echelle), ...style.value.axe,
      axisLabel: { ...style.value.axe.axisLabel, formatter: props.indice ? '{value}' : '{value} %' } },
    series: props.series.map((s, j) => ({
      type: 'custom', name: s.nom, itemStyle: { color: palette[s.couleur] },
      data: s.points.map((p, i) => p && [i, p.part, p.basse, p.haute, p.k, p.n, p.incomplet ? 1 : 0]).filter(Boolean),
      encode: { x: 0, y: 1 },
      renderItem: (_: unknown, api: { value: (d: number) => number; coord: (v: number[]) => number[]; size: (v: number[]) => number[] }) => {
        const i = api.value(0)
        const bande = api.size([1, 0])[0]!
        const dx = (j - (nb - 1) / 2) * Math.min(28, bande / (nb + 1))
        const [x0, y] = api.coord([i, echelle * api.value(1)])
        const yb = api.coord([i, echelle * api.value(2)])[1]!, yh = api.coord([i, echelle * api.value(3)])[1]!
        const x = x0! + dx
        const couleur = palette[s.couleur], creux = api.value(6) === 1
        const trait = { stroke: couleur, lineWidth: 2 }
        return {
          type: 'group',
          children: [
            { type: 'line', shape: { x1: x, y1: yb, x2: x, y2: yh }, style: trait },
            { type: 'line', shape: { x1: x - 5, y1: yb, x2: x + 5, y2: yb }, style: trait },
            { type: 'line', shape: { x1: x - 5, y1: yh, x2: x + 5, y2: yh }, style: trait },
            { type: 'circle', shape: { cx: x, cy: y, r: 5.5 }, style: { fill: creux ? style.value.fond : couleur, stroke: couleur, lineWidth: 2 } },
          ],
        }
      },
      ...(j === 0 && props.reference != null ? { markLine: { silent: true, symbol: 'none', label: { show: false },
        lineStyle: { color: style.value.axe.axisLabel.color, type: 'dashed', width: 1.5 }, data: [{ yAxis: props.reference * echelle }] } } : {}),
    })),
    animation: animations,
    animationDuration: 400,
  }
})
</script>

<template>
  <ClientOnly>
    <VChart :option="option" :autoresize="true" class="graphique" :class="{ cliquable }" :aria-label="titre" @click="surClic" />
    <template #fallback><div class="graphique" aria-hidden="true" /></template>
  </ClientOnly>
</template>

<style scoped>
.graphique { height: 360px; width: 100%; }
.cliquable { cursor: pointer; }
</style>
