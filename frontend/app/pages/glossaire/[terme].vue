<script setup lang="ts">
// Page de définition d'une notion (phase E4) : définition, usage dans l'observatoire, références, liens.
definePageMeta({ validate: route => !!termeParSlug(String(route.params.terme)) })
const route = useRoute()
const t = computed(() => termeParSlug(String(route.params.terme))!)
const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
// Titre « … : définition » (plan de communication, C1, 19/12/2026 : les requêtes de la Search Console sont de la
// forme « motion de censure définition », « décision dc signification »)
useSeoMeta({ title: () => `${t.value.terme} : définition`, description: () => t.value.court })
useHead(() => ({
  script: [{ type: 'application/ld+json', innerHTML: jsonLd({
    '@context': 'https://schema.org', '@type': 'DefinedTerm', name: t.value.terme, description: t.value.court,
    url: `${site}/glossaire/${t.value.slug}`, inLanguage: 'fr',
    inDefinedTermSet: { '@type': 'DefinedTermSet', name: `Glossaire de ${NOM_SITE}`, url: `${site}/glossaire` },
  }) }],
}))
</script>

<template>
  <article>
    <FilAriane><NuxtLink to="/glossaire">Glossaire</NuxtLink> › {{ t.terme }}</FilAriane>
    <h1>{{ t.terme }}</h1>
    <p class="chapo">{{ t.court }}</p>
    <p v-if="t.indicateur" class="vers-indicateur">
      <NuxtLink :to="t.indicateur.chemin">{{ t.indicateur.question }} Les chiffres sourcés</NuxtLink>
    </p>
    <p v-for="(p, i) in t.definition" :key="i" class="texte">{{ p }}</p>
    <template v-if="t.observatoire">
      <h2>Sur le site</h2>
      <p class="texte">{{ t.observatoire }}</p>
    </template>
    <h2>Références</h2>
    <ul>
      <li v-for="r in t.references" :key="r.libelle"><a :href="r.url" rel="external">{{ r.libelle }}</a></li>
    </ul>
    <h2>Voir aussi</h2>
    <ul class="voir-aussi">
      <li v-for="s in t.voirAussi" :key="s"><NuxtLink :to="`/glossaire/${s}`">{{ termeParSlug(s)?.terme }}</NuxtLink></li>
    </ul>
  </article>
</template>

<style scoped>
.texte { max-width: 50rem; }
.vers-indicateur { font-weight: 600; }
.voir-aussi { display: flex; flex-wrap: wrap; gap: .4rem 1.5rem; padding: 0; list-style: none; }
</style>
