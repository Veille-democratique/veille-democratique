<script setup lang="ts">
// Glossaire : liste des notions, chacune avec sa page (/glossaire/<terme>).
const site = String(useRuntimeConfig().public.siteUrl).replace(/\/$/, '')
const termes = [...GLOSSAIRE].sort((a, b) => a.terme.localeCompare(b.terme, 'fr'))
useSeoMeta({ title: 'Glossaire', description: "Définitions courtes et sourcées des notions utilisées par le site : 49.3, motion de censure, législature, décision DC…" })
useHead({
  script: [{ type: 'application/ld+json', innerHTML: jsonLd({
    '@context': 'https://schema.org', '@type': 'DefinedTermSet', name: `Glossaire de ${NOM_SITE}`,
    url: `${site}/glossaire`, inLanguage: 'fr',
    hasDefinedTerm: termes.map(t => ({ '@type': 'DefinedTerm', name: t.terme, description: t.court, url: `${site}/glossaire/${t.slug}` })),
  }) }],
})
</script>

<template>
  <div>
    <FilAriane page="Glossaire" />
    <h1>Glossaire</h1>
    <p class="chapo">Les notions utilisées par le site, expliquées en quelques lignes, avec le texte de référence.</p>
    <dl class="liste-termes">
      <template v-for="t in termes" :key="t.slug">
        <dt><NuxtLink :to="`/glossaire/${t.slug}`">{{ t.terme }}</NuxtLink></dt>
        <dd>{{ t.court }}</dd>
      </template>
    </dl>
  </div>
</template>

<style scoped>
.liste-termes { max-width: 50rem; }
.liste-termes dt { font-weight: 600; margin-top: 1rem; }
.liste-termes dd { margin: .2rem 0 0; color: var(--encre-douce); }
</style>
