<script setup lang="ts">
// Balises Open Graph communes à toutes les pages ; titre et description viennent de chaque page
// (plugins/opengraph.ts). Image d'aperçu commune : public/images/apercu-1200x630.png (logo monochrome, mention « non officiel »).
const route = useRoute()
const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
// Page d'indicateur qui a un chiffre clé : image d'aperçu avec ce chiffre (server/routes/apercu, 22/12/2026)
const cle = computed(() => cleApercu(route.path))
useSeoMeta({
  ogSiteName: NOM_COMPLET,
  ogType: 'website',
  ogLocale: 'fr_FR',
  ogUrl: () => `${site}${route.path}`,
  ogImage: () => cle.value ? `${site}/apercu/${cle.value}.png` : `${site}/images/apercu-1200x630.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogImageType: 'image/png',
  ogImageAlt: () => cle.value ? `Chiffre clé de la page, daté, par ${NOM_SITE}, site citoyen non officiel` : `Logo de ${NOM_SITE}, site citoyen non officiel`,
})
// Adresse canonique de chaque page : le chemin sans paramètres. Les filtres (?detail=, ?classe=, ?chambre=…)
// donnent la même page à d'autres adresses ; sans canonique, Google les comptait comme doublons (Search Console,
// 26/11/2026 : 585 pages « en double sans URL canonique »). Exception du 06/12/2026 (décision du porteur) : la vue
// Sénat des pages des listes de mots garde « ?chambre=senat », pour être indexée à part (shared/utils/chambre.ts).
const canonique = () => {
  const chemin = route.path.length > 1 ? route.path.replace(/\/+$/, '') : '/'
  return `${site}${chemin}${route.query.chambre === 'senat' && vueSenat(chemin) ? `?${PARAMETRE_SENAT}` : ''}`
}
useHead({ link: [{ rel: 'canonical', href: canonique }] })
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
