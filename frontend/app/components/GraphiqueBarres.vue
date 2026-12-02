<script setup lang="ts">
// Histogramme ECharts empilé, cliquable (drill-down). Principe 2.6 : axe des quantités à zéro,
// animation sobre, réglage « réduire les animations » respecté. Couleurs : palette de la charte, selon le thème.
import { use } from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import { AriaComponent, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'

use([AriaComponent, BarChart, LineChart, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent, SVGRenderer])

const props = defineProps<{
  titre: string
  categories: string[]
  // inerte : série sans destination au clic (« autres termes »), sans curseur de lien
  // null : pas de valeur (série absente cette année-là, comme une législature pas encore commencée) ; omise de l'infobulle
  series: { nom: string; valeurs: (number | null)[]; couleur?: CouleurDonnee; inerte?: boolean }[]
  cliquable?: boolean
  pourcent?: boolean // valeurs en %, axe fixe de 0 à 100 %
  sansLegende?: boolean // légende écrite en HTML par la page (nombreuses séries : elle passe à la ligne)
  toutesEtiquettes?: boolean // une étiquette par barre, même sur petit écran (police réduite)
  courbes?: boolean // courbes non empilées (une par série) au lieu de barres empilées
  decimales?: number // chiffres après la virgule dans l'infobulle (valeurs non entières)
  hauteur?: string // hauteur du graphique (petits graphiques de la synthèse) ; 340px par défaut
  // repères verticaux tiretés, avant une catégorie (révision constitutionnelle de 2008 sur la série depuis 1958)
  reperes?: { categorie: string; libelle: string }[]
  // périodes en cours ou incomplètes (synthèse, épreuve du 02/12/2026) : barre vide à bord tireté, point creux ;
  // la page le dit aussi en texte (jamais par la seule forme)
  incompletes?: boolean[]
}>()
// choisir : catégorie cliquée (drill-down) ; choisirSerie : série cliquée (page du terme, L6)
const emit = defineEmits<{ choisir: [categorie: string]; choisirSerie: [serie: string] }>()

const animations = import.meta.client && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
const { theme, style } = useStyleGraphique()

const echapper = (t: string) => t.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!)
function infobulle(p: { axisValueLabel?: string; marker?: string; seriesName?: string; value?: number | null }[]) {
  const f = (x: number) => {
    const t = x.toLocaleString('fr-FR', { maximumFractionDigits: props.decimales ?? 1 })
    return props.pourcent ? `${t} %` : t
  }
  const lignes = p.filter(x => x.value !== null && x.value !== undefined)
    .map(x => `${x.marker ?? ''}${echapper(x.seriesName ?? '')}&nbsp;: <b>${f(x.value as number)}</b>`)
  return [echapper(p[0]?.axisValueLabel ?? ''), ...lignes].join('<br>')
}
const curseur = (s: { inerte?: boolean }) => (props.cliquable && !s.inerte ? 'pointer' : 'default')

