<script setup lang="ts">
// D1 (L6), vue d'ensemble (audit des pages Débats, réponse 3 du porteur du 27/11/2026) : une carte par famille, pour
// comparer les sept d'un coup d'œil (terme dominant de la dernière année, emplois, petite courbe des parts), et une
// page par famille (familles/[famille]) au lieu des sept blocs empilés. Règles inchangées : parts seulement si la
// famille compte au moins 50 emplois dans l'année et le terme au moins 20 sur toute la période (définitions, § 7 bis).
// Sénat (?chambre=senat, jalon 5) : mêmes règles, parts propres au Sénat.
import type { Contexte, FamilleL6 as Famille, TermeL6 as Terme } from '~/utils/listes'

type L6 = Contexte & { seuil_famille: number; seuil_terme: number; familles: Famille[] }
const route = useRoute()
const { senat, requete, t, lien } = useChambre()
const { data, error } = await useFetch<L6>('/api/listes/familles', {
  key: computed(() => `listes-l6-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
const n = (x: number) => x.toLocaleString('fr-FR')
const part = (x: number) => `${x.toLocaleString('fr-FR', { maximumFractionDigits: 0 })} %`
const titre = (f: Famille) => f.famille.charAt(0).toUpperCase() + f.famille.slice(1)
const page = (f: Famille) => lien(`/indicateurs/listes-de-mots/familles/${f.slug}`)

// Anciennes adresses à ancre (/familles#<famille>) : la page de la famille (l'ancre n'atteint pas le serveur)
onMounted(() => {
  const f = data.value?.familles.find(x => `#${x.slug}` === route.hash)
  if (f) navigateTo(page(f), { replace: true })
})

// Carte d'une famille : termes à parts (au plus six, couleurs dans l'ordre de la famille, comme sa page), années à
// parts, terme dominant de la dernière de ces années ; sans année à parts, le terme le plus employé et aucune courbe
const COULEURS = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'cat6'] as const
const avecPart = (x: Terme) => x.par_annee.some(a => a.part !== null)
function carte(f: Famille) {
  const termes = f.termes.filter(avecPart).slice(0, COULEURS.length)
  const annees = f.par_annee.map(a => a.annee).filter(an => termes.some(x => x.par_annee.find(y => y.annee === an)?.part != null))
  const derniere = annees.at(-1)
  const partDe = (x: Terme, an: number) => x.par_annee.find(y => y.annee === an)?.part ?? 0
  const dominant = derniere !== undefined
    ? [...termes].sort((a, b) => partDe(b, derniere) - partDe(a, derniere))[0]!
    : [...f.termes].sort((a, b) => b.emploi - a.emploi)[0]
  // Petite courbe : une ligne par terme, parts de 0 à 100 % (axe commun à toutes les cartes, partant de zéro)
  const L = 160; const H = 48
  const x = (i: number) => annees.length > 1 ? 2 + i * (L - 4) / (annees.length - 1) : L / 2
  const y = (p: number) => H - 2 - p * (H - 4) / 100
  // Le terme dominant en trait plus épais, dessiné en dernier (au-dessus des autres)
  const lignes = termes.map((tm, i) => ({
    couleur: COULEURS[i]!, nom: tm.expression, fort: tm === dominant,
    points: annees.map((an, j) => `${x(j).toFixed(1)},${y(partDe(tm, an)).toFixed(1)}`).join(' '),
  }))
  return {
    f, annees, derniere, dominant, lignes, L, H,
    traces: [...lignes].sort((a, b) => Number(a.fort) - Number(b.fort)),
    partDominant: derniere !== undefined && dominant ? partDe(dominant, derniere) : null,
  }
}
const cartes = computed(() => (data.value?.familles ?? []).map(carte))

