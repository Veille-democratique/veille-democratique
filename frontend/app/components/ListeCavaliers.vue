<script setup lang="ts">
// Liste des décisions de C5 (articles censurés comme cavaliers ou pour la règle de l'entonnoir), avec un filtre par
// motif gardé dans l'adresse (?motif=) : niveaux législature et année des pages des cavaliers (14/11/2026).
import type { DecisionC5 } from '~/composables/useObservatoire'
const props = defineProps<{ decisions: DecisionC5[]; periode: string }>()

const MOTIFS: Record<string, string> = { cavalier: 'Cavaliers législatifs', cavalier_financier: 'Cavaliers financiers ou sociaux', entonnoir: "Règle de l'entonnoir" }
const route = useRoute()
const motif = ref(String(route.query.motif ?? '') in MOTIFS ? String(route.query.motif) : 'tous')
watch(motif, () => navigateTo({ path: route.path, query: motif.value === 'tous' ? {} : { motif: motif.value } }, { replace: true }))
const affichees = computed(() => props.decisions.filter(d => motif.value === 'tous' || d.articles[motif.value]))
const articles = computed(() => motif.value === 'tous'
  ? affichees.value.reduce((t, d) => t + d.total, 0)
  : affichees.value.reduce((t, d) => t + (d.articles[motif.value]?.length ?? 0), 0))
const legende = computed(() => motif.value === 'tous' ? "pour l'un des trois motifs" : `(${MOTIFS[motif.value]!.toLowerCase()})`)
const liste = (as: string[]) => `${pl(as.length, 'article')} ${as.join(', ')}`
</script>

<template>
  <div>
    <fieldset class="filtres">
      <legend>Afficher</legend>
      <label>Motif<select v-model="motif"><option value="tous">Tous les motifs (total)</option>
        <option v-for="(t, k) in MOTIFS" :key="k" :value="k">{{ t }}</option></select></label>
    </fieldset>
    <p class="resume" aria-live="polite"><strong>{{ affichees.length }}</strong> {{ pl(affichees.length, 'décision') }},
      {{ articles }} {{ pl(articles, 'article censuré', 'articles censurés') }}.</p>
    <p v-if="!affichees.length">Aucune décision pour ce motif.</p>
    <TableauDefilant v-else class="large fiches" libelle="Décisions">
      <caption>Décisions {{ periode }}&nbsp;: articles censurés {{ legende }}</caption>
      <thead><tr><th>Décision</th><th>Loi</th><th>Articles censurés</th></tr></thead>
      <tbody>
        <tr v-for="d in affichees" :key="d.decision">
          <td><a :href="d.url" rel="external">{{ d.decision }}</a><br><span class="source">{{ dateCourte(d.date) }}</span></td>
          <td><a v-if="d.loi_url" :href="d.loi_url" rel="external">{{ d.loi }}</a><span v-else>{{ d.loi }}</span></td>
          <td>
            <ul class="motifs">
              <li v-for="(as, k) in d.articles" v-show="motif === 'tous' || motif === k" :key="k"><span class="source">{{ MOTIFS[k] }}&nbsp;:</span> {{ liste(as) }}</li>
            </ul>
          </td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Unité&nbsp;: l'article de la loi déférée visé au dispositif. Un article relevé pour deux motifs compte
      une fois dans le total. <NuxtLink to="/methodologie#indicateur-cavaliers">Méthode</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.motifs { margin: 0; padding-left: 1rem; }
</style>
