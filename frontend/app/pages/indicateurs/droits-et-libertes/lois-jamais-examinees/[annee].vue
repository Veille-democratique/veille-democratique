<script setup lang="ts">
// C3a : lois d'une année de promulgation, avec leur examen par le Conseil (DC, QPC seulement, jamais), ouvertes
// par un clic sur le graphique (demande du porteur du 14/11/2026). Statuts calculés par l'API avec les règles
// mêmes du calcul (`statut_c3a`) : le nombre affiché est celui du graphique. Filtres dans l'adresse.
definePageMeta({ validate: route => /^20[1-9]\d$/.test(String(route.params.annee)) })

interface Qpc { decision: string; date: string; url: string; mode: string }
interface LoiC3a { numero: string | null; titre: string; nature: string; url: string; date: string; statut: Record<string, string>; qpc: Qpc[] }

const BASE = '/indicateurs/droits-et-libertes/lois-jamais-examinees'
const route = useRoute()
const annee = computed(() => String(route.params.annee))
const { data: lois, error } = await useFetch<LoiC3a[]>('/api/droits-et-libertes/lois-jamais-examinees', {
  query: { annee }, key: computed(() => `lois-c3a-${annee.value}`),
})
exigerDonnees(error)
exigerNiveau(() => (lois.value ?? []).length > 0, lois)

const STATUTS = { jamais: 'Jamais examinées', dc: 'Examinées en DC', qpc: 'Examinées en QPC seulement', toutes: 'Toutes les lois' } as const
const SERIES = { decision_cite_loi: 'QPC qui citent la loi (borne haute)', avec_lois_visees: 'Toute loi visée par une QPC' } as const
const HORIZONS = { '5ans': 'QPC dans les 5 ans (série du graphique)', '': 'Toutes les QPC, à la date du calcul' } as const
const MODES: Record<string, string> = { decision_numero: 'cite la loi par son numéro', decision_date: 'cite la loi par sa date', visa: 'vise la loi' }
const lire = <T extends string>(nom: string, permis: readonly string[], defaut: T): T => {
  const v = String(route.query[nom] ?? defaut)
  return (permis.includes(v) ? v : defaut) as T
}
const statut = ref<keyof typeof STATUTS>(lire('statut', Object.keys(STATUTS), 'jamais'))
const serie = ref<keyof typeof SERIES>(lire('serie', Object.keys(SERIES), 'decision_cite_loi'))
const horizon = ref<keyof typeof HORIZONS>(route.query.horizon === 'ce-jour' ? '' : '5ans')
watch([statut, serie, horizon], () => navigateTo({ path: route.path, query: {
  ...(statut.value !== 'jamais' && { statut: statut.value }), ...(serie.value !== 'decision_cite_loi' && { serie: serie.value }),
  ...(horizon.value !== '5ans' && { horizon: horizon.value || 'ce-jour' }) } }, { replace: true }))

const statutDe = (l: LoiC3a) => l.statut[`${serie.value}|${horizon.value}`] ?? ''
const affichees = computed(() => (lois.value ?? []).filter(l => statut.value === 'toutes' || statutDe(l) === statut.value))
const total = computed(() => (lois.value ?? []).length)
const LIBELLES: Record<string, string> = { jamais: 'jamais examinée', dc: 'examinée en DC', qpc: 'examinée en QPC seulement' }
// QPC qui comptent dans la vue : celles de la série, et dans les 5 ans si demandé (pour information, toutes sont listées)
const compte = (l: LoiC3a, q: Qpc) => (serie.value === 'avec_lois_visees' || q.mode !== 'visa')
  && (horizon.value === '' || q.date <= `${Number(l.date.slice(0, 4)) + 5}${l.date.slice(4)}`)
const titre = computed(() => `Lois promulguées en ${annee.value} et examen par le Conseil constitutionnel`)
useSeoMeta({ title: titre, description: () => `Lois ordinaires promulguées en ${annee.value} : examinées ou non par le Conseil constitutionnel, en DC ou en QPC, avec les décisions qui les désignent.` })
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink :to="BASE">Lois jamais examinées</NuxtLink> › {{ annee }}
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Lois ordinaires promulguées en {{ annee }} (lois de finances et de financement de la sécurité sociale
      comprises), et leur examen par le <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>&nbsp;:
      avant leur promulgation (<Terme slug="decision-dc">DC</Terme>) ou après (<Terme slug="qpc">QPC</Terme>). Le
      classement est celui du calcul.</p>

    <fieldset class="filtres">
      <legend>Afficher</legend>
      <label>Lois<select v-model="statut"><option v-for="(t, k) in STATUTS" :key="k" :value="k">{{ t }}</option></select></label>
      <label>Série<select v-model="serie"><option v-for="(t, k) in SERIES" :key="k" :value="k">{{ t }}</option></select></label>
      <label>QPC prises en compte<select v-model="horizon"><option v-for="(t, k) in HORIZONS" :key="k" :value="k">{{ t }}</option></select></label>
    </fieldset>
    <p class="resume" aria-live="polite"><strong>{{ affichees.length }}</strong> {{ pl(affichees.length, 'loi', 'lois') }} sur
      {{ total }} ({{ pourcent(total ? affichees.length / total : 0) }}).</p>

    <p v-if="!affichees.length">Aucune loi pour ces critères.</p>
    <TableauDefilant v-else class="large fiches" libelle="Lois de l'année">
      <caption>Lois promulguées en {{ annee }} ({{ STATUTS[statut] }}&nbsp;; {{ SERIES[serie] }}&nbsp;; {{ HORIZONS[horizon] }})</caption>
      <thead><tr><th>Promulgation</th><th>Loi</th><th>Examen</th><th>Décisions QPC qui désignent la loi</th></tr></thead>
      <tbody>
        <tr v-for="l in affichees" :key="l.url + l.titre">
          <td class="date"><span class="intitule-mobile">Promulguée le </span>{{ dateCourte(l.date) }}</td>
          <td><a v-if="l.url" :href="l.url" rel="external">{{ titreLoi(l) }}</a><span v-else>{{ titreLoi(l) }}</span></td>
          <td>{{ LIBELLES[statutDe(l)] }}</td>
          <td>
            <span class="intitule-mobile">Décisions QPC&nbsp;: </span><span v-if="!l.qpc.length" class="source">aucune</span>
            <ul v-else class="qpc">
              <li v-for="q in l.qpc" :key="q.decision + q.mode" :class="{ hors: !compte(l, q) }">
                <a :href="q.url" rel="external">{{ q.decision }}</a> du {{ dateCourte(q.date) }}
                <span class="source">· {{ MODES[q.mode] ?? q.mode }}<template v-if="!compte(l, q)"> · ne compte pas dans cette vue</template></span>
              </li>
            </ul>
          </td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Examen en DC&nbsp;: loi déférée selon le fonds CONSTIT ou la liste des lois promulguées du Sénat (une loi
      examinée en DC n'est pas comptée en QPC). Une QPC qui seulement vise la loi ne compte que dans la seconde série.
      <NuxtLink to="/methodologie#indicateur-lois-jamais-examinees">Méthode</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.qpc { margin: 0; padding-left: 1rem; }
.qpc li.hors { color: var(--encre-douce); }
</style>
