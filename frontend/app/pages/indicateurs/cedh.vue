<script setup lang="ts">
// R1 : arrêts de la Cour européenne des droits de l'homme contre la France (jalon CEDH, étape g ; règles D1 à D11
// de docs/synthese/cedh-definitions.md ; forme choisie par le porteur le 18/12/2026 : gabarit des indicateurs).
// Série par année : tableau annuel de la Cour quand il existe (il fait foi pour une année close), sinon nos fiches
// HUDOC. Chaque arrêt lu a son lien HUDOC (condition de la Cour) ; un numéro d'article est toujours suivi de son
// libellé (D11). Barres et nombres cliquables qui filtrent la liste, étiquettes retirables (modèle G4).
interface Annee {
  annee: number; source: 'cour' | 'fiches'; url_tableau: string; en_cours: boolean
  total: number; violation: number; non_violation: number; reglement_radiation: number; autres_arrets: number
  fiches: number; fiches_violation: number; non_definitifs: number; renvoyes: number; listes: number | null
}
interface Article { code: string; libelle: string }
interface Arret {
  itemid: string; url: string; titre: string; date: string; date_introduction: string | null; numeros_requete: string[]
  formation: string; categorie: string; statut: string; grande_chambre: string; violation_conditionnelle: boolean
  articles_violes: Article[]; articles_non_violes: Article[]
  execution: { url: string; close: boolean; surveillance: string; type_affaire: string; groupe: string; date_definitive: string | null; date_resolution_finale: string | null } | null
}
interface Cedh { annees: Annee[]; articles: { colonne: string; libelle: string; par_annee: Record<string, number> }[]; arrets: Arret[] }

const { data, error } = await useFetch<Cedh>('/api/cedh', { key: 'cedh' })
exigerDonnees(error)

const annees = computed(() => data.value?.annees ?? [])
const arrets = computed(() => data.value?.arrets ?? [])
const cour = computed(() => annees.value.filter(a => a.source === 'cour'))
const premiere = computed(() => cour.value[0]?.annee)
const derniere = computed(() => cour.value.at(-1))
const somme = (l: Annee[], k: keyof Annee) => l.reduce((t, a) => t + Number(a[k]), 0)
const fichesSeules = computed(() => annees.value.filter(a => a.source === 'fiches'))
// Articles : total sur les années des tableaux, et dernière année
const articles = computed(() => (data.value?.articles ?? []).map(c => ({
  ...c,
  total: Object.values(c.par_annee).reduce((t, n) => t + n, 0),
  dernier: derniere.value ? c.par_annee[String(derniere.value.annee)] ?? 0 : 0,
})).filter(c => c.total > 0))

const SERIES = computed(() => [
  { nom: 'Au moins une violation', valeurs: annees.value.map(a => a.violation), couleur: 'principale' as const },
  { nom: 'Aucune violation', valeurs: annees.value.map(a => a.non_violation), couleur: 'secondaire' as const },
  { nom: 'Règlement amiable, radiation ou autre arrêt', valeurs: annees.value.map(a => a.reglement_radiation + a.autres_arrets), couleur: 'autre' as const },
])
const CLASSES: Record<string, string> = {
  violation: 'au moins une violation', non_violation: 'aucune violation', autre: 'règlement, radiation ou autre',
}
const classeDe = (a: Arret) => a.categorie === 'violation' || a.categorie === 'non_violation' ? a.categorie : 'autre'
const FORMATIONS: Record<string, string> = { 'grande chambre': 'Grande Chambre', chambre: 'chambre', comité: 'comité' }

