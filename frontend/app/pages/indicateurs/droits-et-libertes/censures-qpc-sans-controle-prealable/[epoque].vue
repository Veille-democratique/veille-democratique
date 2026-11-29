<script setup lang="ts">
// C3b : lois d'une époque censurées au fond en QPC, avec leur catégorie (jamais déférée, déférée et disposition non
// examinée, changement des circonstances) et leurs censures ; ouvertes par un clic sur le graphique (demande du
// porteur du 14/11/2026). Catégories calculées par l'API avec les règles mêmes du calcul (`categorie_c3b`).
const EPOQUES: Record<string, string> = {
  avant_1959: 'avant 1959', '1959_1974': 'de 1959 au 29 octobre 1974', '1974_2009': 'de 1974 à 2009', depuis_2010: 'depuis 2010',
}
definePageMeta({ validate: route => ['avant_1959', '1959_1974', '1974_2009', 'depuis_2010'].includes(String(route.params.epoque)) })

interface Censure { decision: string; date: string; url: string; mode: string; changement: boolean; articles: string[]; legifrance?: { url: string; consulte_le: string }[] }
interface LoiC3b { numero: string | null; titre: string; nature: string; url: string; date: string; epoque: string; categories: Record<string, string>; censures: Censure[] }

const BASE = '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable'
const route = useRoute()
const epoque = computed(() => String(route.params.epoque))
const { data: lois, error } = await useFetch<LoiC3b[]>('/api/droits-et-libertes/lois-censurees-qpc', {
  query: { epoque }, key: computed(() => `lois-c3b-${epoque.value}`),
})
exigerDonnees(error)

const CATEGORIES = {
  jamais_deferees: 'Jamais déférées', deferees_non_examinee: 'Déférées, disposition non examinée',
  deferees_changement_circonstances: 'Déférées, puis changement des circonstances', toutes: 'Toutes les lois censurées',
} as const
const CATEGORIE_LOI: Record<string, string> = {
  jamais_deferees: 'jamais déférée', deferees_non_examinee: 'déférée, disposition non examinée',
  deferees_changement_circonstances: 'déférée, puis censurée après un changement des circonstances',
}
const SERIES = { decision_cite_loi: 'QPC dont la décision cite la loi', avec_rattachements_probables: 'Avec les rattachements probables' } as const
const MODES: Record<string, string> = {
  decision_numero: 'loi citée par son numéro', decision_date: 'loi citée par sa date',
  historique_legifrance: 'rattachement probable (historique Légifrance)',
}
const MODES_CITE = ['decision_numero', 'decision_date']
const lire = <T extends string>(nom: string, permis: readonly string[], defaut: T): T => {
  const v = String(route.query[nom] ?? '')
  return (permis.includes(v) ? v : defaut) as T
}
const categorie = ref<keyof typeof CATEGORIES>(lire('categorie', Object.keys(CATEGORIES), 'jamais_deferees'))
const serie = ref<keyof typeof SERIES>(lire('serie', Object.keys(SERIES), 'decision_cite_loi'))
watch([categorie, serie], () => navigateTo({ path: route.path, query: {
  ...(categorie.value !== 'jamais_deferees' && { categorie: categorie.value }),
  ...(serie.value !== 'decision_cite_loi' && { serie: serie.value }) } }, { replace: true }))

const dansSerie = computed(() => (lois.value ?? []).filter(l => l.categories[serie.value]))
const affichees = computed(() => dansSerie.value.filter(l => categorie.value === 'toutes' || l.categories[serie.value] === categorie.value))
const compte = (c: Censure) => serie.value === 'avec_rattachements_probables' || MODES_CITE.includes(c.mode)
const titre = computed(() => `Lois censurées en QPC, ${EPOQUES[epoque.value]}`)
useSeoMeta({ title: titre, description: () => `Lois ${EPOQUES[epoque.value]} dont une disposition a été censurée en QPC : déférées ou non au Conseil constitutionnel avant leur promulgation, avec les décisions de censure.` })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Lois censurées sans contrôle préalable</NuxtLink> › {{ EPOQUES[epoque] }}
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Lois promulguées {{ EPOQUES[epoque] }} dont au moins une disposition a été déclarée contraire à la
      Constitution au fond en <Terme slug="qpc">QPC</Terme>, et leur situation avant la promulgation&nbsp;: déférées ou non
      au <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>. Le classement est celui du calcul.</p>
    <p class="lecture">Une loi jamais déférée n'est pas pour autant inconstitutionnelle ni illégitime&nbsp;: elle tient sa
      légitimité de la Constitution et de son adoption par le Parlement, composé d'élus.</p>

    <fieldset class="filtres">
      <legend>Afficher</legend>
      <label>Lois<select v-model="categorie"><option v-for="(t, k) in CATEGORIES" :key="k" :value="k">{{ t }}</option></select></label>
      <label>Série<select v-model="serie"><option v-for="(t, k) in SERIES" :key="k" :value="k">{{ t }}</option></select></label>
    </fieldset>
    <p class="resume" aria-live="polite"><strong>{{ affichees.length }}</strong> {{ pl(affichees.length, 'loi', 'lois') }} sur
      {{ dansSerie.length }} {{ pl(dansSerie.length, 'loi censurée', 'lois censurées') }} en QPC
      ({{ pourcent(dansSerie.length ? affichees.length / dansSerie.length : 0) }}).</p>

    <p v-if="!affichees.length">Aucune loi pour ces critères.</p>
    <TableauDefilant v-else class="large fiches" libelle="Lois censurées en QPC">
      <caption>Lois censurées en QPC, {{ EPOQUES[epoque] }} ({{ CATEGORIES[categorie] }}&nbsp;; {{ SERIES[serie] }})</caption>
      <thead><tr><th>Promulgation</th><th>Loi</th><th>Avant la promulgation</th><th>Censures en QPC</th></tr></thead>
      <tbody>
        <tr v-for="l in affichees" :key="l.url + l.titre">
          <td class="date"><span class="intitule-mobile">Promulguée le </span>{{ dateCourte(l.date) }}</td>
          <td><a v-if="l.url" :href="l.url" rel="external">{{ titreLoi(l) }}</a><span v-else>{{ titreLoi(l) }}</span></td>
          <td>{{ CATEGORIE_LOI[l.categories[serie] ?? ''] }}</td>
          <td>
            <ul class="qpc">
              <li v-for="c in l.censures" :key="c.decision + c.mode" :class="{ hors: !compte(c) }">
                <a :href="c.url" rel="external">{{ c.decision }}</a> du {{ dateCourte(c.date) }}<template v-if="c.articles.length"> — {{ c.articles.join(', ') }}</template>
                <br><span class="source">{{ MODES[c.mode] ?? c.mode }}<template v-if="c.changement"> · changement des circonstances</template><template v-if="!compte(c)"> · ne compte pas dans cette série</template></span>
                <SourceLegifrance :sources="c.legifrance" />
              </li>
            </ul>
          </td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Déférée&nbsp;: d'après le fonds CONSTIT (depuis 1959) et la liste des lois promulguées du Sénat.
      Les rattachements probables sont justes dans 72 à 80&nbsp;% des cas relus.
      <NuxtLink to="/methodologie#indicateur-censures-sans-controle-prealable">Méthode</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.lecture { border-left: 3px solid var(--accent); padding-left: 1rem; max-width: 50rem; font-style: italic; }
.qpc { margin: 0; padding-left: 1rem; }
.qpc li + li { margin-top: .4rem; }
.qpc li.hors { color: var(--encre-douce); }
</style>
