<script setup lang="ts">
// Rubrique « Conseil constitutionnel » (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.1)
import { MENU } from '#shared/utils/indicateurs'

const entree = MENU.find(m => m.cle === 'C')!
const c = await useChiffresCles()
useSeoMeta({ title: entree.libelle, description: entree.question })
</script>

<template>
  <div>
    <FilAriane />
    <h1>{{ entree.libelle }}</h1>
    <p class="chapo">{{ entree.question }} Décisions du Conseil constitutionnel sur les lois votées, avant leur
      promulgation et après (question prioritaire de constitutionnalité), à jour au {{ c.dateDonnees.value }}.</p>
    <RubriqueIndicateurs rubrique="C">
      <template #C1><strong>{{ pourcent(c.partCensures.value) }}</strong> des lois soumises au Conseil pendant la
        17e législature ont été censurées au moins en partie,
          contre {{ pourcent(c.partCensures15.value) }} pendant la 15e et {{ pourcent(c.partCensures16.value) }} pendant la 16e.</template>
    </RubriqueIndicateurs>
  </div>
</template>
