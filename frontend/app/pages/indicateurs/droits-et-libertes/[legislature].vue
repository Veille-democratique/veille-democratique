<script setup lang="ts">
// Liste des lois d'une législature comptées par H (et C1) : au moins une disposition censurée au fond, avec
// chaque censure (décision, paragraphes, articles, familles, rattachement). Ouverte par un clic sur le graphique
// de H (demande du porteur du 14/11/2026). Les lois affichées sont celles des ensembles du calcul (`comptes`,
// fournis par l'API) : leur nombre est celui du graphique. Filtres dans l'adresse (?controle=, ?serie=,
// ?famille=) pour que la page C1 puisse y renvoyer.
definePageMeta({ validate: route => ['13', '14', '15', '16', '17'].includes(String(route.params.legislature)) })

interface CensureLoi {
  decision: string; nature: string; date: string; url: string; paragraphes: string; articles: string[]
  familles: number[]; rattachement: string; a_5_ans: boolean; legifrance?: { url: string; consulte_le: string }[]
}
interface LoiCensuree {
  numero: string | null; titre: string; nature?: string; date: string; promulguee: boolean; url: string; legislature: number
  comptes: string[]; censures: CensureLoi[]
}

const BASE = '/indicateurs/droits-et-libertes'
const route = useRoute()
const legislature = computed(() => String(route.params.legislature))
const { data: lois, error } = await useFetch<LoiCensuree[]>('/api/droits-et-libertes/lois', {
  query: { legislature }, key: computed(() => `lois-censurees-${legislature.value}`),
})
// Seulement le nombre de lois promulguées et la mention « incomplet »
const { data: h, error: eH } = await useIndicateur('H', 'legislature', v => v.ventilation === 'lois_promulguees'
  || v.ventilation === 'ensemble_5ans/part_promulguees', 'liste')
exigerDonnees(error, eH)

const CONTROLES = {
  ensemble_5ans: 'DC et QPC dans les 5 ans (série du graphique)',
  dc: 'DC seulement',
  qpc_5ans: 'QPC dans les 5 ans seulement',
  ensemble: 'DC et QPC, sans limite de délai',
  qpc: 'QPC, sans limite de délai',
} as const
type Controle = keyof typeof CONTROLES
const SERIES = { decision_cite_loi: 'QPC dont la décision cite la loi', avec_rattachements_probables: 'Avec les rattachements probables' } as const
type Serie = keyof typeof SERIES
const FAMILLES_FILTRE: Record<string, string> = {
  h: 'Droits et libertés (familles 1, 2, 3 et 5)',
  ...Object.fromEntries(FAMILLES_NORMES.map(f => [String(f.n), `${f.n}. ${f.nom}`])),
  toutes: 'Toutes les familles',
}
const RATTACHEMENTS: Record<string, string> = {
  deferee: 'loi déférée', decision_numero: 'loi citée par son numéro', decision_date: 'loi citée par sa date',
  historique_legifrance: 'rattachement probable (historique Légifrance)',
}
const MODES_CITE = ['decision_numero', 'decision_date']

// Filtres lus dans l'adresse, réécrits sans recharger la page
const lire = <T extends string>(nom: string, permis: readonly string[], defaut: T): T => {
  const v = String(route.query[nom] ?? '')
  return (permis.includes(v) ? v : defaut) as T
}
const controle = ref<Controle>(lire('controle', Object.keys(CONTROLES), 'ensemble_5ans'))
const serie = ref<Serie>(lire('serie', Object.keys(SERIES), 'avec_rattachements_probables'))
const famille = ref<string>(lire('famille', Object.keys(FAMILLES_FILTRE), 'h'))
watch([controle, serie, famille], () => {
  const query = { ...(controle.value !== 'ensemble_5ans' && { controle: controle.value }),
    ...(serie.value !== 'avec_rattachements_probables' && { serie: serie.value }),
    ...(famille.value !== 'h' && { famille: famille.value }) }
  navigateTo({ path: route.path, query }, { replace: true })
})

