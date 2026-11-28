<script setup lang="ts">
// Page d'un thème du Sénat : lois promulguées de la période étudiée et ce que l'observatoire en sait (49.3,
// motions de censure, décision DC). Faits seulement, sans commentaire (décision du porteur du 06/11/2026).
import type { ThemeSenat } from '~/composables/useObservatoire'

interface LoiTheme {
  numero: string; titre: string; date_promulgation: string; nature: string; legislature: number
  url_legifrance: string; url_senat: string; themes: ThemeSenat[]; engagements_49_3: number; motions: number
  decision: { numero: string; issue: string; reserves: boolean; url: string } | null
  // Jalon 2 (15/11/2026) : articles censurés comme cavaliers ou pour l'entonnoir (C5) ; censures au fond en QPC
  // (C3b), `probable` quand la décision ne désigne pas la loi (rattachement par l'historique Légifrance)
  cavaliers: number; qpc: { decision: string; date: string; url: string; probable: boolean }[]
}
const route = useRoute()
const slug = computed(() => String(route.params.slug))
const { data: t, error } = await useFetch<{ slug: string; libelle: string; lois: LoiTheme[] }>(() => `/api/themes/${encodeURIComponent(slug.value)}`, { key: computed(() => `theme-${slug.value}`) })
if (error.value?.statusCode === 404) throw createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
exigerDonnees(error)
const lois = computed(() => t.value?.lois ?? [])
const avec493 = computed(() => lois.value.filter(l => l.engagements_49_3).length)
const deferees = computed(() => lois.value.filter(l => l.decision))
const censurees = computed(() => deferees.value.filter(l => ['nc_partielle', 'nc_totale'].includes(l.decision!.issue)).length)
const avecCavaliers = computed(() => lois.value.filter(l => l.cavaliers).length)
const censureesQpc = computed(() => lois.value.filter(l => l.qpc.some(q => !q.probable)).length)
const probablesQpc = computed(() => lois.value.filter(l => l.qpc.length && l.qpc.every(q => q.probable)).length)
const NATURES: Record<string, string> = { ordinaire: 'ordinaire', organique: 'organique', finances: 'de finances', financement_ss: 'de financement de la sécurité sociale', traite: 'autorisant un traité', constitutionnelle: 'constitutionnelle' }
useSeoMeta({ title: () => `Thème « ${t.value?.libelle ?? ''} »`, description: () => `Lois promulguées sur le thème « ${t.value?.libelle} » (thème attribué par le Sénat), recours au 49.3 et décisions du Conseil constitutionnel, ${periodeBornes()} législature.` })
</script>

<template>
  <div v-if="t">
    <FilAriane>{{ t.libelle }}</FilAriane>
    <h1>Thème «&nbsp;{{ t.libelle }}&nbsp;»</h1>
    <p class="chapo">Lois promulguées pendant les {{ periodeEnumeree() }} législatures auxquelles le Sénat attribue ce thème&nbsp;:
      <strong>{{ lois.length }}</strong> {{ pl(lois.length, 'loi') }}&nbsp;; <strong>{{ avec493 }}</strong> {{ pl(avec493, 'a', 'ont') }} fait l'objet
      d'au moins un <Terme slug="article-49-alinea-3">engagement de responsabilité (49.3)</Terme> sur {{ pl(avec493, 'son', 'leur') }} texte&nbsp;;
      <strong>{{ deferees.length }}</strong>
      {{ pl(deferees.length, 'déférée', 'déférées') }} au <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>, dont
      <strong>{{ censurees }}</strong> {{ pl(censurees, 'censurée') }} au moins partiellement, et <strong>{{ avecCavaliers }}</strong>
      avec au moins un article censuré comme <Terme slug="cavalier-legislatif">cavalier</Terme> ou pour la
      <Terme slug="regle-de-l-entonnoir">règle de l'entonnoir</Terme>&nbsp;; <strong>{{ censureesQpc }}</strong>
      {{ pl(censureesQpc, 'censurée') }} au moins en partie après {{ pl(censureesQpc, 'sa', 'leur') }} promulgation sur une
      <Terme slug="qpc">QPC</Terme> qui {{ pl(censureesQpc, 'la', 'les') }} désigne<template v-if="probablesQpc">, plus
      <strong>{{ probablesQpc }}</strong> par rattachement probable</template>.</p>

    <TableauDefilant class="large" libelle="Lois du thème">
      <caption>Lois du thème «&nbsp;{{ t.libelle }}&nbsp;», de la plus récente à la plus ancienne</caption>
      <thead><tr><th>Promulgation</th><th>Loi</th><th class="nombre">Législature</th><th>49.3 sur le texte</th><th>Conseil constitutionnel</th><th>Source</th></tr></thead>
      <tbody>
        <tr v-for="l in lois" :key="l.numero">
          <td class="date">{{ dateCourte(l.date_promulgation) }}</td>
          <td><a v-if="l.url_legifrance" :href="l.url_legifrance" rel="external">Loi {{ NATURES[l.nature] }} n° {{ l.numero }}</a><span v-else>Loi n° {{ l.numero }}</span>
            <span class="titre-loi"> {{ typo(l.titre) }}</span>
            <EtiquettesThemes :themes="l.themes.filter(x => x.slug !== t!.slug)" /></td>
          <td class="nombre">{{ l.legislature }}e</td>
          <td>{{ l.engagements_49_3 ? `${l.engagements_49_3} ${pl(l.engagements_49_3, 'engagement')}, ${l.motions} ${pl(l.motions, 'motion')}` : '—' }}</td>
          <td><a v-if="l.decision" :href="l.decision.url" rel="external">{{ l.decision.numero }} DC</a>
            <span v-if="l.decision">&nbsp;: {{ ISSUES[l.decision.issue]?.libelle }}{{ l.decision.reserves ? ', avec réserves' : '' }}</span><span v-else>non déférée</span>
            <span v-if="l.cavaliers" class="ligne">dont {{ l.cavaliers }} {{ pl(l.cavaliers, 'article censuré', 'articles censurés') }} comme cavalier ou pour l'entonnoir</span>
            <span v-for="q in l.qpc" :key="q.decision" class="ligne">censure en QPC&nbsp;: <a :href="q.url" rel="external">{{ q.decision }}</a>
              du {{ dateCourte(q.date) }}<template v-if="q.probable"> (rattachement probable)</template></span></td>
          <td class="source"><a v-if="l.url_senat" :href="l.url_senat" rel="external">dossier au Sénat</a></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Thèmes&nbsp;: Sénat (<a href="https://data.senat.fr/dosleg/" rel="external">data.senat.fr</a>, Licence ouverte), rattachés par le
      numéro de la loi. 49.3 et motions&nbsp;: dossiers législatifs de l'Assemblée nationale&nbsp;; décisions&nbsp;: fonds CONSTIT (DILA)
      (<NuxtLink to="/methodologie">méthodologie</NuxtLink>). Cavaliers&nbsp;: articles comptés par l'indicateur «&nbsp;
      «&nbsp;<NuxtLink to="/indicateurs/conseil-constitutionnel/cavaliers">Cavaliers législatifs</NuxtLink>&nbsp;»&nbsp;; censures en QPC&nbsp;: lois comptées par l'indicateur
      «&nbsp;<NuxtLink to="/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable">Lois censurées sans contrôle préalable</NuxtLink>&nbsp;», le rattachement probable
      venant de l'historique des articles sur Légifrance quand la décision ne désigne pas la loi.</p>
  </div>
</template>

<style scoped>
.titre-loi { display: block; color: var(--encre-douce); }
.ligne { display: block; }
</style>