// ---------- filtres (adresse : ?annee=2025&classe=violation&article=8) ----------
const route = useRoute()
interface Filtres { annee?: string; classe?: string; article?: string }
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: annees.value.some(a => String(a.annee) === q('annee')) ? q('annee') : undefined,
  classe: q('classe') && q('classe')! in CLASSES ? q('classe') : undefined,
  article: q('article') && /^[0-9P-]{1,6}$/.test(q('article')!) ? q('article') : undefined,
}))
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#arrets' })
const libelleArticle = (code: string) => arrets.value.flatMap(a => a.articles_violes).find(x => x.code === code)?.libelle ?? `article ${code}`
const actifs = computed(() => {
  const f = filtres.value, res: { nom: string; sans: Filtres }[] = []
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.classe) res.push({ nom: CLASSES[f.classe]!, sans: { ...f, classe: undefined } })
  if (f.article) res.push({ nom: `violation de l'${libelleArticle(f.article)}`, sans: { ...f, article: undefined } })
  return res
})
const liste = computed(() => arrets.value.filter(a => {
  const f = filtres.value
  return (!f.annee || a.date.startsWith(f.annee)) && (!f.classe || classeDe(a) === f.classe)
    && (!f.article || a.articles_violes.some(x => x.code === f.article))
}))
const anneeFiltree = computed(() => annees.value.find(a => String(a.annee) === filtres.value.annee))
// Années dont les fiches ne sont pas toutes lues : la liste ne montre qu'une partie des arrêts
const lecture = (a: Annee) => a.listes === null ? 'pas encore listée' : a.fiches >= a.listes ? 'complète' : `${a.fiches} sur ${a.listes}`
// Année pas encore lue (décision du porteur du 18/12/2026) : ses nombres, ceux de la Cour, mènent au tableau de la
// Cour au lieu de filtrer une liste vide ; ils redeviennent des filtres quand toutes les fiches de l'année sont lues
const nonLue = (a: Annee) => !!a.url_tableau && lecture(a) !== 'complète'
const cible = (a: Annee, f: Filtres) => nonLue(a) ? a.url_tableau : vers(f)
const quoiDe = (a: Annee) => nonLue(a) ? 'ouvrir le tableau de la Cour (arrêts pas encore lus)' : 'afficher les arrêts'
const categories = computed(() => annees.value.map(a => String(a.annee)))
function choisir(c: string) { navigateTo(vers({ ...filtres.value, annee: c })) }
// Articles violés dans les fiches (filtre de la liste)
const articlesFiches = computed(() => {
  const n = new Map<string, { libelle: string; n: number }>()
  for (const a of arrets.value) if (a.statut !== 'renvoyé') for (const x of a.articles_violes) {
    const e = n.get(x.code) ?? { libelle: x.libelle, n: 0 }; e.n++; n.set(x.code, e)
  }
  return [...n.entries()].sort((a, b) => b[1].n - a[1].n)
})
const statut = (a: Arret) => a.statut === 'non définitif' ? 'non définitif' : a.statut === 'renvoyé' ? 'renvoyé en Grande Chambre' : 'définitif'
const execution = (e: NonNullable<Arret['execution']>) => [
  e.close ? `surveillance close${e.date_resolution_finale ? ` le ${dateCourte(e.date_resolution_finale)}` : ''}` : 'surveillance en cours',
  e.surveillance ? `${e.surveillance === 'soutenue' ? 'soutenue' : 'standard'}` : '',
  e.type_affaire === 'L' ? 'affaire de référence' : e.type_affaire === 'R' ? 'affaire répétitive' : '',
].filter(Boolean).join(', ')

useSeoMeta({
  title: 'Cour européenne des droits de l’homme : arrêts contre la France',
  description: 'Arrêts de la Cour européenne des droits de l’homme contre la France depuis 2010 : nombre par année et par article violé, d’après les tableaux de la Cour, et chaque arrêt récent avec son lien HUDOC et l’état de son exécution.',
})
</script>

