<script setup lang="ts">
// Avis aux lecteurs quand la source n'a pas republié un fichier depuis au moins 3 jours (demande du porteur du
// 17/12/2026) : les faits plus récents manquent à la page. Sans réponse de l'API, rien n'est affiché.
// legislature : celle de la page, s'il y en a une ; l'avis ne concerne que la législature du fichier
// court : une ligne au-dessus du graphique, qui mène à l'avis complet placé dessous (24/12/2026)
const props = defineProps<{ page: string; legislature?: number; court?: boolean }>()
const { data } = await useSourcesFigees()
const avis = computed(() => (data.value ?? []).filter(f => props.page in f.pages && (!props.legislature || props.legislature === f.legislature)))
</script>

<template>
  <template v-if="court">
    <p v-for="f in avis" :key="f.fichier" class="avertissement court" role="note">
      <strong>Données de l'{{ f.source }} arrêtées au {{ dateFr(f.publie_le) }}.</strong> <a href="#source-figee">Détail</a>
    </p>
  </template>
  <p v-for="(f, i) in avis" v-else :id="i ? undefined : 'source-figee'" :key="f.fichier" class="avertissement" role="note">
    <strong>Données en attente.</strong> L'{{ f.source }} n'a pas mis à jour ses données
    (<a :href="`/sources-et-corrections#collectes`">fichier {{ f.fichier }}</a>, {{ f.legislature }}e législature)
    depuis le {{ dateFr(f.publie_le) }}, il y a {{ f.jours }}&nbsp;jours&nbsp;: {{ f.pages[page] }} n'apparaissent pas
    encore sur cette page. Elle sera complétée à la première collecte de nuit qui suivra cette mise à jour.
  </p>
</template>
