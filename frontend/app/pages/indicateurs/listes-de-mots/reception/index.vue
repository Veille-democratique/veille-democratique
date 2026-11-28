<script setup lang="ts">
// D4 : réception en séance (docs/jalon5/reception-en-seance.md, règle et indice écrits avant le calcul, 26/11/2026).
// Assemblée seulement : le format des notes de réaction du Sénat n'a pas été examiné. Pas de graphique : peu de cas
// par législature (souvent moins de vingt) : le graphique donne chaque indice avec sa marge à 95 % (décision du
// porteur du 26/11/2026), qui rend visible cette fragilité ; le tableau donne toujours le nombre de cas.
import type { Contexte } from '~/utils/listes'
import type { PointIntervalle } from '~/composables/useObservatoire'

interface Ligne {
  legislature: number; emplois: number; applaudissements: number; protestations: number
  indice_applaudissements: number | null; indice_protestations: number | null
  marge_applaudissements: [number, number] | null; marge_protestations: [number, number] | null
}
interface Liste { liste: string; code: string; adresse: string; intitule: string; famille: boolean; slug: string; par_legislature: Ligne[] }
interface Base { legislature: number; mots_tires: number; applaudissements: number; protestations: number; taux_applaudissements: number; taux_protestations: number }
type Reception = Contexte & { seuil: number; graine: number | null; base: Base[]; listes: Liste[] }

const route = useRoute()
const senat = computed(() => route.query.chambre === 'senat')
// À la place du choix de la chambre (gabarit C de l'audit des pages Débats, 27/11/2026) : la chambre seule mesurée
const seuleChambre = computed(() => "Assemblée nationale seulement\u00a0: les notes de réaction des comptes rendus du Sénat n'ont pas encore été examinées."
  + (senat.value ? ' Les chiffres ci-dessous sont ceux de l\'Assemblée.' : ''))
const { data, error } = await useFetch<Reception>('/api/listes/reception', { key: 'listes-reception' })
exigerDonnees(error)
const n = (x: number) => x.toLocaleString('fr-FR')
const indice = (x: number | null) => x === null ? '—' : x.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const part = (k: number, e: number) => e ? `${(100 * k / e).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %` : '—'
const taux = (x: number) => `${x.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} %`
const nom = (l: Liste) => l.famille ? `famille «\u00a0${l.intitule}\u00a0»` : l.intitule
const page = (l: Liste) => l.famille ? `/indicateurs/listes-de-mots/familles/${l.slug}` : `/indicateurs/listes-de-mots/${l.adresse}`
const extraits = (l: Liste, leg: number, reaction: string) =>
  ({ path: '/indicateurs/listes-de-mots/reception/extraits', query: { liste: l.liste, leg, reaction } })
// Graphiques : listes ayant au moins un indice publié ; une série par législature, même axe pour les deux
type Cle = 'applaudissements' | 'protestations'
const COULEURS = ['cat1', 'cat2', 'cat3'] as const
const enGraphique = computed(() => (data.value?.listes ?? []).filter(l => l.par_legislature.some(x => x.indice_applaudissements !== null)))
const legislatures = computed(() => [...new Set(enGraphique.value.flatMap(l => l.par_legislature.map(x => x.legislature)))].sort())
// libellé sur deux lignes au plus (axe des catégories, mobile compris)
function deuxLignes(t: string) {
  const mots = t.split(' ')
  if (t.length <= 14 || mots.length < 2) return t
  let i = 1
  while (i < mots.length - 1 && mots.slice(0, i + 1).join(' ').length <= t.length / 2) i++
  return `${mots.slice(0, i).join(' ')}\n${mots.slice(i).join(' ')}`
}
// I8 a : « Placer un adversaire hors de la communauté politique » abrégé sur l'axe (le tableau garde l'intitulé)
const categories = computed(() => enGraphique.value.map(l => deuxLignes(l.intitule.replace(/^Placer un adversaire /, ''))))
function point(l: Liste, leg: number, cle: Cle): PointIntervalle | null {
  const x = l.par_legislature.find(y => y.legislature === leg)
  const v = x?.[`indice_${cle}`], m = x?.[`marge_${cle}`]
  return x && v != null && m ? { part: v, basse: m[0], haute: m[1], k: x[cle], n: x.emplois } : null
}
const series = (cle: Cle) => legislatures.value.map((leg, i) => ({
  nom: `${leg}e législature`, couleur: COULEURS[i % 3]!, points: enGraphique.value.map(l => point(l, leg, cle)),
}))
const maxIndice = computed(() => 5 * Math.ceil(Math.max(2, ...enGraphique.value.flatMap(l => l.par_legislature.flatMap(x =>
  [x.marge_applaudissements?.[1] ?? 0, x.marge_protestations?.[1] ?? 0]))) / 5))