<template>
  <div class="graphique-premier">
    <FilAriane page="Cour européenne des droits de l’homme" />
    <h1>Cour européenne des droits de l’homme&nbsp;: arrêts contre la France</h1>
    <ReponseIndicateur>
      <template v-if="cour.length">De {{ premiere }} à {{ derniere?.annee }}, la Cour européenne des droits de l’homme a rendu
      <strong>{{ somme(cour, 'total') }}</strong> arrêts contre la France, dont <strong>{{ somme(cour, 'violation') }}</strong>
      constatant au moins une violation de la Convention.</template>
    </ReponseIndicateur>
    <p class="texte"><strong>Un arrêt juge souvent des faits survenus cinq à dix ans plus tôt.</strong></p>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 id="graphique" class="titre-graphique">Arrêts par année</h2>
    <p class="invite">Cliquez sur une barre pour voir ses arrêts.</p>
    <GraphiqueBarres titre="Arrêts de la Cour européenne des droits de l’homme contre la France, par année de l’arrêt et par issue"
      :categories="categories" :series="SERIES" cliquable :incompletes="annees.map(a => a.en_cours)" @choisir="choisir" />
    <ActionsGraphique tableau="#donnees" methode="#methode" />
    <p class="source">Jusqu’en {{ derniere?.annee }}&nbsp;: tableaux annuels de la Cour («&nbsp;Violations par article et
      par État&nbsp;»). Ensuite&nbsp;: nos fiches HUDOC, jusqu’à la parution du tableau suivant. L’année en cours est
      incomplète.</p>

    <p class="texte"><template v-if="cour.length && derniere">En {{ derniere.annee }}&nbsp;: {{ derniere.total }} arrêts, dont {{ derniere.violation }} de violation. </template>
      <template v-for="a in fichesSeules" :key="a.annee">En {{ a.annee }}{{ a.en_cours ? ', année en cours' : '' }}, nos
        fiches comptent {{ a.total }} {{ pl(a.total, 'arrêt') }}, dont {{ a.violation }} de violation. </template></p>
    <p class="texte">L’année est celle de l’arrêt, pas celle des faits. La requête a d’abord dû épuiser les recours
      devant les juridictions françaises.</p>
    <MesureIndicateur code="R1" />

    <TableauDefilant id="donnees" libelle="Arrêts par année">
      <caption>Arrêts de la Cour européenne des droits de l’homme contre la France, par année et par issue</caption>
      <thead><tr><th>Année</th><th class="nombre">Arrêts</th>
        <th class="nombre serie-principale"><span class="pastille-serie" aria-hidden="true" />Au moins une violation</th>
        <th class="nombre serie-secondaire"><span class="pastille-serie" aria-hidden="true" />Aucune violation</th>
        <th class="nombre">Règlement amiable ou radiation</th><th class="nombre">Autres arrêts</th>
        <th>Source</th><th>Fiches lues</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a.annee">
          <td>{{ a.annee }}<span v-if="a.en_cours" class="source"> (en cours)</span></td>
          <td class="nombre"><LienNombre :n="a.total" :to="cible(a, { annee: String(a.annee) })" :quoi="quoiDe(a)" /></td>
          <td class="nombre"><LienNombre :n="a.violation" :to="cible(a, { annee: String(a.annee), classe: 'violation' })" :quoi="quoiDe(a)" /></td>
          <td class="nombre"><LienNombre :n="a.non_violation" :to="cible(a, { annee: String(a.annee), classe: 'non_violation' })" :quoi="quoiDe(a)" /></td>
          <td class="nombre">{{ a.reglement_radiation }}</td>
          <td class="nombre">{{ a.autres_arrets }}</td>
          <td><a v-if="a.url_tableau" :href="a.url_tableau" rel="external">tableau</a><template v-else>nos fiches</template></td>
          <td class="source">{{ nonLue(a) ? `arrêts pas encore lus${a.listes !== null ? ` (${lecture(a)})` : ''}` : lecture(a) }}</td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total {{ premiere }}-{{ derniere?.annee }}</th>
        <td class="nombre">{{ somme(cour, 'total') }}</td><td class="nombre">{{ somme(cour, 'violation') }}</td>
        <td class="nombre">{{ somme(cour, 'non_violation') }}</td><td class="nombre">{{ somme(cour, 'reglement_radiation') }}</td>
        <td class="nombre">{{ somme(cour, 'autres_arrets') }}</td><td /><td /></tr></tfoot>
    </TableauDefilant>
    <p class="source">«&nbsp;Fiches lues&nbsp;»&nbsp;: les arrêts sont lus un à un dans HUDOC, la base de la Cour,
      quelques dizaines par nuit, de l’année en cours vers {{ annees[0]?.annee }}. Tant qu’une année n’est pas complète, la
      liste plus bas n’en montre qu’une partie&nbsp;: les nombres de cette année, ceux de la Cour, mènent alors à son
      tableau annuel.</p>

    <h2 id="articles">Arrêts de violation, par article</h2>
    <p class="texte">Un arrêt compte une fois pour chaque article violé&nbsp;: les lignes ne s’additionnent pas. La Cour
      détaille les articles 2, 3 et 6 selon la nature de la violation.</p>
    <TableauDefilant id="articles-donnees" libelle="Arrêts de violation par article">
      <caption>Arrêts constatant au moins une violation de l’article, tableaux annuels de la Cour</caption>
      <thead><tr><th>Article de la Convention</th><th class="nombre">{{ derniere?.annee }}</th><th class="nombre">{{ premiere }}-{{ derniere?.annee }}</th></tr></thead>
      <tbody>
        <tr v-for="c in articles" :key="c.colonne">
          <td>{{ c.libelle }}</td><td class="nombre">{{ c.dernier }}</td><td class="nombre">{{ c.total }}</td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2 id="arrets">Chaque arrêt</h2>
    <p>Du plus récent au plus ancien. Le nom de l’affaire mène à l’arrêt dans HUDOC, la base de données de la Cour, et
      l’état de l’exécution à sa fiche dans HUDOC-EXEC, la base du Conseil de l’Europe.</p>
    <details class="filtre-article">
      <summary>Filtrer par article violé</summary>
      <ul><li v-for="[code, x] in articlesFiches" :key="code"><NuxtLink :to="vers({ ...filtres, article: code })">{{ x.libelle }}</NuxtLink> ({{ x.n }})</li></ul>
    </details>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} {{ pl(liste.length, 'arrêt') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <p v-if="anneeFiltree && lecture(anneeFiltree) !== 'complète'" class="avis">Les fiches de {{ anneeFiltree.annee }} ne
      sont pas encore toutes lues ({{ lecture(anneeFiltree) }})&nbsp;: la Cour compte {{ anneeFiltree.total }}
      {{ pl(anneeFiltree.total, 'arrêt') }} cette année-là<template v-if="anneeFiltree.url_tableau">
        (<a :href="anneeFiltree.url_tableau" rel="external">tableau de la Cour</a>)</template>.</p>
    <TableauDefilant libelle="Arrêts contre la France">
      <caption>Arrêts de la Cour européenne des droits de l’homme contre la France, lus dans HUDOC</caption>
      <thead><tr><th>Date</th><th>Affaire</th><th>Ce que la Cour a jugé</th><th>Statut</th><th>Exécution</th></tr></thead>
      <tbody>
        <tr v-if="!liste.length"><td colspan="5">Aucun arrêt lu ne correspond à ces filtres.</td></tr>
        <tr v-for="a in liste" :key="a.itemid" :class="{ renvoye: a.statut === 'renvoyé' }">
          <td class="date">{{ dateCourte(a.date) }}</td>
          <td><a :href="a.url" rel="external">{{ a.titre }}</a><br>
            <span class="source">{{ pl(a.numeros_requete.length, 'requête') }} n°&nbsp;{{ a.numeros_requete.join(', ') }}&nbsp;; {{ FORMATIONS[a.formation] ?? a.formation }}<template v-if="a.date_introduction">&nbsp;; introduite le {{ dateCourte(a.date_introduction) }}</template></span></td>
          <td>
            <template v-if="a.articles_violes.length">Violation de l’{{ a.articles_violes.map(x => x.libelle).join(', de l’') }}<span v-if="a.violation_conditionnelle" class="source"> (violation conditionnelle&nbsp;: en cas de renvoi du requérant)</span></template>
            <template v-if="a.articles_violes.length && a.articles_non_violes.length"><br></template>
            <template v-if="a.articles_non_violes.length">Non-violation de l’{{ a.articles_non_violes.map(x => x.libelle).join(', de l’') }}</template>
            <template v-if="!a.articles_violes.length && !a.articles_non_violes.length"><span class="source">{{ CLASSES[classeDe(a)] }}</span></template>
          </td>
          <td>{{ statut(a) }}<template v-if="a.grande_chambre"><br><a :href="a.grande_chambre" rel="external">arrêt de Grande Chambre</a></template></td>
          <td><template v-if="a.execution"><a :href="a.execution.url" rel="external">{{ execution(a.execution) }}</a>
            <span v-if="a.execution.date_definitive" class="source"><br>définitif le {{ dateCourte(a.execution.date_definitive) }}</span></template>
            <span v-else class="source">{{ a.categorie === 'violation' ? 'pas encore de fiche d’exécution lue' : '—' }}</span></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2 id="methode">Comment ces chiffres sont établis</h2>
    <div class="texte">
      <p><strong>Unité&nbsp;: l’arrêt</strong> rendu contre la France, quelle que soit la formation (comité, chambre,
        Grande Chambre). Les décisions d’irrecevabilité ne sont pas des arrêts et ne sont pas comptées. Un arrêt publié en
        français et en anglais compte une fois.</p>
      <p><strong>Arrêt de violation</strong>&nbsp;: arrêt qui constate au moins une violation, même s’il en écarte
        d’autres. Une violation «&nbsp;conditionnelle&nbsp;» (il y aurait violation si le requérant était renvoyé dans un
        autre pays) compte comme une violation, comme dans les tableaux de la Cour.</p>
      <p><strong>Année</strong>&nbsp;: celle de la date de l’arrêt, pas celle où il devient définitif. Un arrêt de chambre
        devient définitif trois mois après, sauf renvoi devant la Grande Chambre&nbsp;; il est marqué «&nbsp;non
        définitif&nbsp;» d’ici là. Un arrêt renvoyé reste dans la liste, marqué comme tel, mais sort des comptes&nbsp;:
        c’est l’arrêt de la Grande Chambre qui compte, à sa propre date.</p>
      <p><strong>Sources</strong>&nbsp;: jusqu’à l’année du dernier tableau publié, les tableaux annuels de la Cour
        «&nbsp;Violations par article et par État&nbsp;», ligne France (lien sur chaque ligne du tableau par année)&nbsp;;
        ils font foi. Chaque arrêt est lu dans sa fiche HUDOC (formation, articles, conclusion), et l’exécution des arrêts
        dans HUDOC-EXEC, telle que le Conseil de l’Europe la publie&nbsp;: le site n’y ajoute aucune appréciation. Les
        années où les deux sources se recoupent (2024 et 2025) concordent.</p>
      <p><strong>France seule</strong>&nbsp;: pas de comparaison ni de classement avec d’autres États, qui dépendraient du
        nombre de requêtes, de la population et des recours internes de chacun.</p>
    </div>

    <CommentLire>
      <li>La série compte des arrêts, pas des violations ni des personnes&nbsp;: un arrêt peut concerner de nombreux
        requérants.</li>
      <li>Elle dépend des requêtes déposées et du filtre de recevabilité de la Cour&nbsp;: une baisse peut venir de moins
        de requêtes, pas de moins d’atteintes.</li>
      <li>Les effectifs sont petits&nbsp;: les nombres sont donnés bruts, sans pourcentage d’évolution.</li>
      <li>Le juge est extérieur à la France&nbsp;: il applique la Convention européenne des droits de l’homme, pas la
        Constitution.</li>
    </CommentLire>
    <p class="source">Données&nbsp;: © ECHR-CEDH, base HUDOC et tableaux statistiques de la Cour&nbsp;; HUDOC-EXEC, Conseil
      de l’Europe. Réutilisation non commerciale, avec un lien vers chaque arrêt.</p>
  </div>
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.filtre-article { margin: .6rem 0; }
.filtre-article ul { columns: 2 16rem; margin: .4rem 0; }
.avis { border-left: 3px solid var(--alerte); background: var(--fond-alerte); padding: .4rem .8rem; max-width: 50rem; }
.date { white-space: nowrap; }
.texte { max-width: 50rem; }
.renvoye { color: var(--encre-douce); }
</style>
