<script setup lang="ts">
// C1 : lois censurées au fond par famille de normes, par législature de promulgation (jalon 2, définitions
// v0.6, § 2). Un petit graphique par famille, même échelle pour tous (principe 2.6) : les familles ne
// s'additionnent pas (une censure rangée sous deux droits compte dans chacune), d'où l'absence de barres
// empilées. Un clic renvoie vers la liste des lois de la législature, filtrée sur la famille (14/11/2026).
import type { PointIntervalle } from '~/composables/useObservatoire'

const BASE = '/indicateurs/droits-et-libertes'
const LEGS = ['13', '14', '15', '16', '17']
const CITE = 'decision_cite_loi', PROBABLES = 'avec_rattachements_probables'
const SERIES = [
  { serie: CITE, nom: 'QPC dont la décision cite la loi', couleur: 'principale' as const },
  { serie: PROBABLES, nom: 'Avec les rattachements probables', couleur: 'secondaire' as const },
]
const CONTROLES = {
  ensemble_5ans: 'DC et QPC dans les 5 ans',
  dc: 'DC seulement',
  qpc_5ans: 'QPC dans les 5 ans seulement',
} as const
type Controle = keyof typeof CONTROLES

// Seules les parts sur les lois promulguées (DC, QPC à 5 ans, ensemble à 5 ans) et le nombre de lois
const { data: c1, error } = await useIndicateur('C1', 'legislature', v => v.ventilation === 'lois_promulguees'
  || (v.ventilation.endsWith('/part_promulguees') && /^(dc|qpc_5ans|ensemble_5ans)\//.test(v.ventilation)), 'familles')
const { data: legislatures } = await useLegislatures()
exigerDonnees(error)

const controle = ref<Controle>('ensemble_5ans')
const libelle = (l: string) => l === '13' ? '13e\n2010–2012' : libelleLegislature(l, legislatures.value)
const p = (l: string, famille: string, serie: string) =>
  pointPart(c1.value, l, `${controle.value}/${famille}/part_promulguees`, controle.value === 'dc' ? '' : serie)
const incomplete = (l: string) => controle.value !== 'dc' && !!p(l, 'toutes', CITE)?.incomplet
// Petits graphiques : sans la mention « (QPC incomplète) », portée par les points creux et l'avertissement
const categories = computed(() => LEGS.map(libelle))
const seriesDe = (famille: string) => controle.value === 'dc'
  ? [{ nom: 'Lois censurées en DC', couleur: 'principale' as const, points: LEGS.map(l => p(l, famille, '')) }]
  : SERIES.map(s => ({ nom: s.nom, couleur: s.couleur, points: LEGS.map(l => p(l, famille, s.serie)) }))
// Même échelle pour les huit graphiques et les trois choix de censures : plus haute borne de C1 sur les lois promulguées
const max = computed(() => Math.max(0.1, Math.ceil(Math.max(0, ...(c1.value?.valeurs ?? [])
  .filter(v => v.periode_type === 'legislature' && v.borne_haute != null && v.ventilation.endsWith('part_promulguees')
    && !v.ventilation.startsWith('ensemble/') && !v.ventilation.startsWith('qpc/'))
  .map(v => Number(v.borne_haute))) * 10) / 10))
const FAMILLES = computed(() => [
  { cle: 'toutes', nom: 'Toutes les familles', h: false },
  ...FAMILLES_NORMES.map(f => ({ cle: String(f.n), nom: `${f.n}. ${f.nom}`, h: f.h })),
])
function ouvrir(famille: string, i: number, j?: number) {
  const serie = controle.value !== 'dc' && j != null && SERIES[j]?.serie === CITE ? CITE : undefined
  navigateTo({ path: `${BASE}/${LEGS[i]}`, query: {
    ...(controle.value !== 'ensemble_5ans' && { controle: controle.value }), ...(serie && { serie }),
    ...(famille !== 'h' && { famille }) } })
}
const k = (x: PointIntervalle | null) => x ? `${x.k} (${pourcent(x.part)})` : '—'
const tableauSerie = ref<string>(PROBABLES)
const serieTableau = computed(() => controle.value === 'dc' ? '' : tableauSerie.value)

useDataset({ nom: () => 'Lois censurées au fond par famille de normes', description: () => 'Nombre et part des lois promulguées depuis 2010 dont une disposition a été déclarée contraire à la Constitution au fond, par famille de normes du bloc de constitutionnalité, par législature, avec marges à 95 %.', csv: '/api/export/indicateurs/C1.csv', methode: () => c1.value?.definition.texte_methode })
useSeoMeta({ title: 'Lois censurées au fond, par famille de normes', description: 'Part des lois promulguées depuis 2010 censurées au fond par le Conseil constitutionnel, par famille de normes méconnues (libertés, garanties pénales, égalité, droits économiques, droits sociaux, organisation des pouvoirs), par législature.' })
</script>

<template>
  <div>
    <FilAriane>
      Censures par famille de normes
    </FilAriane>
    <NavDroitsLibertes />
    <h1>Lois censurées au fond, par famille de normes</h1>
    <ReponseIndicateur :date="c1?.date_calcul">
      Pour chaque législature depuis 2010, la part des lois promulguées dont au moins une disposition a été censurée
      sur le fond, selon ce que protège la règle méconnue&nbsp;: libertés, garanties pénales, égalité, droits
      économiques, droits sociaux, organisation des pouvoirs.
    </ReponseIndicateur>
    <PredictionsIndicateur code="C3" />
    <p>Les familles marquées «&nbsp;droits et libertés&nbsp;» forment la page
      <NuxtLink :to="BASE">atteintes aux droits et libertés</NuxtLink>&nbsp;; les autres sont publiées ici sans y entrer.</p>

    <fieldset class="bascule">
      <legend>Censures prises en compte&nbsp;:</legend>
      <label v-for="(t, c) in CONTROLES" :key="c"><input v-model="controle" type="radio" :value="c"> {{ t }}</label>
    </fieldset>
    <p v-if="controle !== 'dc'" class="avertissement" role="note"><strong>Partie QPC incomplète</strong> pour les 15e,
      16e et 17e législatures (lois de moins de 5 ans)&nbsp;: points creux.</p>
    <p class="invite">Cliquez sur un point pour afficher la liste des lois concernées.</p>

    <div class="multiples">
      <section v-for="f in FAMILLES" :key="f.cle" :aria-labelledby="`famille-${f.cle}`">
        <h2 :id="`famille-${f.cle}`" class="titre-famille">{{ f.nom }}<span v-if="f.h" class="etiquette">droits et libertés</span></h2>
        <GraphiqueIntervalles :titre="`Part des lois promulguées censurées au fond, ${f.nom}, ${CONTROLES[controle]}, par législature`"
          :categories="categories" :series="seriesDe(f.cle)" :max="max" cliquable
          @choisir="(i, j) => ouvrir(f.cle, i, j)" />
      </section>
    </div>
    <ActionsGraphique :parent="BASE" tableau="#donnees" methode="/methodologie#indicateur-familles-de-normes" />

    <h2>Données</h2>
    <fieldset v-if="controle !== 'dc'" class="bascule">
      <legend>Série du tableau&nbsp;:</legend>
      <label v-for="s in SERIES" :key="s.serie"><input v-model="tableauSerie" type="radio" :value="s.serie"> {{ s.nom }}</label>
    </fieldset>
    <TableauDefilant id="donnees" class="large" libelle="Lois censurées par famille">
      <caption>Lois censurées au fond par famille ({{ CONTROLES[controle] }}{{ serieTableau ? `, ${SERIES.find(s => s.serie === serieTableau)!.nom.toLowerCase()}` : '' }})&nbsp;: nombre de lois et part des lois promulguées</caption>
      <thead><tr><th>Famille</th><th v-for="l in LEGS" :key="l" class="nombre">{{ l }}e<span v-if="incomplete(l)" class="source"> (QPC incompl.)</span></th></tr></thead>
      <tbody>
        <tr v-for="f in FAMILLES" :key="f.cle">
          <td>{{ f.nom }}</td>
          <td v-for="l in LEGS" :key="l" class="nombre">
            <NuxtLink v-if="pointPart(c1, l, `${controle}/${f.cle}/part_promulguees`, serieTableau)?.k"
              :to="{ path: `${BASE}/${l}`, query: { ...(controle !== 'ensemble_5ans' && { controle }), ...(serieTableau === CITE && { serie: CITE }), famille: f.cle } }">{{ k(pointPart(c1, l, `${controle}/${f.cle}/part_promulguees`, serieTableau)) }}</NuxtLink>
            <span v-else>{{ k(pointPart(c1, l, `${controle}/${f.cle}/part_promulguees`, serieTableau)) }}</span>
          </td>
        </tr>
        <tr><td>Lois promulguées</td><td v-for="l in LEGS" :key="l" class="nombre">{{ nombre(c1, l, 'lois_promulguees') }}</td></tr>
      </tbody>
    </TableauDefilant>
    <p class="source"><Terme slug="marge-d-incertitude">Marges à 95&nbsp;%</Terme> dans le <a href="/api/export/indicateurs/C1.csv">fichier CSV</a>, avec la série sans limite de
      délai et la part des lois déférées pour la DC.</p>
    <CommentLire>
      <li><strong>Les familles ne s'additionnent pas</strong>&nbsp;: une censure que le Conseil range sous deux droits
        compte dans chacune de leurs familles, et une loi peut être censurée pour plusieurs motifs.</li>
      <li>La règle méconnue est lue dans les tables analytiques, où le Conseil classe lui-même ses décisions&nbsp;; le
        regroupement en familles est fait par le site et publié dans la
        <NuxtLink to="/methodologie/droits-et-libertes#correspondance">table de correspondance</NuxtLink>.</li>
      <li>«&nbsp;Norme non identifiée&nbsp;»&nbsp;: censure dont la règle n'a pas pu être lue, montrée telle quelle et jamais
        répartie entre les autres familles.</li>
    </CommentLire>
    <PiedIndicateur :indicateur="c1" donnees="fonds CONSTIT (DILA), tables analytiques du Conseil constitutionnel, liste des lois promulguées du Sénat, historique des articles (Légifrance, API PISTE)" csv="/api/export/indicateurs/C1.csv" />
  </div>
</template>

<style scoped>
.bascule { border: 1px solid var(--bordure); border-radius: .4rem; margin: 1rem 0; display: flex; gap: .6rem 1.2rem; flex-wrap: wrap; }
.multiples { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem 1.5rem; }
.multiples > section { min-width: 0; }
@media (max-width: 52rem) { .multiples { grid-template-columns: minmax(0, 1fr); } }
.titre-famille { font-size: 1.05rem; margin: .8rem 0 0; }
.multiples :deep(.graphique) { height: 280px; }
.etiquette { display: inline-block; margin-left: .5rem; font-size: .75rem; font-weight: 400; padding: 0 .4rem; border: 1px solid var(--bordure); border-radius: .4rem; color: var(--encre-douce); vertical-align: middle; }
</style>
