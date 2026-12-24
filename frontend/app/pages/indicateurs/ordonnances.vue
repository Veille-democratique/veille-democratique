<script setup lang="ts">
// G5 (code de travail OR) : ordonnances de l'article 38 de la Constitution, leur ratification et les habilitations,
// depuis 2000 (phase D du plan du 29/11/2026 ; docs/synthese/sources.md, fiche 2 ; réponses du porteur du
// 29/11/2026 : par an depuis 2000, ratification dans les 3 ans, habilitations dès la première version, article 74-1
// à part). Le site ne juge ni l'objet des ordonnances ni l'usage de la procédure : il montre l'ordonnance, la loi
// qui la ratifie, et la loi qui a habilité le Gouvernement.
import type { Valeur } from '~/composables/useObservatoire'

interface Ratification { loi_numero: string; loi_date: string | null; loi_titre: string; article: string; url: string }
interface Ordonnance {
  numero: string; date: string; date_publication: string | null; nor: string; titre: string; url: string
  fondement: string; ratifiee_dans_le_delai: boolean; ratification: Ratification | null
}
interface Habilitation { loi_numero: string; loi_date: string | null; loi_titre: string; article: string; url: string }

// Lignes utiles seulement (avertissement NUXT_E8006) : valeurs non nulles, lignes incomplètes, et la ligne
// « ordonnances » de chaque année (liste complète des années) ; une valeur absente se lit 0
const { data: or, error: e1 } = await useIndicateur('OR', 'annee',
  v => v.ventilation === 'ordonnances' || !!v.incomplet || Number(v.numerateur) !== 0, 'page')
exigerDonnees(e1)

const annees = computed(() => [...new Set((or.value?.valeurs ?? []).map(v => v.periode))].sort())
const ligne = (a: string, v: string): Valeur | undefined => or.value?.valeurs.find(x => x.periode === a && x.ventilation === v)
const n = (a: string, v: string) => ligne(a, v)?.numerateur ?? 0
const incomplete = (a: string, v = 'ordonnances') => !!ligne(a, v)?.incomplet
const somme = (v: string, liste = annees.value) => liste.reduce((t, a) => t + n(a, v), 0)
const part = (num: number, den: number) => den ? pourcentage(num, den) : '—'
const ANNEE_EN_COURS = aujourdhuiParis().slice(0, 4)
// Dernière année complète (nombre) et dernière année dont le délai de 3 ans est écoulé (part ratifiée)
const derniere = computed(() => annees.value.filter(a => !incomplete(a)).at(-1) ?? '')
const derniereDelai = computed(() => annees.value.filter(a => !incomplete(a, 'ratifiees_3_ans')).at(-1) ?? '')
const anneesDelai = computed(() => annees.value.filter(a => !incomplete(a, 'ratifiees_3_ans')))
const SERIES = computed(() => [
  { nom: 'Ratifiées dans les 3 ans', valeurs: annees.value.map(a => n(a, 'ratifiees_3_ans')), couleur: 'principale' as const },
  { nom: 'Pas ratifiées dans les 3 ans (ou délai en cours)', valeurs: annees.value.map(a => n(a, 'ordonnances') - n(a, 'ratifiees_3_ans')), couleur: 'secondaire' as const },
])
const SERIES_HABILITATION = computed(() => [
  { nom: "Lois d'habilitation", valeurs: annees.value.map(a => n(a, 'lois_habilitation')), couleur: 'principale' as const },
])

// Liste d'une année à la fois (plus de 1 000 ordonnances depuis 2000 : la page n'embarque que l'année choisie)
const route = useRoute()
const anneeChoisie = computed(() => {
  const a = route.query.annee
  return typeof a === 'string' && annees.value.includes(a) ? a : (derniere.value || annees.value.at(-1) || '')
})
// Champs affichés seulement (nor, date de publication et titre de la loi de ratification restent dans l'API)
const { data: ordonnances, error: e2 } = await useFetch<Ordonnance[]>('/api/ordonnances',
  { query: { annee: anneeChoisie }, key: computed(() => `ordonnances-${anneeChoisie.value}`),
    transform: l => l.map(o => ({ ...o, nor: '', date_publication: null,
      ratification: o.ratification && { ...o.ratification, loi_titre: '' } })) })
const { data: habilitations, error: e3 } = await useFetch<Habilitation[]>('/api/ordonnances/habilitations',
  { query: { annee: anneeChoisie }, key: computed(() => `habilitations-${anneeChoisie.value}`) })
