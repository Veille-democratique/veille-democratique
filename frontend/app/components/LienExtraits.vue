<script setup lang="ts">
// Encart « Lire les N extraits » (audit des pages Débats, réponse 4 du porteur du 27/11/2026) : lien mis en valeur
// vers la page d'extraits de la liste, pleine largeur, fond --accent-clair, filet et texte --accent, icône de
// guillemets servie par le site, nombre en gras, une phrase de contexte et une flèche. Il suit les filtres en cours
// de la page (clic sur une partie de barre : classe, législature, année, orateur ; demande du porteur du
// 27/11/2026) : le nombre et le lien sont ceux des extraits filtrés.
import { NOMS_CLASSES } from '~/utils/listes'

const props = defineProps<{ liste: string; total: number }>()
const { requete } = useChambre()
const { filtres, versPageExtraits, actifs } = useFiltresExtraits()
const vers = computed(() => versPageExtraits(`/indicateurs/listes-de-mots/${props.liste}/extraits`)(filtres.value))
const filtre = computed(() => !!filtres.value.classe || actifs.value.length > 0)
const { data } = await useFetch<{ total: number }>('/api/listes/extraits', {
  query: computed(() => ({ liste: props.liste, compte: true, ...requete.value, ...vers.value.query })),
  key: computed(() => `extraits-compte-${props.liste}-${JSON.stringify(vers.value.query)}`),
})
// Sans filtre, le total de la page sert tant que le compte n'est pas arrivé
const n = computed(() => data.value?.total ?? (filtre.value ? 0 : props.total))
// « Lire les 4 extraits retenus par le filtre », « Lire l'extrait retenu… », « Aucun extrait retenu… »
const titre = computed(() => {
  const k = n.value
  const suite = filtre.value ? (k > 1 ? ' retenus par le filtre' : ' retenu par le filtre') : ''
  if (k === 0) return `Aucun extrait${suite}`
  if (k === 1) return `Lire l'extrait${suite}`
  return `Lire les ${k.toLocaleString('fr-FR')} extraits${suite}`
})
// Filtres en clair, sous le nombre : « emploi · 17e législature · année 2024 · députés »
const description = computed(() => [
  ...(filtres.value.classe ? [NOMS_CLASSES[filtres.value.classe]] : []), ...actifs.value.map(a => a.nom),
].join(' · '))
</script>

<template>
  <NuxtLink :to="vers" class="lien-extraits">
    <svg class="icone" viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false">
      <path fill="currentColor" d="M4 11.5C4 8 6.2 5.6 9.6 4.6l.7 1.6C8.2 7 7.2 8.4 7 10h3v8H4v-6.5Zm10 0c0-3.5 2.2-5.9 5.6-6.9l.7 1.6c-2.1.8-3.1 2.2-3.3 3.8h3v8h-6v-6.5Z" />
    </svg>
    <span class="texte">
      <strong>{{ titre }}</strong>
      <span v-if="filtre" class="contexte">{{ description }}</span>
      <span class="contexte">Chaque passage dans son contexte, avec l'orateur, la séance et le classement.</span>
    </span>
    <span class="fleche" aria-hidden="true">→</span>
  </NuxtLink>
</template>

<style scoped>
.lien-extraits {
  display: flex; align-items: center; gap: 1rem; margin: 2rem 0 1.5rem; padding: 1rem 1.2rem;
  border: 1px solid var(--accent); border-radius: .4rem; background: var(--accent-clair); color: var(--accent);
  text-decoration: none;
}
.lien-extraits:hover .texte strong { text-decoration: underline; }
.icone { flex: none; }
.texte { display: flex; flex-direction: column; gap: .2rem; flex: 1; }
.texte strong { font-size: 1.1rem; }
.contexte { color: var(--encre); font-size: .95rem; }
.fleche { flex: none; font-size: 1.4rem; }
</style>
