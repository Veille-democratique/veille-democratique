<script setup lang="ts">
import type { NuxtError } from '#app'

// Page d'erreur du site (404, 400, 503…), dans la mise en page habituelle. Une API indisponible donne une
// erreur 503 plutôt que des chiffres à zéro (revue du 04/11/2026, I1).
const props = defineProps<{ error: NuxtError }>()
const route = useRoute()
const code = computed(() => props.error.statusCode ?? 500)
const titre = computed(() => code.value === 404 ? 'Page introuvable'
  : code.value === 400 ? 'Adresse incorrecte'
  : code.value === 503 ? 'Données momentanément indisponibles'
  : 'Erreur du site')
const explication = computed(() => code.value === 404 ? "Cette adresse ne correspond à aucune page du site."
  : code.value === 400 ? "Un paramètre de l'adresse n'est pas valide (par exemple une date)."
  : "Les données n'ont pas pu être chargées. Rien n'est affiché plutôt que des chiffres faux : réessayez dans quelques minutes.")
// « noindex » seulement pour une erreur rendue par le serveur (vraie 404, 503…). Une erreur survenue pendant
// l'affichage chez le visiteur n'en porte pas. En effet, Google affiche les pages plus tard, avec des fichiers
// JavaScript que le déploiement suivant a remplacés. Il reçoit alors des 404, et la page d'erreur prenait leur
// place avec « noindex » : 14 pages saines exclues de l'index (Search Console, 26-28/11/2026).
const erreurDuServeur = import.meta.server || useNuxtApp().isHydrating
useSeoMeta({ title: titre, robots: erreurDuServeur ? 'noindex' : undefined })
</script>

<template>
  <NuxtLayout>
    <h1>{{ titre }}</h1>
    <p class="chapo">{{ explication }}</p>
    <p>
      <button v-if="code === 503" type="button" @click="clearError({ redirect: route.fullPath })">Réessayer</button>
      <NuxtLink v-else to="/" @click.prevent="clearError({ redirect: '/' })">Retour à l'accueil</NuxtLink>
    </p>
    <p><small>Code {{ code }}</small></p>
  </NuxtLayout>
</template>