exigerDonnees(e2, e3)
const article38 = computed(() => (ordonnances.value ?? []).filter(o => o.fondement === '38'))
const outreMer = computed(() => (ordonnances.value ?? []).filter(o => o.fondement === '74-1'))
const vers = (a: string, ancre = '#liste') => ({ query: { annee: a }, hash: ancre })
// Lois d'habilitation de l'année : articles regroupés par loi
const loisHabilitation = computed(() => {
  const lois = new Map<string, { loi: Habilitation; articles: Habilitation[] }>()
  for (const h of habilitations.value ?? []) {
    const cle = h.loi_numero || h.loi_titre
    if (!lois.has(cle)) lois.set(cle, { loi: h, articles: [] })
    lois.get(cle)!.articles.push(h)
  }
  return [...lois.values()]
})
const ratification = (o: Ordonnance) => o.ratification
  ? `loi n° ${o.ratification.loi_numero}${o.ratification.loi_date ? ` du ${dateCourte(o.ratification.loi_date)}` : ''}, article ${o.ratification.article}`
  : ''
function choisirAnnee(a: string) { navigateTo(vers(a)) }

useDataset({ nom: () => "Ordonnances de l'article 38 et leur ratification", description: () => "Ordonnances prises par le Gouvernement sur habilitation du Parlement depuis 2000, par année, avec la part ratifiée par une loi dans les 3 ans et les lois d'habilitation.", csv: '/api/export/indicateurs/OR.csv', methode: () => or.value?.definition.texte_methode })
useSeoMeta({ title: "Ordonnances de l'article 38", description: "Ordonnances prises par le Gouvernement à la place de la loi depuis 2000, lues au Journal officiel : nombre par année, part ratifiée par le Parlement dans les 3 ans, lois d'habilitation, et liste de chaque ordonnance." })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane page="Ordonnances de l'article 38" />
    <h1>Ordonnances de l'article 38</h1>
    <ReponseIndicateur :date="or?.date_calcul">
      Depuis 2000, le Gouvernement a pris <strong>{{ nombreFr(somme('ordonnances')) }}</strong> ordonnances sur
      habilitation du Parlement<template v-if="derniere">, dont <strong>{{ n(derniere, 'ordonnances') }}</strong> en {{ derniere }}</template>.
      <template v-if="derniereDelai">Sur celles de {{ derniereDelai }}, <strong>{{ part(n(derniereDelai, 'ratifiees_3_ans'), n(derniereDelai, 'ordonnances')) }}</strong>
        ont été ratifiées par une loi dans les 3 ans.</template>
    </ReponseIndicateur>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 class="titre-graphique">Ordonnances, par année</h2>
    <p class="invite">Cliquez sur une barre pour voir la liste de l'année.</p>
    <GraphiqueBarres titre="Ordonnances de l'article 38, par année, ratifiées ou non par une loi dans les 3 ans, depuis 2000"
      :categories="annees" :series="SERIES" cliquable @choisir="choisirAnnee" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-ordonnances" />
    <p class="source">L'année {{ ANNEE_EN_COURS }} est en cours. Pour les ordonnances de moins de 3 ans, le délai de
      ratification court encore&nbsp;: la part ratifiée de ces années peut augmenter.</p>

    <MesureIndicateur code="G5" />
    <p>Une ordonnance est un texte du Gouvernement qui intervient dans le domaine de la loi. Le Parlement doit l'y
      avoir autorisé par une loi d'habilitation, pour un délai limité (article 38 de la Constitution). L'ordonnance
      s'applique dès sa publication&nbsp;; elle ne prend valeur de loi que si le Parlement la ratifie
      expressément.</p>

    <TableauDefilant id="donnees" libelle="Ordonnances par année">
      <caption>Ordonnances de l'article 38 par année, et part ratifiée par une loi</caption>
      <thead><tr><th>Année</th><th class="nombre">Ordonnances</th><th class="nombre">Ratifiées dans les 3 ans</th>
        <th class="nombre">Part</th><th class="nombre">Ratifiées à ce jour</th><th class="nombre">Part</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a">
          <td><NuxtLink :to="vers(a)">{{ a }}</NuxtLink><span v-if="incomplete(a)" class="source"> (en cours)</span></td>
          <td class="nombre"><strong>{{ n(a, 'ordonnances') }}</strong></td>
          <td class="nombre">{{ n(a, 'ratifiees_3_ans') }}<span v-if="incomplete(a, 'ratifiees_3_ans')" class="source"> (délai en cours)</span></td>
          <td class="nombre">{{ part(n(a, 'ratifiees_3_ans'), n(a, 'ordonnances')) }}</td>
          <td class="nombre">{{ n(a, 'ratifiees') }}</td>
          <td class="nombre">{{ part(n(a, 'ratifiees'), n(a, 'ordonnances')) }}</td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2000</th><td class="nombre">{{ nombreFr(somme('ordonnances')) }}</td>
        <td class="nombre" colspan="2"><span class="source">délai écoulé ({{ anneesDelai[0] }}-{{ anneesDelai.at(-1) }})&nbsp;:</span>
          {{ part(somme('ratifiees_3_ans', anneesDelai), somme('ordonnances', anneesDelai)) }}</td>
        <td class="nombre">{{ nombreFr(somme('ratifiees')) }}</td>
        <td class="nombre">{{ part(somme('ratifiees'), somme('ordonnances')) }}</td></tr></tfoot>
    </TableauDefilant>

    <h2 id="habilitations">Lois d'habilitation</h2>
    <p>Une loi d'habilitation autorise le Gouvernement à prendre des ordonnances sur des sujets et pour un délai
      qu'elle fixe. Une même loi contient souvent plusieurs habilitations, chacune dans un article.</p>
    <GraphiqueBarres titre="Lois contenant au moins une habilitation à prendre des ordonnances, par année de la loi, depuis 2000"
      :categories="annees" :series="SERIES_HABILITATION" cliquable @choisir="a => navigateTo(vers(a, '#habilitations-liste'))" />
    <TableauDefilant libelle="Habilitations par année">
      <caption>Lois d'habilitation et articles qui habilitent le Gouvernement, par année de la loi</caption>
      <thead><tr><th>Année</th><th class="nombre">Lois d'habilitation</th><th class="nombre">Articles d'habilitation</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a">
          <td><NuxtLink :to="vers(a, '#habilitations-liste')">{{ a }}</NuxtLink><span v-if="incomplete(a, 'habilitations')" class="source"> (en cours)</span></td>
          <td class="nombre">{{ n(a, 'lois_habilitation') }}</td>
          <td class="nombre">{{ n(a, 'habilitations') }}</td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2000</th><td class="nombre">{{ somme('lois_habilitation') }}</td>
        <td class="nombre">{{ somme('habilitations') }}</td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Ces comptes sont un peu bas&nbsp;: une habilitation écrite autrement que «&nbsp;prendre par
      ordonnance&nbsp;» n'est pas reconnue (7 lois d'habilitation en 2004 et 9 en 2008, contre 9 et 11 selon les
      bilans du Sénat). De 2000 à 2002, le Journal officiel en données ouvertes ne contient qu'une partie des
      articles des lois.</p>

    <h2 id="liste">Chaque ordonnance de {{ anneeChoisie }}</h2>
    <p>Du plus récent au plus ancien. Le numéro mène au texte publié au Journal officiel, la ratification à
      l'article de la loi qui la prononce. Autre année&nbsp;:
      <span class="annees"><NuxtLink v-for="a in annees" :key="a" :to="vers(a)" :aria-current="a === anneeChoisie ? 'page' : undefined">{{ a }}</NuxtLink></span></p>
    <TableauDefilant :libelle="`Ordonnances de ${anneeChoisie}`">
      <caption>Ordonnances de l'article 38 de {{ anneeChoisie }} ({{ article38.length }}), et leur ratification</caption>
      <thead><tr><th>Ordonnance</th><th>Objet</th><th>Ratification</th></tr></thead>
      <tbody>
        <tr v-if="!article38.length"><td colspan="3">Aucune ordonnance de l'article 38 cette année.</td></tr>
        <tr v-for="o in article38" :key="o.numero">
          <td><a :href="o.url" rel="external">n°&nbsp;{{ o.numero }}</a><br><span class="source">{{ dateCourte(o.date) }}</span></td>
          <td>{{ o.titre }}</td>
          <td><template v-if="o.ratification"><a :href="o.ratification.url" rel="external">{{ ratification(o) }}</a>
            <span v-if="!o.ratifiee_dans_le_delai" class="source"> (après 3 ans)</span></template>
            <span v-else class="source">pas de ratification expresse lue</span></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h3 id="habilitations-liste">Lois d'habilitation de {{ anneeChoisie }}</h3>
    <ul v-if="loisHabilitation.length" class="lois">
      <li v-for="l in loisHabilitation" :key="l.loi.loi_numero">{{ l.loi.loi_titre || `Loi n° ${l.loi.loi_numero}` }}&nbsp;:
        <template v-for="(h, i) in l.articles" :key="h.url"><template v-if="i">, </template><a :href="h.url" rel="external">article {{ h.article }}</a></template></li>
    </ul>
    <p v-else class="source">Aucune loi d'habilitation lue cette année.</p>

    <h2 id="outre-mer">À part&nbsp;: ordonnances de l'article 74-1 (outre-mer)</h2>
    <p>L'article 74-1 de la Constitution permet au Gouvernement d'étendre et d'adapter par ordonnance, sans loi
      d'habilitation, les lois en vigueur en métropole à certaines collectivités d'outre-mer et à la
      Nouvelle-Calédonie. L'ordonnance devient caduque si elle n'est pas ratifiée dans les 18 mois. Ces ordonnances
      forment une série à part, jamais additionnée à la précédente.</p>
    <TableauDefilant libelle="Ordonnances de l'article 74-1 par année">
      <caption>Ordonnances de l'article 74-1 par année, et part ratifiée dans les 3 ans</caption>
      <thead><tr><th>Année</th><th class="nombre">Ordonnances</th><th class="nombre">Ratifiées dans les 3 ans</th></tr></thead>
      <tbody>
        <tr v-for="a in annees.filter(x => n(x, 'ordonnances_74_1'))" :key="a">
          <td><NuxtLink :to="vers(a, '#outre-mer-liste')">{{ a }}</NuxtLink></td>
          <td class="nombre">{{ n(a, 'ordonnances_74_1') }}</td>
          <td class="nombre">{{ n(a, 'ratifiees_3_ans_74_1') }}<span v-if="incomplete(a, 'ratifiees_3_ans_74_1')" class="source"> (délai en cours)</span></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2000</th><td class="nombre">{{ somme('ordonnances_74_1') }}</td>
        <td class="nombre">{{ somme('ratifiees_3_ans_74_1') }}</td></tr></tfoot>
    </TableauDefilant>
    <template v-if="outreMer.length">
      <h3 id="outre-mer-liste">Ordonnances de l'article 74-1 de {{ anneeChoisie }}</h3>
      <ul class="lois">
        <li v-for="o in outreMer" :key="o.numero"><a :href="o.url" rel="external">n°&nbsp;{{ o.numero }}</a> du {{ dateCourte(o.date) }}&nbsp;: {{ o.titre }}</li>
      </ul>
    </template>

    <CommentLire>
      <li>Le nombre d'ordonnances dit combien de fois le Gouvernement a légiféré à la place du Parlement, avec son
        autorisation. Le site ne juge ni leur objet ni l'usage de la procédure&nbsp;: chaque ordonnance mène à son texte.</li>
      <li>Une ordonnance non ratifiée reste en vigueur. Depuis sa <a href="https://www.conseil-constitutionnel.fr/decision/2020/2020843QPC.htm" rel="external">décision
        n° 2020-843 QPC du 28 mai 2020</a>, le Conseil constitutionnel juge qu'une fois le délai d'habilitation expiré,
        ses dispositions qui relèvent du domaine de la loi peuvent être contestées par une question prioritaire de
        constitutionnalité. La ratification mesure le contrôle du Parlement, pas la validité du texte.</li>
      <li>Seule la ratification expresse est comptée&nbsp;: une loi qui dit que l'ordonnance «&nbsp;est ratifiée&nbsp;»
        ou que des ordonnances «&nbsp;sont ratifiées&nbsp;». Une ratification implicite ou partielle n'est pas comptée.</li>
      <li>Certaines années pèsent lourd&nbsp;: la crise sanitaire (122 ordonnances en 2020), les grandes recodifications
        (code de la commande publique, code pénitentiaire), les extensions outre-mer. Les ordonnances de fin de
        législature ont aussi moins de temps pour être ratifiées.</li>
    </CommentLire>

    <PiedIndicateur :indicateur="or" donnees="Journal officiel (fonds JORF de la DILA), Licence ouverte 2.0" csv="/api/export/indicateurs/OR.csv" />
    <p class="source">Liste des ordonnances depuis 2000, avec leur loi de ratification&nbsp;: <a href="/api/export/ordonnances.csv">télécharger (CSV)</a>.</p>
  </div>
</template>

<style scoped>
.annees { display: inline-flex; flex-wrap: wrap; gap: .2rem .5rem; }
.annees a[aria-current] { font-weight: 600; text-decoration: none; color: var(--encre); }
.lois { max-width: 50rem; }
.lois li { margin: .3rem 0; }
</style>
