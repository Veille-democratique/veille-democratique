<script setup lang="ts">
// Frise d'une expression (demande du porteur du 06/12/2026, docs/jalon5/etude-frise-et-2010.md, § 2) : emplois par
// année, Assemblée et Sénat côte à côte (jamais additionnés), et repères datés en traits verticaux. Axe des années
// continu : un repère tombe à sa date dans l'année. Principe 2.6 : axe à zéro, pas de courbe de tendance, animation
// sobre. Le tableau et la liste des repères sont rendus par la page, côté serveur.
import { use } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { AriaComponent, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'

use([AriaComponent, BarChart, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent, SVGRenderer])

export interface AnneeFrise { annee: number; assemblee: number; senat: number }
// numero : numéro fixe du repère (1 à 5), repris dans la liste des repères de la page
export interface RepereFrise { jour: string; court: string; libelle: string; numero: number }

const props = defineProps<{ titre: string; annees: AnneeFrise[]; reperes: RepereFrise[] }>()

const animations = import.meta.client && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
const { theme, style } = useStyleGraphique()

// Position d'une date sur l'axe : année + fraction de l'année écoulée
function position(jour: string) {
  const d = new Date(`${jour}T12:00:00Z`)
  const a = d.getUTCFullYear()
  const debut = Date.UTC(a, 0, 1), fin = Date.UTC(a + 1, 0, 1)
  return a + (d.getTime() - debut) / (fin - debut)
}
const nombre = (n: number) => n.toLocaleString('fr-FR')

// Largeur du graphique, pour placer les étiquettes des repères sans qu'elles se recouvrent
const cadre = ref<HTMLElement | null>(null)
const largeur = ref(800)
let observateur: ResizeObserver | undefined
onMounted(() => {
  if (!cadre.value) return
  observateur = new ResizeObserver(([e]) => { largeur.value = e!.contentRect.width })
  observateur.observe(cadre.value)
})
onBeforeUnmount(() => observateur?.disconnect())

const option = computed(() => {
  const palette = couleursDonnees(theme.value)
  const douce = style.value.axe.axisLabel.color
  const premiere = props.annees[0]?.annee ?? 2010
  const derniere = props.annees.at(-1)?.annee ?? premiere
  const serie = (nom: string, cle: 'assemblee' | 'senat', decalage: number, couleur: string) => ({
    type: 'bar', name: nom, barWidth: '30%', barMaxWidth: 18,
    data: props.annees.map(a => ({ value: [a.annee + decalage, a[cle]], annee: a.annee })),
    itemStyle: { color: couleur },
    emphasis: { focus: 'series' },
  })
  // Étiquettes des repères sur des lignes différentes quand elles se toucheraient : étendue de chaque étiquette
  // estimée en années (7 px par caractère, largeur réelle du graphique), alignée vers l'intérieur près d'un bord
  // (sinon coupée sur un téléphone) ; chaque étiquette prend la première ligne où elle ne touche aucune autre.
  // Si les noms ne tiennent pas sur une seule ligne, chaque trait porte le numéro du repère, repris dans la liste
  // de la page : des noms empilés ne disent plus à quel trait ils appartiennent (relecture du 06/12/2026).
  const parAn = Math.max(1, (largeur.value - 56) / (derniere + 1 - premiere))
  const tries = [...props.reperes].sort((a, b) => a.jour.localeCompare(b.jour))
  const placer = (texte: (r: RepereFrise) => string) => {
    const lignes: [number, number][][] = []
    return tries.map((r) => {
      const x = position(r.jour)
      const l = (texte(r).length * 7 + 8) / parAn
      const align = x + l / 2 > derniere + 1 ? 'right' : x - l / 2 < premiere ? 'left' : 'center'
      const e: [number, number] = align === 'right' ? [x - l, x] : align === 'left' ? [x, x + l] : [x - l / 2, x + l / 2]
      let n = lignes.findIndex(li => li.every(([a, b]) => e[1] <= a || e[0] >= b))
      if (n < 0) n = lignes.push([]) - 1
      lignes[n]!.push(e)
      return { niveau: n, align, texte: texte(r) }
    })
  }
  let places = placer(r => r.court)
  if (places.some(p => p.niveau > 0)) places = placer(r => String(r.numero))
  const niveaux = places.map(p => p.niveau)
  const series = [serie('Assemblée nationale', 'assemblee', 0.32, palette.principale),
    serie('Sénat', 'senat', 0.68, palette.secondaire)]
  return {
    aria: { enabled: true, label: { description: `Graphique en barres : ${props.titre}. Les valeurs et les repères figurent dans le tableau et la liste qui suivent.` } },
    ...style.value.base,
    tooltip: { ...style.value.base.tooltip, trigger: 'item',
      formatter: (p: { marker?: string; seriesName?: string; data?: { annee: number; value: [number, number] } }) =>
        p.data ? `${p.data.annee}<br>${p.marker ?? ''}${p.seriesName}&nbsp;: <b>${nombre(p.data.value[1])}</b> ${p.data.value[1] > 1 ? 'emplois' : 'emploi'}` : '' },
    grid: { left: 40, right: 16, top: 40 + 16 * (Math.max(0, ...niveaux) + 1), bottom: 30 },
    xAxis: { type: 'value', min: premiere, max: derniere + 1, interval: 0.5, ...style.value.axe,
      splitLine: { show: false }, axisTick: { show: false },
      axisLabel: { ...style.value.axe.axisLabel, formatter: (v: number) => (v % 1 === 0.5 ? String(Math.floor(v)) : '') } },
    yAxis: { type: 'value', min: 0, minInterval: 1, ...style.value.axe },
    series: series.map((s, j) => j > 0 || !tries.length ? s : { ...s, markLine: { silent: true, symbol: 'none',
      lineStyle: { color: douce, type: 'dashed', width: 1.5 },
      data: tries.map((r, i) => ({ xAxis: position(r.jour), name: places[i]!.texte,
        label: { position: 'end', color: douce, formatter: '{b}', distance: [0, 4 + 16 * niveaux[i]!],
          align: places[i]!.align } })) } }),
    // téléphone : année abrégée, une sur deux au-delà de dix années (sinon les étiquettes se touchent)
    media: [{ query: { maxWidth: 480 }, option: { xAxis: { axisLabel: {
      formatter: (v: number) => (v % 1 === 0.5 && (derniere - premiere < 10 || (Math.floor(v) - premiere) % 2 === 0)
        ? `’${String(Math.floor(v)).slice(2)}` : '') } } } }],
    animation: animations,
    animationDuration: 500,
  }
})
</script>

<template>
  <div ref="cadre">
  <ClientOnly>
    <VChart :option="option" :autoresize="true" class="graphique" :aria-label="titre" />
    <template #fallback><div class="graphique" aria-hidden="true" /></template>
  </ClientOnly>
  </div>
</template>

<style scoped>
.graphique { height: 340px; width: 100%; }
</style>