const fonctions = computed(() => (data.value?.listes ?? []).filter(l => !l.famille))
const familles = computed(() => (data.value?.listes ?? []).filter(l => l.famille))

useSeoMeta({
  title: 'Réception en séance',
  description: "Part des emplois de chaque liste de mots suivis d'applaudissements, ou de protestations et exclamations, dans l'hémicycle de l'Assemblée nationale, comparée à un passage ordinaire de la même législature, depuis 2017.",
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Réception en séance" />
    <EnTeteListe titre="Réception en séance" :date="data.import" :seule-chambre="seuleChambre">
      Le compte rendu de l'Assemblée nationale note la réaction de la salle après certaines phrases
      («&nbsp;Applaudissements&nbsp;», «&nbsp;Protestations&nbsp;», «&nbsp;Exclamations&nbsp;»…). Pour chaque liste, cette page
      compare la part des emplois suivis d'une réaction à celle d'un passage ordinaire de la même législature&nbsp;: un
      indice de 1 signifie autant de réactions, un indice de 2, deux fois plus.
      <template #avertissement>Mesure fragile, à lire avec le nombre de cas&nbsp;: quand moins d'une dizaine
      d'emplois sont suivis d'une réaction, l'indice change beaucoup pour un cas de plus ou de moins. L'indice n'est donné
      qu'à partir de {{ data.seuil }} emplois dans la législature. Une exclamation peut venir des bancs qui approuvent&nbsp;:
      l'indice mesure l'agitation de la salle, pas le désaccord. Les emplois sont classés par un modèle d'intelligence
      artificielle&nbsp;; les notes de réaction sont écrites par les services de l'Assemblée.
      <NuxtLink to="/methodologie/listes-de-mots#reception">Méthode</NuxtLink>.</template>
      <template #comment-lire>
      <li>L'indice ne dit ni qui réagit ni pourquoi&nbsp;: des applaudissements peuvent venir du groupe de l'orateur, des
        exclamations de ses opposants ou de ses soutiens.</li>
      <li>La réaction lue est la première note de réaction dans les deux phrases qui suivent l'expression&nbsp;; elle peut
        répondre à la phrase suivante plutôt qu'à l'expression elle-même.</li>
      <li>Les rires et les sourires ne sont pas comptés.</li>
      <li>Les comptes ne valent que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</li>
    </template>
    </EnTeteListe>

    <template v-if="enGraphique.length">
      <h2 id="graphiques">Indices et marges</h2>
      <p class="source">Un point par législature, prolongé de sa <Terme slug="marge-d-incertitude">marge à 95&nbsp;%</Terme>&nbsp;; la ligne tiretée marque 1, la
        réaction d'un passage ordinaire. Listes et législatures d'au moins {{ data.seuil }} emplois seulement.</p>
      <h3>Suivis d'applaudissements</h3>
      <GraphiqueIntervalles titre="Indice des emplois suivis d'applaudissements, par liste et par législature"
        :categories="categories" :series="series('applaudissements')" :max="maxIndice" indice :reference="1"
        unite="emplois suivis d'applaudissements" />
      <h3>Suivis de protestations ou exclamations</h3>
      <GraphiqueIntervalles titre="Indice des emplois suivis de protestations ou exclamations, par liste et par législature"
        :categories="categories" :series="series('protestations')" :max="maxIndice" indice :reference="1"
        unite="emplois suivis de protestations ou exclamations" />
      <ActionsGraphique tableau="#donnees" methode="/methodologie/listes-de-mots#reception" />
      <p class="source"><Terme slug="marge-d-incertitude">Marge à 95&nbsp;%</Terme> (méthode de Wilson) de la part des
        emplois suivis de la réaction, divisée par le taux de base de la législature&nbsp;; l'incertitude du taux de base,
        tiré de 20&nbsp;000 mots, est négligée. Une marge qui croise la ligne tiretée ne permet pas de distinguer la liste
        d'un passage ordinaire. Même axe pour les deux graphiques.</p>
    </template>

    <h2 id="par-liste">Par liste et par législature</h2>
    <TableauDefilant id="donnees" libelle="Réception en séance, par liste et par législature">
      <caption>Emplois suivis d'applaudissements, puis de protestations ou exclamations&nbsp;: nombre, part des emplois et
        indice (rapporté à un passage ordinaire de la même législature)</caption>
      <thead>
        <tr><th rowspan="2">Liste</th><th rowspan="2">Législature</th><th rowspan="2" class="nombre">Emplois</th>
          <th colspan="3" class="groupe">Suivis d'applaudissements</th><th colspan="3" class="groupe">Suivis de protestations ou exclamations</th></tr>
        <tr><th class="nombre">Nombre</th><th class="nombre">Part</th><th class="nombre">Indice</th>
          <th class="nombre">Nombre</th><th class="nombre">Part</th><th class="nombre">Indice</th></tr>
      </thead>
      <tbody v-for="(groupe, k) in [fonctions, familles]" :key="k">
        <template v-for="l in groupe" :key="l.liste">
          <tr v-for="(x, i) in l.par_legislature" :key="x.legislature" :class="{ premiere: i === 0 }">
            <th v-if="i === 0" scope="rowgroup" :rowspan="l.par_legislature.length" class="liste"><NuxtLink :to="page(l)">{{ nom(l) }}</NuxtLink></th>
            <td>{{ x.legislature }}e</td>
            <td class="nombre">{{ n(x.emplois) }}</td>
            <td class="nombre"><LienNombre :n="x.applaudissements" :to="extraits(l, x.legislature, 'applaudissements')" /></td><td class="nombre">{{ part(x.applaudissements, x.emplois) }}</td>
            <td class="nombre"><strong>{{ indice(x.indice_applaudissements) }}</strong></td>
            <td class="nombre"><LienNombre :n="x.protestations" :to="extraits(l, x.legislature, 'protestations')" /></td><td class="nombre">{{ part(x.protestations, x.emplois) }}</td>
            <td class="nombre"><strong>{{ indice(x.indice_protestations) }}</strong></td>
          </tr>
        </template>
      </tbody>
    </TableauDefilant>
    <p class="source">Chaque nombre mène aux extraits qu'il compte, avec la note de réaction soulignée.
      «&nbsp;—&nbsp;»&nbsp;: moins de {{ data.seuil }} emplois dans la législature, indice non calculé.</p>

    <h2 id="base">Passages ordinaires (taux de base)</h2>
    <p>Dans chaque législature, {{ n(data.base[0]?.mots_tires ?? 0) }} mots sont tirés au sort dans tous les comptes rendus
      de la séance publique<template v-if="data.graine"> (graine {{ data.graine }})</template>, et la même règle est appliquée
      après chacun. La salle réagit presque deux fois plus souvent depuis 2022&nbsp;: c'est pourquoi chaque liste est
      comparée à sa propre législature, jamais à une autre.</p>
    <TableauDefilant id="taux-de-base" libelle="Taux de base par législature">
      <caption>Part des mots tirés au sort suivis d'applaudissements, puis de protestations ou exclamations</caption>
      <thead><tr><th>Législature</th><th class="nombre">Mots tirés</th><th class="nombre">Suivis d'applaudissements</th>
        <th class="nombre">Suivis de protestations ou exclamations</th></tr></thead>
      <tbody>
        <tr v-for="b in data.base" :key="b.legislature">
          <td>{{ b.legislature }}e</td><td class="nombre">{{ n(b.mots_tires) }}</td>
          <td class="nombre">{{ n(b.applaudissements) }} ({{ taux(b.taux_applaudissements) }})</td>
          <td class="nombre">{{ n(b.protestations) }} ({{ taux(b.taux_protestations) }})</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p v-if="!data.base.length" class="source">Taux de base pas encore importé&nbsp;: indices non calculés.</p>

    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.groupe { text-align: center; }
.liste { vertical-align: top; text-align: left; font-weight: normal; }
tbody + tbody tr.premiere:first-child th, tbody + tbody tr.premiere:first-child td { border-top-width: 2px; }
</style>
