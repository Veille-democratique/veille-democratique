<script setup lang="ts">
// C3a : lois jamais examinées par le Conseil constitutionnel, ni en DC ni en QPC (définitions du jalon 2 v0.6,
// § 3 ; décisions du porteur des 10, 11 et 14/11/2026). Les QPC qui ne citent qu'un article de code ne sont pas
// rattachées : la série « loi citée » est une borne haute, publiée avec la série où toute loi visée compte
// comme examinée. Par année de promulgation, partie QPC à 5 ans pour comparer les années.
import type { PointIntervalle } from '~/composables/useObservatoire'

const BASE = '/indicateurs/droits-et-libertes/lois-jamais-examinees'
const CITE = 'decision_cite_loi', VISEES = 'avec_lois_visees'
const SERIES = [
  { serie: CITE, nom: 'QPC qui citent la loi (borne haute)', couleur: 'principale' as const },
  { serie: VISEES, nom: 'Toute loi visée par une QPC', couleur: 'secondaire' as const },
]
const { data: c3a, error } = await useIndicateur('C3a', 'annee_promulgation')
exigerDonnees(error)

const annees = computed(() => [...new Set((c3a.value?.valeurs ?? []).map(v => v.periode))].filter(p => p !== 'ensemble').sort())
// Clic sur un point : liste des lois de l'année, avec la série du point cliqué
function ouvrir(i: number, j?: number) {
  navigateTo({ path: `${BASE}/${annees.value[i]}`, query: j === 1 ? { serie: VISEES } : {} })
}
const p = (periode: string, ventilation: string, serie = '') => pointPart(c3a.value, periode, ventilation, serie)
const n = (periode: string, ventilation: string, serie = '') =>
  Number(c3a.value?.valeurs.find(v => v.periode === periode && v.ventilation === ventilation && (v.serie ?? '') === serie)?.valeur ?? 0)
const incomplete = (a: string) => !!p(a, 'jamais_5ans', CITE)?.incomplet
const incompletes = computed(() => annees.value.filter(incomplete))
const total = computed(() => n('ensemble', 'lois'))
const haute = computed(() => p('ensemble', 'jamais', CITE))
const basse = computed(() => p('ensemble', 'jamais', VISEES))
const part = (x: PointIntervalle | null) => x ? pourcent(x.part) : '—'

useDataset({ nom: () => 'Lois jamais examinées par le Conseil constitutionnel', description: () => "Part des lois ordinaires promulguées depuis 2010 dont aucune disposition n'a été examinée par le Conseil constitutionnel, ni en DC ni en QPC, par année de promulgation.", csv: '/api/export/indicateurs/C3a.csv', methode: () => c3a.value?.definition.texte_methode })
useSeoMeta({ title: 'Lois jamais examinées par le Conseil constitutionnel', description: "Part des lois ordinaires promulguées depuis 2010 dont aucune disposition n'a été examinée par le Conseil constitutionnel, ni avant leur promulgation (DC) ni après (QPC), par année de promulgation." })
</script>

