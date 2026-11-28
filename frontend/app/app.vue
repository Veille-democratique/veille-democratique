<script setup lang="ts">
// Balises Open Graph communes à toutes les pages ; titre et description viennent de chaque page
// (plugins/opengraph.ts). Image d'aperçu : public/images/apercu-1200x630.png (logo monochrome, mention « non officiel »).
const route = useRoute()
const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
useSeoMeta({
  ogSiteName: NOM_COMPLET,
  ogType: 'website',
  ogLocale: 'fr_FR',
  ogUrl: () => `${site}${route.path}`,
  ogImage: `${site}/images/apercu-1200x630.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogImageType: 'image/png',
  ogImageAlt: `Logo de ${NOM_SITE}, site citoyen non officiel`,
})
// Adresse canonique de chaque page : le chemin sans paramètres. Les filtres (?detail=, ?classe=, ?chambre=…)
// donnent la même page à d'autres adresses ; sans canonique, Google les comptait comme doublons (Search Console,
// 26/11/2026 : 585 pages « en double sans URL canonique »).
const canonique = () => `${site}${route.path.length > 1 ? route.path.replace(/\/+$/, '') : '/'}`
useHead({ link: [{ rel: 'canonical', href: canonique }] })
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