useSeoMeta({
  title: () => senat.value ? 'Familles de termes (Sénat)' : 'Familles de termes',
  description: () => `Part de chaque terme dans sa famille (migrations, mondialisation, étrangers sans titre de séjour, renvoi des étrangers, insécurité, militants écologistes, surveillance de l'espace public), par année, dans les débats ${t.value.de} depuis 2017.`,
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Familles de termes" />
    <EnTeteListe titre="Familles de termes" :date="data.import">
      Pour {{ data.familles.length }} sujets, plusieurs termes désignent le même objet, du plus neutre au plus marqué
      (par exemple «&nbsp;étrangers sans titre de séjour&nbsp;» ou «&nbsp;clandestins&nbsp;»)&nbsp;: année par année, la part
      de chaque terme montre lesquels sont préférés dans {{ t.hemicycle }} depuis juin 2017.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque passage est classé par un
        modèle d'intelligence artificielle. Les parts ne sont données que si la famille
        compte au moins {{ data.seuil_famille }} emplois dans l'année, et pour les termes d'au moins
        {{ data.seuil_terme }} emplois sur toute la période&nbsp;; sinon, le nombre d'emplois est donné entre
        parenthèses. <NuxtLink to="/methodologie/listes-de-mots#indicateurs">Méthode</NuxtLink>.</template>
      <template #comment-lire><LignesCommentLireFamilles /></template>
    </EnTeteListe>
    <PredictionsIndicateur code="D1" />

    <h2 id="familles">Les {{ data.familles.length }} familles</h2>
    <p class="invite">Cliquez sur une famille pour voir la part de chaque terme, année par année, ses emplois pour un
      million de mots et le tableau complet.</p>
    <ul class="cartes">
      <li v-for="c in cartes" :key="c.f.slug" class="carte">
        <h3><NuxtLink :to="page(c.f)">{{ titre(c.f) }}</NuxtLink></h3>
        <p v-if="c.dominant && c.partDominant !== null">Terme le plus employé en {{ c.derniere }}&nbsp;:
          <strong>«&nbsp;{{ c.dominant.expression }}&nbsp;»</strong>, {{ part(c.partDominant) }} des emplois de la famille.</p>
        <p v-else-if="c.dominant">Aucune année n'atteint {{ data.seuil_famille }} emplois&nbsp;: pas de parts. Terme le plus
          employé&nbsp;: <strong>«&nbsp;{{ c.dominant.expression }}&nbsp;»</strong>.</p>
        <p class="source">{{ n(c.f.emploi) }} emplois depuis juin 2017, {{ c.f.termes.length }} termes, dont
          {{ n(c.f.gouvernement) }} emplois par un membre du Gouvernement.</p>
        <template v-if="c.annees.length > 1">
          <svg class="courbe" :viewBox="`0 0 ${c.L} ${c.H}`" role="img" preserveAspectRatio="none"
            :aria-label="`Part de chaque terme, de ${c.annees[0]} à ${c.derniere}, de 0 à 100 %`">
            <line x1="0" :x2="c.L" :y1="c.H - 2" :y2="c.H - 2" class="axe" />
            <polyline v-for="l in c.traces" :key="l.nom" :points="l.points" :class="[`serie-${l.couleur}`, { fort: l.fort }]" />
          </svg>
          <p class="source legende-courbe">Parts de {{ c.annees[0] }} à {{ c.derniere }}, de 0 à 100&nbsp;%&nbsp;:
            <template v-for="(l, i) in c.lignes" :key="l.nom"><template v-if="i"> · </template><span :class="`serie-${l.couleur}`"><span
              class="pastille-serie" aria-hidden="true" />{{ l.nom }}</span></template></p>
        </template>
      </li>
    </ul>
    <p class="source">2017 et l'année en cours sont incomplètes. Couleurs attribuées dans l'ordre des termes de chaque
      famille, sans rapport avec les partis.</p>

    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.cartes { list-style: none; padding: 0; display: grid; gap: 1rem; grid-template-columns: 1fr; }
@media (min-width: 40rem) { .cartes { grid-template-columns: repeat(2, 1fr); } }
.cartes h3 { margin: 0 0 .5rem; }
.carte p { margin: .3rem 0; }
.courbe { display: block; width: 100%; height: 4.5rem; margin: .6rem 0 .2rem; overflow: visible; }
.courbe polyline { fill: none; stroke: var(--p); stroke-width: 1.5; opacity: .75; vector-effect: non-scaling-stroke; stroke-linejoin: round; }
.courbe polyline.fort { stroke-width: 3; opacity: 1; }
.courbe .axe { stroke: var(--bordure); stroke-width: 1; vector-effect: non-scaling-stroke; }
.legende-courbe { font-size: .85rem; }
.legende-courbe .pastille-serie { margin-right: .25rem; }
</style>
