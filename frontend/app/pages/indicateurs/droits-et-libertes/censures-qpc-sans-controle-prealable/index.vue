<script setup lang="ts">
// C3b : parmi les lois censurées au fond en QPC, part de celles qui n'avaient jamais été déférées au Conseil
// avant leur promulgation (définitions du jalon 2 v0.6, § 3). Présentation décidée par le porteur le 11/11/2026 :
// un seul chiffre en tête (jamais déférées), toujours avec la ventilation par époque de la loi ; catégories 2
// et 3 dans la méthode ; phrase de lecture du 11/11/2026. Ratio principal : QPC dont la décision cite la loi ;
// second chiffre avec les rattachements probables (décision du 09/11/2026).
import type { PointIntervalle } from '~/composables/useObservatoire'

const BASE = '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable'
const CITE = 'decision_cite_loi', PROBABLES = 'avec_rattachements_probables'
const SERIES = [
  { serie: CITE, nom: 'QPC dont la décision cite la loi', couleur: 'principale' as const },
  { serie: PROBABLES, nom: 'Avec les rattachements probables', couleur: 'secondaire' as const },
]
const EPOQUES = [
  { cle: 'avant_1959', nom: 'Avant 1959', note: 'le Conseil constitutionnel n\'existait pas' },
  { cle: '1959_1974', nom: '1959 – 29 octobre 1974', note: 'l\'opposition ne pouvait pas saisir le Conseil' },
  { cle: '1974_2009', nom: '1974 – 2009', note: '' },
  { cle: 'depuis_2010', nom: 'Depuis 2010', note: '' },
]
const { data: c3b, error } = await useIndicateur('C3b', 'epoque_loi')
exigerDonnees(error)

// Clic sur un point : liste des lois de l'époque, avec la série du point cliqué
function ouvrir(i: number, j?: number) {
  navigateTo({ path: `${BASE}/${EPOQUES[i]!.cle}`, query: j === 1 ? { serie: PROBABLES } : {} })
}
const p = (epoque: string, serie: string) => pointPart(c3b.value, epoque, 'jamais_deferees', serie)
const n = (epoque: string, ventilation: string, serie: string) =>
  Number(c3b.value?.valeurs.find(v => v.periode === epoque && v.ventilation === ventilation && v.serie === serie)?.valeur ?? 0)
const tete = computed(() => p('ensemble', CITE))
const second = computed(() => p('ensemble', PROBABLES))
const part = (x: PointIntervalle | null) => x ? pourcent(x.part) : '—'

useDataset({ nom: () => 'Lois censurées en QPC sans contrôle préalable', description: () => "Parmi les lois dont une disposition a été déclarée contraire à la Constitution en QPC, part de celles qui n'avaient jamais été déférées au Conseil constitutionnel avant leur promulgation, par époque de la loi.", csv: '/api/export/indicateurs/C3b.csv', methode: () => c3b.value?.definition.texte_methode })
useSeoMeta({ title: 'Lois censurées en QPC sans contrôle préalable', description: "Parmi les lois censurées par le Conseil constitutionnel en QPC, part de celles qui n'avaient jamais été déférées au Conseil avant leur promulgation, par époque de la loi (avant 1959, 1959-1974, 1974-2009, depuis 2010)." })
</script>

