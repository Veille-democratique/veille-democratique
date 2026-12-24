<script setup lang="ts">
import type { Engagement } from '~/composables/useObservatoire'
import { LIBELLE_DESCENDRE, anneesDesLegislatures, clesAnnees, enVueAnnees, libelleAnnee, sansVueAnnees, versVueAnnees } from '~/utils/annees'

// Indicateur 1 : engagements 49.3. Niveaux : législatures → années parlementaires → sessions et liste.
// Chaque niveau a sa propre URL : /indicateurs/49-3, /indicateurs/49-3/17, /indicateurs/49-3/17/2024-2025 ; au premier
// niveau, ?detail=annees : toutes les années parlementaires, toutes législatures (demande du porteur du 04/12/2026).
definePageMeta({ validate: route => niveauValide(route.params.niveau, 2) })

const route = useRoute()
const niveau = computed(() => (route.params.niveau as string[] | undefined)?.filter(Boolean) ?? [])
const legislature = computed(() => (niveau.value[0] ? Number(niveau.value[0]) : undefined))
const annee = computed(() => niveau.value[1])
const vueAnnees = computed(() => !legislature.value && enVueAnnees(route))

const { data: i1, error: erreurI1 } = await useIndicateur('I1', 'legislature')
// Total depuis 1958 (indicateur HI, même série que la section « Depuis 1958 ») : réponse et titre de la page principale
// (plan de communication, C1, lot 2, 19/12/2026 : « combien de 49.3 », « combien de motions de censure »). Sans
// réponse de l'API, la phrase est omise (la section « Depuis 1958 » plus bas signale l'erreur).
const { data: hi } = await useIndicateur('HI', 'legislature')
const depuis1958 = (v: string) => (hi.value?.valeurs ?? []).filter(x => x.ventilation === v).reduce((t, x) => t + (x.numerateur ?? 0), 0)
const { data: legislatures } = await useLegislatures()
const { data: gouvernements } = await useGouvernements()
const { data: engagements, error: erreurEngagements } = await useEngagements(legislature)

const valeur = (periode: string, ventilation: string) =>
  Number(i1.value?.valeurs.find(v => v.periode === periode && v.ventilation === ventilation)?.valeur ?? 0)

const selection = computed(() => (engagements.value ?? []).filter(e => !annee.value || e.annee_parlementaire === annee.value))
// Filtre de la liste par thème du Sénat (n'agit pas sur le graphique ni sur les chiffres de l'indicateur)
const theme = ref('')
watch(() => route.path, () => { theme.value = '' })
const liste = computed(() => selection.value.filter(e => !theme.value || e.themes.some(t => t.slug === theme.value)))
const dateReference = computed(() => dateComposition(selection.value[0]?.date, legislature.value, annee.value, legislatures.value))
exigerDonnees(erreurI1, erreurEngagements)
exigerNiveau(() => !annee.value || (engagements.value ?? []).some(e => e.annee_parlementaire === annee.value), engagements)

// Données du graphique selon le niveau
const graphique = computed(() => {
  if (vueAnnees.value) {
    const cleA = (e: Engagement) => `${e.legislature}/${e.annee_parlementaire}`
    const cles = clesAnnees([...anneesDesLegislatures(legislatures.value, LEGISLATURES), ...selection.value.map(cleA)], LEGISLATURES)
    const de = (c: string) => selection.value.filter(e => cleA(e) === c)
    return { categories: cles.map(c => libelleAnnee(c, cles)), cles,
      budget: cles.map(c => de(c).filter(e => e.budgetaire).length), autres: cles.map(c => de(c).filter(e => !e.budgetaire).length),
      textes: cles.map(c => new Set(de(c).filter(e => e.texte_uid).map(e => e.texte_uid)).size) }
  }
  if (!legislature.value) {
    const legs = LEGISLATURES
    return { categories: legs.map(l => libelleLegislature(l, legislatures.value)), cles: legs,
      budget: legs.map(l => valeur(l, 'budgetaire')), autres: legs.map(l => valeur(l, 'autres')),
      textes: legs.map(l => valeur(l, 'textes_distincts')) }
  }
  const cle = (e: Engagement) => (annee.value ? e.session : e.annee_parlementaire)
  const cles = [...new Set(selection.value.map(cle))].sort()
  const compte = (c: string, b: boolean) => selection.value.filter(e => cle(e) === c && e.budgetaire === b).length
  const textesDe = (c: string) => new Set(selection.value.filter(e => cle(e) === c && e.texte_uid).map(e => e.texte_uid)).size
  return { categories: cles, cles, budget: cles.map(c => compte(c, true)), autres: cles.map(c => compte(c, false)), textes: cles.map(textesDe) }
})

