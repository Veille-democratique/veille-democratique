<script setup lang="ts">
// C5, niveau législature : articles par année parlementaire DANS la législature (une année à cheval sur deux
// législatures n'y compte que sa part, comme l'indicateur 3), part des lois déférées par année, puis la liste des
// décisions de la législature. Un clic sur une année descend à la liste de l'année (demande du porteur du 14/11/2026).
import type { DecisionC5 } from '~/composables/useObservatoire'

definePageMeta({ validate: route => ['13', '14', '15', '16', '17'].includes(String(route.params.legislature)) })

const BASE = '/indicateurs/conseil-constitutionnel/cavaliers'
const CATEGORIES = [
  { cle: 'cavalier', nom: 'Cavaliers législatifs' },
  { cle: 'cavalier_financier', nom: 'Cavaliers financiers ou sociaux' },
  { cle: 'entonnoir', nom: "Règle de l'entonnoir" },
]
const route = useRoute()
const legislature = computed(() => String(route.params.legislature))
const { data: c5, error } = await useIndicateur('C5', 'legislature_annee')
const { data: decisions, error: eD } = await useFetch<DecisionC5[]>('/api/conseil-constitutionnel/cavaliers', {
  query: { legislature }, key: computed(() => `cavaliers-${legislature.value}`),
})
exigerDonnees(error, eD)

// Années de la législature où des lois ont été déférées (« 15/2018-2019 » → « 2018-2019 »)
const annees = computed(() => [...new Set((c5.value?.valeurs ?? [])
  .filter(v => v.periode.startsWith(`${legislature.value}/`) && v.ventilation === 'lois_deferees' && Number(v.valeur) > 0)
  .map(v => v.periode.slice(legislature.value.length + 1)))].sort())
const per = (a: string) => `${legislature.value}/${a}`
const n = (a: string, v: string) => nombre(c5.value, per(a), v)
const p = (a: string) => pointPart(c5.value, per(a), 'lois_avec/total/part_deferees')
// Ligne « Total » (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const somme = (v: string) => annees.value.reduce((t, a) => t + n(a, v), 0)
const partTotale = computed(() => somme('lois_deferees') ? pourcent(somme('lois_avec/total') / somme('lois_deferees')) : '—')
const partLois = (a: string) => { const x = p(a); return x ? pourcent(x.part) : '—' }
const ouvrir = (i: number) => navigateTo(`${BASE}/${legislature.value}/${annees.value[i]}`)
function choisir(categorie: string) {
  const i = annees.value.indexOf(categorie)
  if (i >= 0) ouvrir(i)
}
const titre = computed(() => `Cavaliers et règle de l'entonnoir — ${legislature.value}e législature`)
useSeoMeta({ title: titre, description: () => `Articles censurés comme cavaliers législatifs, cavaliers financiers ou sociaux, ou pour la règle de l'entonnoir, par année parlementaire de la ${legislature.value}e législature, et liste des décisions.` })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Cavaliers législatifs</NuxtLink> › {{ legislature }}e législature
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Articles censurés parce qu'ils n'avaient pas leur place dans la loi ou y avaient été introduits trop
      tard, dans les décisions DC rendues pendant la {{ legislature }}e législature<template v-if="legislature === '13'"> (à
      partir du 1er janvier 2010)</template>, par année parlementaire (octobre à septembre).</p>

    <p class="invite">Cliquez sur une barre pour afficher la liste des décisions de l'année.</p>
    <GraphiqueBarres :titre="`Articles censurés comme cavaliers ou pour la règle de l'entonnoir (total), ${legislature}e législature, par année parlementaire`"
      :categories="annees" :series="[{ nom: 'Articles censurés (total)', valeurs: annees.map(a => n(a, 'articles/total')), couleur: 'principale' }]"
      cliquable @choisir="choisir" />
    <ActionsGraphique :parent="BASE" tableau="#donnees" methode="/methodologie#indicateur-cavaliers" />

    <TableauDefilant id="donnees" class="large" libelle="Articles censurés par année">
      <caption>Articles censurés par année parlementaire, {{ legislature }}e législature (part limitée à la législature)</caption>
      <thead><tr><th>Année</th><th class="nombre">Lois déférées</th><th class="nombre">Articles (total)</th>
        <th v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ c.nom }}</th><th class="nombre">Lois concernées (part des lois déférées)</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a">
          <td><NuxtLink :to="`${BASE}/${legislature}/${a}`">{{ a }}</NuxtLink></td>
          <td class="nombre">{{ n(a, 'lois_deferees') }}</td><td class="nombre"><strong>{{ n(a, 'articles/total') }}</strong></td>
          <td v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ n(a, `articles/${c.cle}`) }} <span class="source">({{ n(a, `lois_avec/${c.cle}`) }} {{ pl(n(a, `lois_avec/${c.cle}`), 'loi') }})</span></td>
          <td class="nombre">{{ n(a, 'lois_avec/total') }} ({{ partLois(a) }}) <span class="source">{{ marge(p(a)) }}</span></td>
        </tr>
      </tbody>
      <tfoot v-if="annees.length > 1"><tr><th scope="row">Total</th>
        <td class="nombre">{{ somme('lois_deferees') }}</td><td class="nombre">{{ somme('articles/total') }}</td>
        <td v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ somme(`articles/${c.cle}`) }} <span class="source">({{ somme(`lois_avec/${c.cle}`) }} {{ pl(somme(`lois_avec/${c.cle}`), 'loi') }})</span></td>
        <td class="nombre">{{ somme('lois_avec/total') }} ({{ partTotale }})</td></tr></tfoot>
    </TableauDefilant>

    <h2 id="part">Part des lois déférées avec au moins un tel article</h2>
    <!-- Échelle fixe de 0 à 100 % à tous les niveaux, comme l'indicateur 3 (principe 2.6) -->
    <p>Par année, les lois déférées se comptent souvent par dizaines seulement&nbsp;: les marges sont larges, et un écart
      entre deux années peut venir du seul hasard.</p>
    <GraphiqueIntervalles :titre="`Part des lois déférées avec au moins un article censuré comme cavalier ou pour la règle de l'entonnoir, ${legislature}e législature, par année`"
      :categories="annees" :max="1" cliquable @choisir="ouvrir"
      :series="[{ nom: 'Lois déférées concernées', couleur: 'principale', points: annees.map(a => p(a)) }]" />
    <!-- remonter depuis le second graphique : page des législatures, au niveau de son second graphique -->
    <ActionsGraphique :parent="`${BASE}#part`" tableau="#donnees" methode="/methodologie#indicateur-cavaliers" />

    <h2 id="detail">Liste des décisions</h2>
    <ListeCavaliers :decisions="decisions ?? []" :periode="`de la ${legislature}e législature`" />
  </div>
</template>