<template>
  <div>
    <FilAriane>
      Lois censurées sans contrôle préalable
    </FilAriane>
    <NavDroitsLibertes />
    <h1>Lois censurées en QPC sans contrôle préalable</h1>
    <ReponseIndicateur :date="c3b?.date_calcul">
      <template v-if="tete"><strong>{{ part(tete) }}</strong> des lois censurées après leur entrée en vigueur, sur une
        <Terme slug="qpc">question prioritaire de constitutionnalité</Terme>, n'avaient jamais été
        <Terme slug="saisine">soumises</Terme> au <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>
        avant leur promulgation ({{ tete.k }} sur {{ tete.n }}, marge {{ marge(tete) }}).
        <span v-if="second" class="source">En ajoutant les lois retrouvées par l'historique des articles&nbsp;: {{ part(second) }}
          ({{ second.k }} sur {{ second.n }}).</span></template>
    </ReponseIndicateur>

    <h2>Par époque de la loi</h2>
    <p>Le chiffre dépend de l'âge des lois&nbsp;: avant 1959, le Conseil n'existait pas, et jusqu'à la révision
      constitutionnelle du 29 octobre 1974, l'opposition ne pouvait pas le saisir. Ces lois sont «&nbsp;jamais déférées&nbsp;» par
      construction.</p>
    <p class="invite">Cliquez sur un point ou sur une époque pour afficher la liste des lois.</p>
    <GraphiqueIntervalles titre="Part des lois censurées en QPC jamais déférées au Conseil avant leur promulgation, par époque de la loi"
      :categories="EPOQUES.map(e => e.nom.replace(' – ', '–\n'))" :max="1" cliquable
      @choisir="ouvrir"
      :series="SERIES.map(s => ({ nom: s.nom, couleur: s.couleur, points: EPOQUES.map(e => p(e.cle, s.serie)) }))" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-censures-sans-controle-prealable" />

    <TableauDefilant id="donnees" class="large" libelle="Lois censurées en QPC par époque">
      <caption>Lois censurées au fond en QPC, par époque de la loi&nbsp;: déférées ou non au Conseil avant leur promulgation</caption>
      <thead>
        <tr><th rowspan="2">Époque de la loi</th><th v-for="s in SERIES" :key="s.serie" colspan="5" :class="`serie-${s.couleur}`"><span class="pastille-serie" aria-hidden="true" />{{ s.nom }}</th></tr>
        <tr><template v-for="s in SERIES" :key="s.serie"><th class="nombre">Lois censurées</th><th class="nombre">Jamais déférées</th><th class="nombre">Part (marge)</th>
          <th class="nombre">Déférées, disposition non examinée</th><th class="nombre">Déférées, changement des circonstances</th></template></tr>
      </thead>
      <tbody>
        <tr v-for="e in [...EPOQUES, { cle: 'ensemble', nom: 'Ensemble', note: '' }]" :key="e.cle">
          <td><NuxtLink v-if="e.cle !== 'ensemble'" :to="`${BASE}/${e.cle}`">{{ e.nom }}</NuxtLink><template v-else>{{ e.nom }}</template><span v-if="e.note" class="source"> ({{ e.note }})</span></td>
          <template v-for="s in SERIES" :key="s.serie">
            <td class="nombre">{{ n(e.cle, 'lois_censurees', s.serie) }}</td>
            <td class="nombre">{{ p(e.cle, s.serie)?.k ?? 0 }}</td>
            <td class="nombre"><strong>{{ part(p(e.cle, s.serie)) }}</strong> <span class="source">({{ marge(p(e.cle, s.serie)) }})</span></td>
            <td class="nombre">{{ n(e.cle, 'deferees_non_examinee', s.serie) }}</td>
            <td class="nombre">{{ n(e.cle, 'deferees_changement_circonstances', s.serie) }}</td>
          </template>
        </tr>
      </tbody>
    </TableauDefilant>

    <CommentLire>
      <li>Une loi jamais soumise au Conseil n'est pas pour autant contraire à la Constitution ni illégitime&nbsp;: elle
        tient sa légitimité de son adoption par le Parlement, composé d'élus. Ce chiffre mesure ce que le contrôle avant
        promulgation n'a pas vu.</li>
      <li>Il dépend de l'âge des lois&nbsp;: les lois antérieures à 1959, ou à 1974 pour une saisine par l'opposition,
        n'ont pas pu être soumises au Conseil.</li>
      <li>Seules comptent les censures au fond, pas celles pour un vice de procédure.</li>
    </CommentLire>

    <h2>Méthode</h2>
    <ul>
      <li><strong>Trois catégories.</strong> Une loi censurée en QPC peut avoir été&nbsp;: jamais déférée&nbsp;; déférée, mais
        sans que le Conseil examine la disposition censurée ensuite&nbsp;; déférée, la disposition déclarée conforme, puis
        censurée après un changement des circonstances. Une disposition déclarée conforme ne peut en principe plus être
        contestée en QPC, sauf changement des circonstances de droit ou de fait (article 23-2 de l'ordonnance du
        7 novembre 1958), qui rend la question recevable et permet un nouvel examen. Ce changement est repéré par la
        formule «&nbsp;changement des circonstances&nbsp;» dans la décision.</li>
      <li><strong>Loi d'origine.</strong> Chaque disposition censurée est rattachée à la loi qui lui a donné sa rédaction
        («&nbsp;dans sa rédaction résultant de la loi n°&nbsp;…&nbsp;»), à défaut à la loi citée. Le chiffre en tête ne compte que les
        QPC dont la décision cite la loi&nbsp;; le second y ajoute les lois retrouvées par l'historique des versions de
        l'article (Légifrance), justes dans 72 à 80&nbsp;% des cas relus.</li>
      <li><strong>Hors des séries.</strong> Les QPC qui portent seulement sur une ordonnance (dispositions écrites par le
        Gouvernement, ratifiées sans vote article par article) sont comptées à part&nbsp;: {{ n('ensemble', 'qpc_ordonnance', CITE) }} décisions
        (loi citée) et {{ n('ensemble', 'qpc_ordonnance', PROBABLES) }} (avec les rattachements probables). Restent sans loi
        rattachée&nbsp;: {{ n('ensemble', 'qpc_sans_loi', CITE) }} et {{ n('ensemble', 'qpc_sans_loi', PROBABLES) }} décisions.</li>
      <li><strong>Déférée</strong>&nbsp;: d'après le fonds CONSTIT (depuis 1959) et la liste des lois promulguées du Sénat.</li>
    </ul>
    <PiedIndicateur :indicateur="c3b" donnees="fonds CONSTIT (DILA), liste des lois promulguées du Sénat, historique des articles (Légifrance, API PISTE)" csv="/api/export/indicateurs/C3b.csv" />
  </div>
</template>

<style scoped>
</style>