// Compte par texte (refonte de l'analyse, 04/12/2026, réponse 6) : un budget et une réforme comptent chacun pour un
// engagement ; le titre du texte et le nombre d'engagements qu'il a reçus permettent de les distinguer.
const nbTextes = computed(() => legislature.value
  ? new Set(selection.value.filter(e => e.texte_uid).map(e => e.texte_uid)).size
  : graphique.value.textes.reduce((a, b) => a + b, 0))
const parTexte = computed(() => {
  const m = new Map<string, { texte: string; url: string | null; budgetaire: boolean; dates: string[] }>()
  for (const e of selection.value) {
    const k = e.texte_uid ?? e.uid
    const t = m.get(k) ?? { texte: e.texte ?? '—', url: e.texte_url, budgetaire: e.budgetaire, dates: [] }
    t.dates.push(e.date); m.set(k, t)
  }
  return [...m.values()].map(t => ({ ...t, dates: [...t.dates].sort() })).sort((a, b) => b.dates.length - a.dates.length || a.dates[0]!.localeCompare(b.dates[0]!))
})

// Gouvernements en place pendant chaque période du tableau, et pendant la période affichée (phase C)
const gouvCle = (cle: string) => gouvernementsDe(gouvernements.value, legislature.value
  ? bornesPeriode(legislature.value, legislatures.value, annee.value ?? cle, annee.value ? cle : undefined)
  : bornesPeriode(Number(cle.split('/')[0]), legislatures.value, cle.split('/')[1]))
const gouvPeriode = computed(() => legislature.value
  ? gouvernementsDe(gouvernements.value, bornesPeriode(legislature.value, legislatures.value, annee.value)) : '')

function choisir(categorie: string) {
  if (annee.value) return
  const i = graphique.value.categories.indexOf(categorie)
  navigateTo(`/indicateurs/49-3/${[...niveau.value, graphique.value.cles[i]].join('/')}`)
}

// Titres sur un même modèle pour les trois indicateurs (décision H1 du 06/11/2026)
const titre = computed(() => annee.value
  ? `Engagements 49.3 — ${annee.value} (${legislature.value}e législature)`
  : legislature.value ? `Engagements 49.3 — ${legislature.value}e législature` : 'Engagements de responsabilité (49.3)')
const parNiveau = computed(() => annee.value ? 'par session' : legislature.value ? 'par année parlementaire'
  : vueAnnees.value ? 'par année parlementaire, toutes législatures' : 'par législature')
const descendre = computed(() => legislature.value || vueAnnees.value ? undefined : versVueAnnees(route))
// Niveau précédent du fil d'Ariane (pour le raccourci « remonter »)
const parent = computed(() => annee.value ? `/indicateurs/49-3/${legislature.value}` : legislature.value ? '/indicateurs/49-3'
  : vueAnnees.value ? sansVueAnnees(route) : undefined)
// Ligne « Total » du tableau (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const somme = (xs: number[]) => xs.reduce((a, b) => a + b, 0)
const total = computed(() => graphique.value.budget.reduce((a, b) => a + b, 0) + graphique.value.autres.reduce((a, b) => a + b, 0))

useDataset({ nom: () => titre.value, description: () => `Engagements de responsabilité du Gouvernement (article 49, alinéa 3) : ${total.value} sur la période, données sourcées de l'Assemblée nationale.`, csv: '/api/export/engagements.csv', methode: () => i1.value?.definition.texte_methode })
const principale = computed(() => !legislature.value && !annee.value)
useSeoMeta({
  title: () => principale.value ? '49.3 : combien de fois depuis 1958 ? Liste des engagements' : titre.value,
  description: () => `${total.value} ${pl(total.value, 'engagement')} de la responsabilité du Gouvernement (article 49, alinéa 3)${principale.value ? ' depuis juin 2017' : ''}${principale.value && depuis1958('engagements') ? `, ${depuis1958('engagements')} depuis 1958` : ''} — données sourcées de l'Assemblée nationale.`,
})
</script>