<template>
  <div>
    <FilAriane>
      Lois jamais examinées
    </FilAriane>
    <NavDroitsLibertes />
    <h1>Lois jamais examinées par le Conseil constitutionnel</h1>
    <ReponseIndicateur :date="c3a?.date_calcul">
      <template v-if="haute && basse">Entre <strong>{{ part(basse) }}</strong> et <strong>{{ part(haute) }}</strong> des
        {{ total }} lois promulguées depuis 2010 n'ont jamais été examinées par le
        <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>, ni avant leur promulgation
        (<Terme slug="decision-dc">DC</Terme>) ni après (<Terme slug="qpc">QPC</Terme>).</template>
      <template v-else>Part des lois promulguées depuis 2010 dont aucune disposition n'a été examinée par le Conseil
        constitutionnel, ni avant leur promulgation ni après.</template>
    </ReponseIndicateur>
    <PredictionsIndicateur code="C4" />
    <p v-if="incompletes.length" class="avertissement" role="note"><strong>Partie QPC incomplète</strong> pour les lois
      promulguées depuis {{ incompletes[0] }}&nbsp;: elles n'ont pas toutes 5 ans et peuvent encore être contestées en
      QPC (points creux).</p>

    <h2>Par année de promulgation</h2>
    <p>Pour comparer les années à âge égal, seules comptent les QPC rendues dans les 5 ans suivant la promulgation.</p>
    <p class="invite">Cliquez sur un point ou sur une année pour afficher la liste des lois.</p>
    <GraphiqueIntervalles titre="Part des lois jamais examinées par le Conseil constitutionnel (QPC à 5 ans), par année de promulgation"
      :categories="annees" :max="1" cliquable @choisir="ouvrir" :series="SERIES.map(s => ({ nom: s.nom, couleur: s.couleur, points: annees.map(a => p(a, 'jamais_5ans', s.serie)) }))" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-lois-jamais-examinees" />

    <TableauDefilant id="donnees" class="large" libelle="Lois jamais examinées par année">
      <caption>Lois par année de promulgation&nbsp;: examen par le Conseil constitutionnel (QPC à 5 ans, puis à la date du calcul)</caption>
      <thead>
        <tr><th rowspan="2">Année</th><th rowspan="2" class="nombre">Lois</th><th rowspan="2" class="nombre">Examinées en DC</th>
          <th v-for="s in SERIES" :key="s.serie" colspan="3" :class="`serie-${s.couleur}`"><span class="pastille-serie" aria-hidden="true" />{{ s.nom }}</th></tr>
        <tr><template v-for="s in SERIES" :key="s.serie"><th class="nombre">En QPC seulement (à 5 ans)</th><th class="nombre">Jamais (à 5 ans)</th><th class="nombre">Jamais (à ce jour)</th></template></tr>
      </thead>
      <tbody>
        <tr v-for="a in [...annees, 'ensemble']" :key="a">
          <td><NuxtLink v-if="a !== 'ensemble'" :to="`${BASE}/${a}`">{{ a }}</NuxtLink><template v-else>Ensemble</template><span v-if="a !== 'ensemble' && incomplete(a)" class="source"> (QPC incomplète)</span></td>
          <td class="nombre">{{ n(a, 'lois') }}</td><td class="nombre">{{ n(a, 'examinees_dc') ? `${p(a, 'examinees_dc')?.k}` : 0 }}</td>
          <template v-for="s in SERIES" :key="s.serie">
            <td class="nombre">{{ n(a, 'examinees_qpc_seulement_5ans', s.serie) }}</td>
            <td class="nombre"><strong>{{ part(p(a, 'jamais_5ans', s.serie)) }}</strong> <span class="source">({{ marge(p(a, 'jamais_5ans', s.serie)) }})</span></td>
            <td class="nombre">{{ part(p(a, 'jamais', s.serie)) }}</td>
          </template>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Examen en DC&nbsp;: loi déférée selon le fonds CONSTIT ou la liste des lois promulguées du Sénat.
      Examen en QPC&nbsp;: la décision cite la loi (phrase de saisine ou début des motifs), par son numéro ou sa date&nbsp;;
      seconde série&nbsp;: toute loi visée par la décision. Une loi est comptée une fois, même examinée plusieurs fois.
      Marge à 95&nbsp;% entre parenthèses (<Terme slug="marge-d-incertitude">méthode de Wilson</Terme>).</p>
    <CommentLire>
      <li>Une fourchette, parce que plus d'un tiers des décisions QPC ne citent qu'un article de code, sans la loi qui
        l'a écrit&nbsp;: ne compter que les lois citées par la décision donne le chiffre haut, compter toute loi visée
        par une décision QPC donne le chiffre bas.</li>
      <li>Lois ordinaires, de finances et de financement de la sécurité sociale comprises&nbsp;; lois organiques
        (toujours examinées), lois de traités et lois constitutionnelles exclues.</li>
      <li>Une loi jamais examinée n'est pas pour autant contraire à la Constitution&nbsp;: personne ne l'a contestée
        devant le Conseil.</li>
      <li>Les lois récentes ont eu moins de temps pour être contestées en QPC&nbsp;: les années se comparent à 5 ans
        après la promulgation, et les plus récentes restent incomplètes.</li>
    </CommentLire>
    <PiedIndicateur :indicateur="c3a" donnees="fonds CONSTIT (DILA), liste des lois promulguées du Sénat" csv="/api/export/indicateurs/C3a.csv" />
  </div>
</template>

<style scoped>
</style>
