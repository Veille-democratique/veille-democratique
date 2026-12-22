<script setup lang="ts">
// Chiffres clés (plan de communication du 22/12/2026, étape 1) : dix phrases datées, prêtes à copier avec leur
// source. Contenu calculé dans shared/utils/chiffresCles.ts, commun avec les images d'aperçu des liens.
import { LECTURES, FABRIQUES, chiffresCles, type ChiffreCle, type CodeLu, type IndicateurLu, type Lus } from '#shared/utils/chiffresCles'

useSeoMeta({
  title: 'Chiffres clés à citer : 49.3, ordonnances, Conseil constitutionnel',
  description: 'Dix chiffres datés et sourcés sur le 49.3, les motions de censure, les ordonnances et le contrôle des lois par le Conseil constitutionnel, prêts à copier.',
})
// Les phrases sont calculées au chargement des données : la page n'embarque pas les indicateurs entiers (NUXT_E8006)
const { data, error } = await useAsyncData('chiffres-cles', async () => {
  const codes = Object.keys(LECTURES) as CodeLu[]
  const lus = await Promise.all(codes.map(c => $fetch<IndicateurLu>(`/api/indicateurs/${c}`, { query: { periode_type: LECTURES[c] } })))
  return chiffresCles(Object.fromEntries(codes.map((c, i) => [c, lus[i]])) as Lus)
})
exigerDonnees(error)
const chiffres = computed(() => data.value ?? [])
if (import.meta.server && !error.value && chiffres.value.length !== FABRIQUES.length)
  console.error(`chiffres clés : ${chiffres.value.length} phrases sur ${FABRIQUES.length}`)

const citation = (c: ChiffreCle) =>
  `${c.phrase} (${NOM_SITE}, site citoyen non officiel, d'après les données suivantes\u00a0: ${c.source}\u00a0; calcul du ${dateFr(c.date)}, https://${DOMAINE}${c.page})`
const copie = ref('')
const echec = ref('')
async function copier(c: ChiffreCle) {
  copie.value = echec.value = ''
  try { await navigator.clipboard.writeText(citation(c)); copie.value = c.cle } catch { echec.value = c.cle }
}
</script>

<template>
  <div class="texte">
    <FilAriane page="Chiffres clés" />
    <h1>Chiffres clés</h1>
    <p class="chapo">Dix phrases à reprendre telles quelles, avec leur date et leur source. Chacune renvoie à la page
      où chaque fait compté est lié à son document officiel. Les nombres sont recalculés chaque nuit&nbsp;: gardez la
      date en les citant.</p>
    <ol class="chiffres">
      <li v-for="c in chiffres" :id="c.cle" :key="c.cle" class="carte">
        <p class="phrase">{{ typo(c.phrase) }}</p>
        <p class="champ">{{ typo(c.champ) }}</p>
        <p class="champ">Source&nbsp;: {{ c.source }}. Calcul du {{ dateFr(c.date) }}.
          <NuxtLink :to="c.page">Vérifier sur la page de l'indicateur</NuxtLink></p>
        <p class="copie">
          <button type="button" :aria-label="`Copier la phrase et sa source : ${c.legende}`" @click="copier(c)">Copier la phrase et sa source</button>
          <span role="status">{{ copie === c.cle ? 'Copié' : echec === c.cle ? 'Copie refusée par le navigateur : sélectionnez le texte' : '' }}</span>
        </p>
      </li>
    </ol>
    <p>Le site ne tire pas de conclusion de ces nombres. Pour les lire avec leurs limites&nbsp;:
      <NuxtLink to="/comprendre/comment-lire-les-chiffres">comment lire les chiffres</NuxtLink>,
      <NuxtLink to="/methodologie">méthodologie</NuxtLink> et <NuxtLink to="/citer">citer le site</NuxtLink>.
      Une erreur&nbsp;? <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.</p>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
.chiffres { list-style: none; padding: 0; display: grid; gap: 1rem; }
.phrase { margin-top: 0; font-size: 1.1rem; }
.champ { color: var(--encre-douce); font-size: .92rem; margin: .4rem 0; }
.copie { display: flex; flex-wrap: wrap; align-items: center; gap: .8rem; margin: .6rem 0 0; }
.copie button { font: inherit; min-height: 2.75rem; padding: .3rem .9rem; border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond); color: var(--accent); cursor: pointer; }
.copie button:hover { background: var(--accent-clair); }
</style>