<template>
  <div class="graphique-premier">
    <FilAriane>
      <NuxtLink to="/indicateurs/49-3">Engagements de responsabilité (49.3)</NuxtLink>
      <template v-if="legislature"> › <NuxtLink :to="`/indicateurs/49-3/${legislature}`">{{ legislature }}e législature</NuxtLink></template>
      <template v-if="annee"> › {{ annee }}</template>
    </FilAriane>
    <h1>{{ titre }}</h1>
    <ReponseIndicateur :date="i1?.date_calcul" page="49-3" :legislature="legislature">
      {{ periodeAffichee(legislature, annee) }}, le Gouvernement a engagé sa responsabilité sur un texte
      (<Terme slug="article-49-alinea-3">article 49, alinéa 3</Terme>, de la Constitution) <strong>{{ total }}</strong>&nbsp;fois,
      dont <strong>{{ graphique.budget.reduce((a, b) => a + b, 0) }}</strong> sur des textes budgétaires.
    </ReponseIndicateur>
    <AvisSourceFigee court page="49-3" :legislature="legislature" />
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <div class="grille">
      <section id="graphique" aria-label="Graphique">
        <p v-if="!annee" class="invite">Cliquez sur une barre pour voir la liste.</p>
        <GraphiqueBarres :titre="`Engagements 49.3 ${parNiveau}`" :categories="graphique.categories" :cliquable="!annee" @choisir="choisir"
          :series="[{ nom: 'Textes budgétaires', valeurs: graphique.budget, couleur: 'principale' },
                    { nom: 'Autres textes', valeurs: graphique.autres, couleur: 'secondaire' }]" />
        <p v-if="gouvPeriode" class="source">Gouvernements de la période&nbsp;: {{ gouvPeriode }}.</p>
        <ActionsGraphique :descendre="descendre" :descendre-libelle="LIBELLE_DESCENDRE" :parent="parent" :tableau="legislature ? '#detail' : '#donnees'" methode="/methodologie#indicateur-49-3" />
      </section>
      <aside>
        <CompositionContexte :date="dateReference" />
      </aside>
    </div>

    <p class="precision">Ces engagements
      portent sur <strong>{{ nbTextes }}</strong>&nbsp;texte{{ nbTextes > 1 ? 's' : '' }} différent{{ nbTextes > 1 ? 's' : '' }}.
      <template v-if="principale && depuis1958('engagements')">Depuis 1958, sous la Ve République&nbsp;:
        <strong>{{ depuis1958('engagements') }}</strong>&nbsp;engagements, dont <strong>{{ depuis1958('engagements_budgetaires') }}</strong>
        sur des textes budgétaires.</template></p>
    <AvisSourceFigee page="49-3" :legislature="legislature" />
    <MesureIndicateur v-if="!legislature" code="G1" />

    <TableauDefilant id="donnees" :libelle="`Engagements 49.3 ${parNiveau}`">
      <caption>Engagements 49.3 {{ parNiveau }}</caption>
      <thead><tr><th>{{ annee ? 'Session' : legislature || vueAnnees ? 'Année parlementaire' : 'Législature' }}</th>
        <th class="nombre serie-principale"><span class="pastille-serie" aria-hidden="true" />Textes budgétaires</th><th class="nombre serie-secondaire"><span class="pastille-serie" aria-hidden="true" />Autres textes</th><th class="nombre">Total</th><th class="nombre">Textes différents</th><th>Gouvernements</th></tr></thead>
      <tbody>
        <tr v-for="(c, i) in graphique.categories" :key="c">
          <td><NuxtLink v-if="!annee" :to="`/indicateurs/49-3/${[...niveau, graphique.cles[i]].join('/')}`">{{ c }}</NuxtLink><span v-else>{{ c }}</span></td>
          <td class="nombre serie-principale">{{ graphique.budget[i] }}</td><td class="nombre serie-secondaire">{{ graphique.autres[i] }}</td>
          <td class="nombre">{{ graphique.budget[i]! + graphique.autres[i]! }}</td><td class="nombre">{{ graphique.textes[i] }}</td><td>{{ gouvCle(graphique.cles[i]!) }}</td>
        </tr>
      </tbody>
      <tfoot v-if="graphique.categories.length > 1"><tr><th scope="row">Total</th>
        <td class="nombre">{{ somme(graphique.budget) }}</td><td class="nombre">{{ somme(graphique.autres) }}</td>
        <td class="nombre">{{ total }}</td><td class="nombre">{{ nbTextes }}</td><td /></tr></tfoot>
    </TableauDefilant>

    <template v-if="legislature">
      <h2 id="par-texte">Engagements par texte</h2>
      <TableauDefilant libelle="Engagements par texte">
        <caption>Engagements 49.3 par texte, {{ legislature }}e législature{{ annee ? `, année parlementaire ${annee}` : "" }}</caption>
        <thead><tr><th>Texte</th><th>Type de texte</th><th class="nombre">Engagements</th><th>Dates</th></tr></thead>
        <tbody>
          <tr v-for="t in parTexte" :key="t.texte + t.dates[0]">
            <td><a v-if="t.url" :href="t.url" rel="external">{{ t.texte }}</a><span v-else>{{ t.texte }}</span></td>
            <td :class="t.budgetaire ? 'serie-principale' : 'serie-secondaire'" class="type-texte">
              <span class="pastille-serie" aria-hidden="true" />{{ t.budgetaire ? 'Budgétaire' : 'Autre texte' }}</td>
            <td class="nombre">{{ t.dates.length }}</td><td class="date">{{ t.dates.map(dateCourte).join(', ') }}</td>
          </tr>
        </tbody>
      </TableauDefilant>

      <h2 id="detail">Liste des engagements</h2>
      <FiltreTheme v-model="theme" :lignes="selection" />
      <TableauDefilant class="large" libelle="Liste des engagements">
        <thead><tr><th>Date</th><th>Gouvernement</th><th>Type de texte</th><th>Texte</th><th><Terme slug="lecture">Lecture</Terme></th><th><Terme slug="session">Session</Terme></th><th class="nombre">Sièges des groupes non déclarés d'opposition</th><th class="nombre">Motions</th><th>Source</th></tr></thead>
        <tbody>
          <tr v-for="e in liste" :key="e.uid">
            <td class="date">{{ dateCourte(e.date) }}</td><td>{{ e.gouvernement ?? '—' }}</td>
            <!-- Type aux couleurs de l'histogramme : pastille de la série + texte contrasté -->
            <td :class="e.budgetaire ? 'serie-principale' : 'serie-secondaire'" class="type-texte">
              <span class="pastille-serie" aria-hidden="true" />{{ e.budgetaire ? 'Budgétaire' : 'Autre texte' }}</td>
            <!-- Liens vers les sources primaires (phase E5) : dossier du texte et dossier d'engagement à l'AN -->
            <td><a v-if="e.texte_url" :href="e.texte_url" rel="external">{{ e.texte }}</a><span v-else>{{ e.texte ?? '—' }}</span>
              <EtiquettesThemes :themes="e.themes" /></td>
            <td>{{ e.lecture }}</td><td>{{ e.annee_parlementaire }}, {{ e.session }}</td>
            <td class="nombre">{{ horsOpposition(e) }}</td>
            <td class="nombre">{{ e.nombre_motions }}</td>
            <CelluleSource :source="e.source" />
          </tr>
        </tbody>
      </TableauDefilant>
    </template>

    <Depuis1958 v-if="!legislature" quoi="engagements" />
    <BudgetParOrdonnance v-if="!legislature" />

    <CommentLire>
      <li>Chaque engagement de responsabilité est compté une fois&nbsp;; un même texte peut en recevoir plusieurs, à des lectures différentes.</li>
      <li>Le texte engagé est considéré comme adopté sans vote, sauf si une <Terme slug="motion-de-censure">motion de censure</Terme> est adoptée.</li>
      <li>Textes budgétaires&nbsp;: <Terme slug="loi-de-finances">lois de finances</Terme> et <Terme slug="loi-de-financement-de-la-securite-sociale">de financement de la sécurité sociale</Terme>, y compris rectificatives, d'après la procédure du dossier législatif. La catégorie suit la procédure, pas le contenu&nbsp;: une réforme portée par un texte financier est classée budgétaire. Le titre de chaque texte figure dans le tableau par texte, au niveau d'une législature.</li>
      <li>Gouvernement en place à la date de l'engagement, tel que l'Assemblée le publie. Sièges des groupes non déclarés d'opposition&nbsp;: députés des groupes que l'Assemblée publie comme «&nbsp;majoritaire&nbsp;» ou «&nbsp;minoritaire&nbsp;» (article 19 de son règlement), à cette date, à comparer à la majorité absolue (289 sièges quand les 577 sont pourvus). L'Assemblée ne publie pas ces positions pour la 17e législature&nbsp;: rien n'est déduit.</li>
      <li>Depuis 1958&nbsp;: avant 2017, l'Assemblée ne publie pas ces données en fichiers ouverts. La série vient de la liste tenue sur son site, lue telle qu'elle est écrite. Une date manifestement erronée y est corrigée, et la correction est publiée. Textes budgétaires&nbsp;: d'après leur intitulé.</li>
      <li>Les législatures n'ont pas la même durée (la 16e a duré deux ans, la 17e est en cours)&nbsp;: les totaux ne se comparent pas directement.</li>
    </CommentLire>
    <PiedIndicateur :indicateur="i1" donnees="dossiers législatifs de l'Assemblée nationale" csv="/api/export/engagements.csv" />
  </div>
</template>