const option = computed(() => {
  const palette = couleursDonnees(theme.value)
  const donnees = (s: (typeof props.series)[number]) => {
    const couleur = palette[s.couleur ?? 'principale']
    return s.valeurs.map((v, i) => v === null || !props.incompletes?.[i] ? v : {
      value: v,
      itemStyle: props.courbes
        ? { color: style.value.fond, borderColor: couleur, borderWidth: 2 }
        : { color: style.value.fond, borderColor: couleur, borderWidth: 1.5, borderType: 'dashed' },
    })
  }
  return {
    // Description en français pour les lecteurs d'écran : la description automatique d'ECharts est en
    // anglais et peu lisible (« the data for … is 1, 21, 21, NaN ») ; les valeurs sont dans le tableau (07/11/2026)
    aria: { enabled: true, label: { description: `Graphique en barres : ${props.titre}. Les valeurs figurent dans le tableau de données qui suit.` } },
    ...style.value.base,
    tooltip: { ...style.value.base.tooltip, trigger: 'axis', axisPointer: { type: props.courbes ? 'line' : 'shadow' },
      valueFormatter: (x: number | null | undefined) => {
        if (x === null || x === undefined) return '—'
        const t = x.toLocaleString('fr-FR', { maximumFractionDigits: props.decimales ?? 1 })
        return props.pourcent ? `${t} %` : t
      },
      // Séries sans valeur pour la catégorie omises de l'infobulle (taux de L8 a par législature, 21/11/2026)
      ...(props.series.some(s => s.valeurs.includes(null)) ? { formatter: infobulle } : {}) },
    // Libellés sur deux lignes (législature et années) : marge basse agrandie
    ...(props.sansLegende ? { legend: { show: false } } : {}),
    grid: { left: 40, right: 16, top: props.sansLegende ? 12 : 40, bottom: props.categories.some(c => c.includes('\n')) ? 48 : 30 },
    xAxis: { type: 'category', data: props.categories, ...style.value.axe,
      ...(props.toutesEtiquettes ? { axisLabel: { ...style.value.axe.axisLabel, interval: 0 } } : {}) },
    yAxis: props.pourcent
      ? { type: 'value', min: 0, max: 100, ...style.value.axe, axisLabel: { ...style.value.axe.axisLabel, formatter: '{value} %' } }
      : { type: 'value', min: 0, ...(props.decimales ? {} : { minInterval: 1 }), ...style.value.axe },
    series: props.series.map(s => props.courbes
      ? { type: 'line', name: s.nom, data: donnees(s), symbol: 'circle', symbolSize: 8, lineStyle: { width: 2 },
          triggerEvent: true, cursor: curseur(s),
          itemStyle: { color: s.couleur ? palette[s.couleur] : undefined, borderColor: style.value.fond, borderWidth: 2 },
          emphasis: { focus: 'series' } }
      : {
      type: 'bar', stack: 'total', name: s.nom, data: donnees(s), cursor: curseur(s),
      // Filet de la couleur du fond entre segments empilés : lisibilité des couleurs voisines
      itemStyle: { color: s.couleur ? palette[s.couleur] : undefined, borderColor: style.value.fond, borderWidth: 1 },
      emphasis: { focus: 'series' },
    }).map((x, j) => j === 0 && props.reperes?.length ? { ...x, markLine: { silent: true, symbol: 'none',
      lineStyle: { color: style.value.axe.axisLabel.color, type: 'dashed', width: 1.5 },
      label: { position: 'insideEndTop', color: style.value.axe.axisLabel.color, formatter: '{b}' },
      data: props.reperes.map(r => ({ xAxis: r.categorie, name: r.libelle })) } } : x),
    // Petit écran : années abrégées (« ’17 ») pour qu'aucune étiquette ne soit masquée (revue UX du jalon 3, 19/11/2026)
    // et, si la légende est dessinée par ECharts, place pour elle sur deux lignes (relecture du 20/11/2026)
    media: [{ query: { maxWidth: 480 }, option: {
      ...(props.toutesEtiquettes ? { xAxis: { axisLabel: { formatter: (v: string) => v.replace(/^20(\d\d)/, '’$1') } } } : {}),
      ...(props.sansLegende ? {} : { grid: { top: 64 } }),
    } }],
    animation: animations,
    animationDuration: 500,
    animationDurationUpdate: 400,
  }
})

function surClic(p: { name?: string; seriesName?: string }) {
  const s = props.series.find(x => x.nom === p.seriesName)
  if (!props.cliquable || s?.inerte) return
  if (p.name) emit('choisir', p.name)
  if (p.seriesName) emit('choisirSerie', p.seriesName)
}
</script>

<template>
  <ClientOnly>
    <VChart :option="option" :autoresize="true" class="graphique" :class="{ cliquable }" :style="hauteur && { height: hauteur }" :aria-label="titre" @click="surClic" />
    <template #fallback><div class="graphique" :style="hauteur && { height: hauteur }" aria-hidden="true" /></template>
  </ClientOnly>
</template>

<style scoped>
.graphique { height: 340px; width: 100%; }
.cliquable { cursor: pointer; }
</style>
