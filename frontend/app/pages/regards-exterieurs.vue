<script setup lang="ts">
// Rubrique « Regards extérieurs » (décision du porteur du 18/12/2026) : institutions extérieures à la France qui
// jugent ou contrôlent l'État français, à commencer par la Cour européenne des droits de l'homme (R1). Elle prend
// dans le menu la place des thèmes, passés sous la synthèse.
import { MENU } from '#shared/utils/indicateurs'

const entree = MENU.find(m => m.cle === 'R')!
useSeoMeta({ title: entree.libelle, description: entree.question })
</script>

<template>
  <div>
    <FilAriane />
    <h1>{{ entree.libelle }}</h1>
    <p class="chapo">{{ entree.question }} Arrêts de la Cour européenne des droits de l’homme contre la France&nbsp;: la
      Cour, juridiction du Conseil de l’Europe, juge l’État français au regard de la Convention européenne des droits de
      l’homme, après épuisement des recours devant les juridictions françaises. Elle n’a aucun lien avec le Conseil
      constitutionnel, qui juge les lois au regard de la Constitution.</p>
    <RubriqueIndicateurs rubrique="R" />
  </div>
</template>
