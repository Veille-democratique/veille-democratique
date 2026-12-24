<script setup lang="ts">
// G8 : recours du Gouvernement à l'article 44, alinéas 2 et 3, de la Constitution, à l'Assemblée nationale (étude
// des autres procédures du 04/12/2026, docs/synthese/etude-autres-procedures.md, réponse 3 du porteur). Registre lu
// dans chaque compte rendu (backend/indicateurs/article44.py) ; un recours par texte et par jour (réponse du
// porteur du 04/12/2026). Barres et nombres cliquables qui filtrent la liste, étiquettes retirables (modèle G4).
interface Recours {
  date: string; legislature: number; alinea: number; texte: string; dossier_url: string
  seances: string[]; comptes_rendus: string[]; auteur: string; objet: string
}
interface Article44 { corpus_jusquau: string; comptes: { legislature: number; alinea_2: number; alinea_3: number }[]; recours: Recours[] }

const { data, error } = await useFetch<Article44>('/api/article-44', { key: 'article-44' })
const { data: legislatures } = await useLegislatures()
exigerDonnees(error)

const comptes = computed(() => data.value?.comptes ?? [])
const recours = computed(() => data.value?.recours ?? [])
const total = (a: 2 | 3) => comptes.value.reduce((t, c) => t + (a === 2 ? c.alinea_2 : c.alinea_3), 0)
const NOMS_ALINEA: Record<string, string> = { 2: 'amendements écartés (alinéa 2)', 3: 'vote bloqué (alinéa 3)' }

// ---------- filtres (adresse : ?legislature=17&alinea=2) ----------
const route = useRoute()
interface Filtres { legislature?: string; alinea?: string }
const filtres = computed<Filtres>(() => {
  const l = route.query.legislature, a = route.query.alinea
  return {
    legislature: typeof l === 'string' && ['15', '16', '17'].includes(l) ? l : undefined,
    alinea: typeof a === 'string' && ['2', '3'].includes(a) ? a : undefined,
  }
})
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#recours' })
const actifs = computed(() => {
  const f = filtres.value, res: { nom: string; sans: Filtres }[] = []
  if (f.legislature) res.push({ nom: `${f.legislature}e législature`, sans: { ...f, legislature: undefined } })
  if (f.alinea) res.push({ nom: NOMS_ALINEA[f.alinea]!, sans: { ...f, alinea: undefined } })
  return res
})
const liste = computed(() => recours.value.filter(r =>
  (!filtres.value.legislature || String(r.legislature) === filtres.value.legislature)
  && (!filtres.value.alinea || String(r.alinea) === filtres.value.alinea)))

const categories = computed(() => comptes.value.map(c => libelleLegislature(c.legislature, legislatures.value)))
function choisir(c: string) {
  const l = comptes.value[categories.value.indexOf(c)]?.legislature
  if (l) navigateTo(vers({ ...filtres.value, legislature: String(l) }))
}

useSeoMeta({
  title: 'Article 44 : amendements écartés et vote bloqué',
  description: "Recours du Gouvernement à l'article 44 de la Constitution à l'Assemblée nationale depuis 2017 : refus d'examiner les amendements non soumis à la commission et vote bloqué, chaque recours daté et lié au compte rendu de la séance.",
})
</script>

