<script setup lang="ts">
// Rubrique « Gouvernement et Parlement » (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.1)
import { MENU } from '#shared/utils/indicateurs'
import type { PageFigee } from '#shared/utils/sourcesFigees'

const entree = MENU.find(m => m.cle === 'G')!
const c = await useChiffresCles()
const { data: figees } = await useSourcesFigees()
const au = (page: PageFigee) => { const a = arretSource(figees.value, [page]); return a ? `, au ${dateFr(a.date)}` : '' }
useSeoMeta({ title: entree.libelle, description: entree.question })
</script>

<template>
  <div>
    <FilAriane />
    <h1>{{ entree.libelle }}</h1>
    <p class="chapo">{{ entree.question }} Données de l'Assemblée nationale, du Sénat et du Journal officiel, sur la période propre à chaque indicateur, à jour au {{ c.dateDonnees.value }}<ReserveSourceFigee :pages="['49-3', 'motions-de-censure', 'procedure-acceleree']" />.</p>
    <RubriqueIndicateurs rubrique="G">
      <template #G1><strong>{{ c.engagements.value }}</strong> {{ pl(c.engagements.value, 'engagement') }} pendant la 17e législature{{ au('49-3') }}.</template>
      <template #G2><strong>{{ c.motionsDeposees.value }}</strong> {{ pl(c.motionsDeposees.value, 'motion') }} {{ pl(c.motionsDeposees.value, 'déposée') }}
        pendant la 17e législature{{ au('motions-de-censure') }}, dont <strong>{{ c.motionsAdoptees.value }}</strong> {{ pl(c.motionsAdoptees.value, 'adoptée') }}.</template>
    </RubriqueIndicateurs>
  </div>
</template>