const cle = computed(() => `${controle.value === 'dc' ? '' : serie.value}|${controle.value}|${famille.value}`)
const cleCite = computed(() => `decision_cite_loi|${controle.value}|${famille.value}`)
const affichees = computed(() => (lois.value ?? []).filter(l => l.comptes.includes(cle.value)))
const promulguees = computed(() => affichees.value.filter(l => l.promulguee))
// Censures de la loi qui la font compter dans la vue choisie (mêmes règles que le calcul) ; à défaut, toutes
const familleOk = (c: CensureLoi) => famille.value === 'toutes' ? true
  : famille.value === 'h' ? c.familles.some(f => [1, 2, 3, 5].includes(f)) : c.familles.includes(Number(famille.value))
const controleOk = (c: CensureLoi) => {
  if (c.nature === 'DC') return ['dc', 'ensemble', 'ensemble_5ans'].includes(controle.value)
  if (controle.value === 'dc') return false
  if (controle.value.endsWith('_5ans') && !c.a_5_ans) return false
  return serie.value === 'avec_rattachements_probables' || MODES_CITE.includes(c.rattachement)
}
// Une ligne par décision et mode de rattachement : censures regroupées (familles et articles réunis)
const censuresVues = (l: LoiCensuree) => {
  const v = l.censures.filter(c => familleOk(c) && controleOk(c))
  const groupes = new Map<string, CensureLoi & { nombre: number }>()
  for (const c of v.length ? v : l.censures) {
    const k = `${c.decision}|${c.rattachement}`
    const g = groupes.get(k)
    if (!g) { groupes.set(k, { ...c, familles: [...c.familles], articles: [...c.articles], nombre: 1 }); continue }
    g.nombre += 1
    g.familles = [...new Set([...g.familles, ...c.familles])].sort()
    g.articles = [...new Set([...g.articles, ...c.articles])]
    g.paragraphes = [g.paragraphes, c.paragraphes].filter(Boolean).join(', ')
    g.a_5_ans = g.a_5_ans && c.a_5_ans
  }
  return [...groupes.values()]
}
const seulementProbable = (l: LoiCensuree) => controle.value !== 'dc' && serie.value === 'avec_rattachements_probables' && !l.comptes.includes(cleCite.value)