<template>
  <div class="graphique-premier">
    <FilAriane page="Article 44 : amendements écartés et vote bloqué" />
    <h1>Article 44&nbsp;: amendements écartés et vote bloqué</h1>
    <ReponseIndicateur :date="data?.corpus_jusquau">
      Depuis juin 2017, le Gouvernement a demandé à l'Assemblée nationale un vote bloqué
      (article 44, alinéa 3, de la Constitution) <strong>{{ total(3) }}</strong>&nbsp;fois,
      et s'est opposé à l'examen des amendements non soumis à la commission (alinéa 2) <strong>{{ total(2) }}</strong>&nbsp;fois.
    </ReponseIndicateur>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 id="graphique" class="titre-graphique">Recours par législature</h2>
    <p class="invite">Cliquez sur une barre pour voir ses recours.</p>
    <GraphiqueBarres titre="Recours du Gouvernement à l'article 44, alinéas 2 et 3, à l'Assemblée nationale, par législature"
      :categories="categories" cliquable @choisir="choisir"
      :series="[{ nom: 'Amendements écartés (alinéa 2)', valeurs: comptes.map(c => c.alinea_2), couleur: 'principale' },
                { nom: 'Vote bloqué (alinéa 3)', valeurs: comptes.map(c => c.alinea_3), couleur: 'secondaire' }]" />
    <ActionsGraphique tableau="#donnees" methode="#methode" />

    <MesureIndicateur code="G8" />
    <p>L'article 44 de la Constitution donne aux parlementaires et au Gouvernement le droit d'amendement. Son
      alinéa 2 permet au Gouvernement, une fois le débat ouvert, de s'opposer à l'examen de tout amendement qui n'a pas
      été soumis à la commission. Son alinéa 3 lui permet de demander un seul vote sur tout ou partie du texte, en ne
      retenant que les amendements qu'il a proposés ou acceptés.</p>

    <TableauDefilant id="donnees" libelle="Recours à l'article 44 par législature">
      <caption>Recours du Gouvernement à l'article 44 de la Constitution à l'Assemblée nationale, par législature</caption>
      <thead><tr><th>Législature</th><th class="nombre serie-principale"><span class="pastille-serie" aria-hidden="true" />Alinéa 2</th>
        <th class="nombre serie-secondaire"><span class="pastille-serie" aria-hidden="true" />Alinéa 3</th><th class="nombre">Total</th></tr></thead>
      <tbody>
        <tr v-for="c in comptes" :key="c.legislature">
          <td>{{ c.legislature }}e</td>
          <td class="nombre"><LienNombre :n="c.alinea_2" :to="vers({ legislature: String(c.legislature), alinea: '2' })" quoi="afficher les recours" /></td>
          <td class="nombre"><LienNombre :n="c.alinea_3" :to="vers({ legislature: String(c.legislature), alinea: '3' })" quoi="afficher les recours" /></td>
          <td class="nombre"><LienNombre :n="c.alinea_2 + c.alinea_3" :to="vers({ legislature: String(c.legislature) })" quoi="afficher les recours" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total</th><td class="nombre">{{ total(2) }}</td><td class="nombre">{{ total(3) }}</td><td class="nombre">{{ total(2) + total(3) }}</td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Un recours par texte et par jour&nbsp;: quand le Gouvernement renouvelle sa demande dans une seconde
      séance du même jour sur le même texte, les deux comptes rendus sont donnés en liens. Les législatures n'ont pas la
      même durée (de 2 à 5 ans).</p>

    <h2 id="recours">Chaque recours</h2>
    <p>Du plus récent au plus ancien. Le texte mène au dossier législatif, la séance à son compte rendu.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} recours<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <TableauDefilant libelle="Recours à l'article 44">
      <caption>Recours du Gouvernement à l'article 44 de la Constitution, lus dans les comptes rendus</caption>
      <thead><tr><th>Date</th><th>Alinéa</th><th>Texte</th><th>Ce qui a été demandé</th><th>Compte rendu</th></tr></thead>
      <tbody>
        <tr v-if="!liste.length"><td colspan="5">Aucun recours ne correspond à ces filtres.</td></tr>
        <tr v-for="r in liste" :key="r.date + r.texte">
          <td class="date">{{ dateCourte(r.date) }}<br><span class="source">{{ r.legislature }}e législature</span></td>
          <td>{{ r.alinea }}</td>
          <td><a :href="r.dossier_url" rel="external">{{ r.texte }}</a></td>
          <td>{{ r.objet }} <span class="source">({{ r.auteur }})</span></td>
          <td><template v-for="(u, i) in r.comptes_rendus" :key="u"><template v-if="i"><br></template><a :href="u" rel="external">séance{{ r.comptes_rendus.length > 1 ? ` ${i + 1}` : '' }}</a></template></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2 id="methode">Comment cette liste est établie</h2>
    <p class="texte">Les comptes rendus intégraux des séances de l'Assemblée nationale (données ouvertes, Licence
      ouverte&nbsp;2.0) sont parcourus à la recherche des passages qui citent l'article 44 ou un vote unique. Chaque
      séance repérée est lue&nbsp;: un orateur qui évoque l'article, ou des députés qui demandent au Gouvernement d'y
      recourir, ne font pas un recours. Seules comptent les demandes du Gouvernement que la présidence de séance
      applique. Les comptes rendus ont été lus jusqu'au {{ dateFr(data?.corpus_jusquau) }}&nbsp;; les séances suivantes
      sont repérées chaque nuit, puis lues avant d'être ajoutées. Le Sénat n'est pas compté.</p>

    <CommentLire>
      <li>Le nombre de recours ne dit pas combien d'amendements ont été écartés&nbsp;: un seul recours peut en écarter
        des centaines.</li>
      <li>Depuis 2017, plusieurs demandes faites par des députés ont été refusées par le Gouvernement, qui dit n'y
        recourir qu'avec l'accord d'une majorité des groupes&nbsp;; elles ne figurent pas dans la liste.</li>
      <li>Les législatures n'ont pas la même durée&nbsp;: la 16e a duré deux ans.</li>
    </CommentLire>
  </div>
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.date { white-space: nowrap; }
.texte { max-width: 50rem; }
</style>
