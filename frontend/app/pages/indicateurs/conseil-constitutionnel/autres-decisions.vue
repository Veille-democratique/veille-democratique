<script setup lang="ts">
// Décisions DC qui ne portent pas sur des lois, hors taux de censure (indicateur I3) : traités (article 54, DC01)
// et règlements des assemblées (DC02). Page séparée décidée par le porteur le 05/11/2026.
import type { Decision } from '~/composables/useObservatoire'

const BASE = '/indicateurs/conseil-constitutionnel'
const { data: traites, error: erreurTraites } = await useFetch<Decision[]>('/api/traites', { key: 'traites' })
const { data: reglements, error: erreurReglements } = await useFetch<Decision[]>('/api/decisions', {
  query: { nature: 'DC02' }, key: 'reglements',
})
exigerDonnees(erreurTraites, erreurReglements)

const debutPeriode = LEGISLATURES[0]
// Règlements : période étudiée seulement (le fonds CONSTIT remonte bien avant la 15e législature)
const reglementsPeriode = computed(() => (reglements.value ?? []).filter(d => LEGISLATURES.includes(String(d.legislature))).reverse())
const titre = 'Autres décisions du Conseil constitutionnel : traités et règlements des assemblées'
const description = 'Décisions du Conseil constitutionnel sur des engagements internationaux (article 54) et sur les règlements de l\'Assemblée nationale et du Sénat (article 61), présentées à part du contrôle des lois.'
useDataset({ nom: () => titre, description: () => description, csv: '/api/export/decisions.csv' })
useSeoMeta({ title: titre, description })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Contrôle des lois avant leur promulgation</NuxtLink> › Autres décisions
    </FilAriane>
    <h1>Autres décisions du Conseil constitutionnel</h1>
    <p class="chapo">
      Outre les lois, le <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme> rend des
      <Terme slug="decision-dc">décisions DC</Terme> sur des traités et sur les règlements des assemblées.
      Elles sont présentées ici, à part&nbsp;: elles n'entrent pas dans la part des censures, calculée sur les lois
      (<NuxtLink :to="BASE">contrôle des lois</NuxtLink>).
    </p>

    <h2>Règlements des assemblées</h2>
    <p>Toute résolution modifiant le règlement de l'Assemblée nationale ou du Sénat est obligatoirement soumise au
      Conseil constitutionnel avant sa mise en application (article 61 de la Constitution).</p>
    <TableauDefilant libelle="Décisions sur les règlements des assemblées">
      <caption>Décisions sur les règlements des assemblées, {{ debutPeriode }}e à {{ LEGISLATURES.at(-1) }}e législature</caption>
      <thead><tr><th>Date</th><th>Décision</th><th>Résolution</th><th class="nombre">Législature</th><th>Libellé de la source</th></tr></thead>
      <tbody>
        <tr v-for="d in reglementsPeriode" :key="d.ecli">
          <td class="date">{{ dateCourte(d.date) }}</td><td><a :href="d.url" rel="external">{{ d.numero }}</a></td>
          <td>{{ typo(d.titre) }}</td><td class="nombre">{{ d.legislature }}e</td><td class="source">{{ d.solution_source }}</td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2>Traités (article 54)</h2>
    <p>Pour un traité, une non-conformité signifie qu'une révision de la Constitution est nécessaire avant la
      ratification, et non une censure. Les décisions antérieures à la {{ debutPeriode }}e législature sont
      indiquées pour mémoire.</p>
    <TableauDefilant libelle="Décisions sur des traités">
      <caption>Décisions sur des traités</caption>
      <thead><tr><th>Date</th><th>Décision</th><th>Traité</th><th class="nombre">Législature</th><th>Issue</th></tr></thead>
      <tbody>
        <tr v-for="d in [...(traites ?? [])].reverse()" :key="d.ecli">
          <td class="date">{{ dateCourte(d.date) }}</td><td><a :href="d.url" rel="external">{{ d.numero }}</a></td>
          <td>{{ typo(d.titre) }}</td><td class="nombre">{{ d.legislature }}e</td><td>{{ d.solution_source }}</td>
        </tr>
      </tbody>
    </TableauDefilant>

    <p class="source">
      Source&nbsp;: fonds CONSTIT (DILA), nature des décisions lue dans les métadonnées (DC01&nbsp;: traités&nbsp;; DC02&nbsp;: règlements).
      <a href="/api/export/decisions.csv">Télécharger les données (CSV)</a>.
    </p>
  </div>
</template>