const promulgueesLeg = computed(() => nombre(h.value, legislature.value, 'lois_promulguees'))
const incomplete = computed(() => (h.value?.valeurs ?? []).some(v => v.periode === legislature.value && v.incomplet))
// Articles : « article L228-2 du code… » (QPC) ou numéro seul (DC)
const articles = (as: string[]) => as.map(a => /^articles?\b/i.test(a) ? a : `article ${a}`).join(', ')
const nomFamilles = (fs: number[]) => fs.map(f => `${f}. ${FAMILLES_NORMES.find(x => x.n === f)?.nom ?? ''}`).join(' ; ')
const titre = computed(() => `Lois censurées au fond — ${legislature.value}e législature`)
useSeoMeta({ title: titre, description: () => `Liste des lois de la ${legislature.value}e législature dont une disposition a été déclarée contraire à la Constitution au fond par le Conseil constitutionnel, avec les décisions, les familles de normes et le mode de rattachement.` })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Atteintes aux droits et libertés</NuxtLink> › {{ legislature }}e législature
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Lois promulguées pendant la {{ legislature }}e législature<template v-if="legislature === '13'"> (à partir du
      1er janvier 2010)</template> dont au moins une disposition a été déclarée contraire à la Constitution au fond par le
      <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>, avec chaque décision de censure. Les lois
      affichées sont exactement celles que compte le calcul.</p>
    <p v-if="incomplete && controle !== 'dc'" class="avertissement" role="note"><strong>Partie QPC incomplète</strong>&nbsp;:
      les lois de cette législature n'ont pas toutes atteint 5 ans et peuvent encore être censurées en QPC.</p>

    <fieldset class="filtres">
      <legend>Afficher</legend>
      <label>Censures
        <select v-model="controle"><option v-for="(t, k) in CONTROLES" :key="k" :value="k">{{ t }}</option></select></label>
      <label>Série
        <select v-model="serie" :disabled="controle === 'dc'"><option v-for="(t, k) in SERIES" :key="k" :value="k">{{ t }}</option></select></label>
      <label>Normes méconnues
        <select v-model="famille"><option v-for="(t, k) in FAMILLES_FILTRE" :key="k" :value="k">{{ t }}</option></select></label>
    </fieldset>

    <p class="resume" aria-live="polite">
      <strong>{{ promulguees.length }}</strong> {{ pl(promulguees.length, 'loi promulguée', 'lois promulguées') }} sur {{ promulgueesLeg }}
      ({{ pourcent(promulgueesLeg ? promulguees.length / promulgueesLeg : 0) }})<template v-if="affichees.length > promulguees.length">,
      plus {{ affichees.length - promulguees.length }} {{ pl(affichees.length - promulguees.length, 'loi censurée', 'lois censurées') }} en totalité, jamais
      {{ pl(affichees.length - promulguees.length, 'promulguée', 'promulguées') }} (comptée{{ affichees.length - promulguees.length > 1 ? 's' : '' }} parmi les lois déférées seulement)</template>.
      <template v-if="controle !== 'dc' && serie === 'avec_rattachements_probables' && affichees.some(seulementProbable)">
        Dont {{ affichees.filter(seulementProbable).length }} par un rattachement probable seulement (marquées).</template>
    </p>

    <p v-if="!affichees.length">Aucune loi pour ces critères.</p>
    <TableauDefilant v-else class="large fiches" libelle="Lois censurées">
      <caption>Lois de la {{ legislature }}e législature censurées au fond (censures&nbsp;: {{ CONTROLES[controle] }}&nbsp;; normes&nbsp;: {{ FAMILLES_FILTRE[famille] }})</caption>
      <thead><tr><th>Promulgation</th><th>Loi</th><th>Décisions de censure</th></tr></thead>
      <tbody>
        <tr v-for="l in affichees" :key="l.titre + l.date">
          <td class="date"><span class="intitule-mobile">Promulguée le </span>{{ dateCourte(l.date) }}</td>
          <td>
            <a v-if="l.url" :href="l.url" rel="external">{{ titreLoi(l) }}</a><span v-else>{{ titreLoi(l) }}</span>
            <span v-if="!l.promulguee" class="mention-loi">censurée en totalité, jamais promulguée</span>
            <span v-if="seulementProbable(l)" class="mention-loi">rattachement probable</span>
          </td>
          <td>
            <ul class="censures">
              <li v-for="c in censuresVues(l)" :key="c.decision + c.rattachement">
                <a :href="c.url" rel="external">{{ c.decision }}</a> du {{ dateCourte(c.date) }}<template v-if="c.nombre > 1"> ({{ c.nombre }} censures)</template><template v-if="c.paragraphes">, § {{ c.paragraphes }}</template>
                <template v-if="c.articles.length"> — {{ articles(c.articles) }}</template>
                <br><span class="source">{{ nomFamilles(c.familles) }} · {{ RATTACHEMENTS[c.rattachement] ?? c.rattachement }}<template v-if="c.nature === 'QPC' && !c.a_5_ans"> · plus de 5 ans après la promulgation</template></span>
                <SourceLegifrance :sources="c.legifrance" />
              </li>
            </ul>
          </td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Familles de normes&nbsp;: <NuxtLink to="/methodologie/droits-et-libertes">méthode</NuxtLink>. Une censure
      rangée sous deux droits compte dans chacune de leurs familles. Les rattachements probables sont justes dans 72 à
      80&nbsp;% des cas relus. Sources&nbsp;: fonds CONSTIT (DILA), tables analytiques du Conseil constitutionnel,
      Légifrance.</p>
  </div>
</template>

<style scoped>
.censures { margin: 0; padding-left: 1rem; }
.censures li + li { margin-top: .4rem; }
</style>
