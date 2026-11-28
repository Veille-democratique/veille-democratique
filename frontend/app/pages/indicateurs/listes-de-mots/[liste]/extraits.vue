<script setup lang="ts">
// Page d'extraits d'une liste (niveau 2 B de l'audit des pages Débats, réponse 4 du porteur du 27/11/2026) : tous les
// extraits de la liste, filtrables (expression, législature, année, orateur, classe) ; chaque nombre des pages de la
// liste y mène avec ses filtres. Remplace la liste en bas de « Disqualifier les arbitres ».
import { CLASSES, type Classe, type Contexte, type Extrait } from '~/utils/listes'

interface Extraits extends Contexte {
  liste: { code: string; adresse: string; intitule: string }
  expressions: { slug: string; expression: string }[]
  total: number; page: number; par_page: number; comptes: Record<Classe, number>
  occurrences: (Extrait & { expressions: string[] })[]
}
const route = useRoute()
const { senat, requete, t, lien } = useChambre()
const adresse = computed(() => String(route.params.liste))
const nomExpression = (s: string) => data.value?.expressions.find(e => e.slug === s)?.expression ?? s
const { filtres, versExtraits, actifs } = useFiltresExtraits(nomExpression)
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const query = computed(() => {
  const f = filtres.value
  return {
    liste: adresse.value, ...requete.value, page: page.value,
    ...(f.classe ? { classe: f.classe } : {}), ...(f.leg ? { leg: f.leg } : {}), ...(f.expr ? { expr: f.expr } : {}),
    ...(f.orateur ? { orateur: f.orateur } : {}), ...(f.annee ? { annee: f.annee } : {}), ...(f.categorie ? { categorie: f.categorie } : {}),
  }
})
const { data, error } = await useFetch<Extraits>('/api/listes/extraits', {
  key: computed(() => `listes-extraits-${JSON.stringify(query.value)}`), query,
})
// Liste, expression ou filtre inconnus : page introuvable
if (error.value?.statusCode === 404) throw createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
exigerDonnees(error)
const nom = computed(() => data.value ? nomListe(data.value.liste.code, data.value.liste.intitule) : '')
const pages = computed(() => data.value ? Math.max(1, Math.ceil(data.value.total / data.value.par_page)) : 1)
const n = (x: number) => x.toLocaleString('fr-FR')
// Phrase qui redit le nombre affiché : classe choisie, ou toutes les occurrences
const NOMS: Record<Classe, [string, string]> = {
  emploi: ['emploi', 'emplois'], mise_a_distance: ['mise à distance', 'mises à distance'],
  hors_sujet: ['passage hors sujet', 'passages hors sujet'], indecis: ['passage indécis', 'passages indécis'],
}
const quoi = computed(() => {
  const c = filtres.value.classe
  const k = data.value?.total ?? 0
  return c ? `${n(k)} ${NOMS[c][k > 1 ? 1 : 0]}` : `${n(k)} ${pl(k, 'occurrence')}, toutes classes`
})
const pageListe = computed(() => lien(`/indicateurs/listes-de-mots/${adresse.value}`))
// Aucun filtre de classe : on rappelle que seuls les emplois sont comptés dans les chiffres de la liste
const toutesClasses = computed(() => !filtres.value.classe && CLASSES.some(c => c !== 'emploi' && (data.value?.comptes[c] ?? 0) > 0))

useSeoMeta({
  title: () => `Extraits : ${nom.value}${senat.value ? ' (Sénat)' : ''}`,
  description: () => `Extraits des débats ${t.value.de} où une expression de la liste « ${nom.value} » est employée ou citée, avec l'orateur, la séance et le classement.`,
  robots: () => Object.keys(route.query).some(k => k !== 'chambre') ? 'noindex, follow' : undefined,
})
</script>

<template>
  <div v-if="data">
    <FilAriane>
      <NuxtLink :to="pageListe">{{ nom }}</NuxtLink> › <span aria-current="page">Extraits</span>
    </FilAriane>
    <h1>Extraits&nbsp;: {{ nom }}</h1>
    <SelecteurChambre />
    <p class="reponse"><strong>{{ quoi }}</strong>{{ actifs.length ? ', avec les filtres ci-dessous' : '' }}, dans
      {{ t.hemicycle }} depuis juin 2017, du plus ancien au plus récent.
      <template v-if="toutesClasses">Seuls les emplois sont comptés dans les chiffres de la liste&nbsp;; les autres
        classes sont montrées pour vérifier le classement.</template></p>
    <p class="avertissement" role="note">Classement automatisé, à vérifier&nbsp;: chaque extrait est classé par un modèle
      d'intelligence artificielle, qui donne sa justification sous l'extrait. <NuxtLink to="/methodologie/listes-de-mots">Méthode et limites</NuxtLink>.</p>

    <h2 id="extraits">Extraits</h2>
    <FiltresExtraits :filtres="filtres" :actifs="actifs" :comptes="data.comptes" :vers="versExtraits" />
    <nav v-if="data.expressions.length > 1" class="expressions" aria-label="Filtrer par expression">
      <span>Expression&nbsp;:</span>
      <NuxtLink v-for="e in data.expressions" :key="e.slug" :to="versExtraits({ ...filtres, expr: e.slug })"
        :aria-current="filtres.expr === e.slug ? 'true' : undefined">{{ e.expression }}</NuxtLink>
    </nav>
    <p class="source">{{ n(data.total) }} {{ pl(data.total, 'extrait') }}<template v-if="pages > 1">&nbsp;; page
      {{ data.page }} sur {{ pages }}</template>.</p>
    <ExtraitListe v-for="o in data.occurrences" :key="o.uid" :o="o" />
    <nav v-if="pages > 1" class="pagination" aria-label="Pages des extraits">
      <NuxtLink v-if="data.page > 1" :to="versExtraits(filtres, data.page - 1)">‹ page précédente</NuxtLink>
      <span>page {{ data.page }} sur {{ pages }}</span>
      <NuxtLink v-if="data.page < pages" :to="versExtraits(filtres, data.page + 1)">page suivante ›</NuxtLink>
    </nav>
    <p><NuxtLink :to="pageListe">‹ Retour à «&nbsp;{{ nom }}&nbsp;»</NuxtLink></p>
    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.reponse { font-size: 1.15rem; max-width: 50rem; margin: .6rem 0 1rem; }
.expressions { display: flex; flex-wrap: wrap; gap: .3rem .8rem; margin: .8rem 0; font-size: .95rem; }
.expressions a[aria-current] { font-weight: 600; }
.pagination { display: flex; gap: 1.5rem; flex-wrap: wrap; margin: 1rem 0; }
</style>
