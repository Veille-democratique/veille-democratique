<script setup lang="ts">
// G4 (code de travail DS) : dissolutions administratives d'associations et de groupements de fait, depuis 2000
// (phase D du plan du 29/11/2026 ; docs/synthese/sources.md, fiche 1 ; réponses du porteur du 29/11/2026 : unité
// = le groupement, depuis 2000, recours dès la première version, supporters à part, rubrique Gouvernement).
// Le site ne classe pas les groupements par orientation et ne juge pas les motifs : il montre le décret, le nom
// écrit dans le décret, et l'issue des recours telle que publiée par le Conseil d'État.
import { guillemets } from '#shared/utils/typographie'

interface Groupement { nom: string; nature: string }
interface Recours { numero: string; url: string; date: string; refere: boolean; formation: string; solution: string; rattachement: string; ecli: string }
interface Decret {
  cid: string; date: string; date_publication: string | null; nor: string; titre: string; url: string
  fondement: string; alineas: string[]; noms_lus: boolean; groupements: Groupement[]; recours: Recours[]
}

// Lignes utiles seulement (avertissement NUXT_E8006 : 69 Ko embarqués sinon) : valeurs non nulles, lignes
// incomplètes, et la ligne « groupements » de chaque année (liste complète des années, zéros compris) ;
// une valeur absente se lit 0 (nombre())
const { data: ds, error: e1 } = await useIndicateur('DS', 'annee',
  v => v.ventilation === 'groupements' || !!v.incomplet || Number(v.valeur) !== 0, 'page')
const { data: decrets, error: e2 } = await useFetch<Decret[]>('/api/dissolutions', { key: 'dissolutions' })
exigerDonnees(e1, e2)

const annees = computed(() => [...new Set((ds.value?.valeurs ?? []).map(v => v.periode))].sort())
const n = (a: string, v: string) => nombre(ds.value, a, v) ?? 0
const incomplete = (a: string, v = 'groupements') => !!ds.value?.valeurs.find(x => x.periode === a && x.ventilation === v)?.incomplet
const somme = (v: string) => annees.value.reduce((t, a) => t + n(a, v), 0)
// Total du tableau des recours : années depuis 2021 seulement (données ouvertes du Conseil d'État)
const sommeRecours = (v: string) => anneesRecours.value.reduce((t, a) => t + n(a, v), 0)
const ANNEE_EN_COURS = aujourdhuiParis().slice(0, 4)
// Recours : décrets depuis 2021 (données ouvertes du Conseil d'État depuis le 30/09/2021 ; indicateurs/dissolutions.py)
const anneesRecours = computed(() => annees.value.filter(a => a >= '2021'))
// Nature non lue : décrets anciens dont les articles ne nomment pas les groupements (un groupement compté par décret)
const nonLue = (a: string) => n(a, 'groupements') - n(a, 'groupements/association') - n(a, 'groupements/groupement de fait')
const SERIES = computed(() => [
  { nom: 'Associations', valeurs: annees.value.map(a => n(a, 'groupements/association')), couleur: 'principale' as const },
  { nom: 'Groupements de fait', valeurs: annees.value.map(a => n(a, 'groupements/groupement de fait')), couleur: 'secondaire' as const },
  { nom: 'Nature non lue (décrets anciens)', valeurs: annees.value.map(nonLue), couleur: 'autre' as const },
])
const principaux = computed(() => (decrets.value ?? []).filter(d => d.fondement !== 'sport'))
const supporters = computed(() => (decrets.value ?? []).filter(d => d.fondement === 'sport'))
// Dernière année complète et ses deux voisines pour la réponse en tête : faits, sans qualificatif
const derniere = computed(() => annees.value.filter(a => !incomplete(a)).at(-1) ?? '')
const NATURES: Record<string, string> = { association: 'association', 'groupement de fait': 'groupement de fait' }
const FONDEMENTS: Record<string, string> = {
  csi: 'code de la sécurité intérieure, article L. 212-1', loi_1936: 'loi du 10 janvier 1936', sport: 'code du sport, article L. 332-18',
}
const issue = (r: Recours) => `${r.refere ? 'Référé' : 'Au fond'}, ${dateCourte(r.date)} : ${r.solution || 'solution non renseignée'}`
const nomGroupement = (g: Groupement) => g.nom ? guillemets(`« ${g.nom} »`) : 'nom non lu dans le décret'

// ---------- Filtres de la liste des décrets (demande du porteur du 29/11/2026) ----------
// Dans l'adresse, comme les pages des extraits : clic sur une barre (année et nature) ou sur un nombre des
// tableaux ; étiquettes retirables juste avant la liste. Mêmes règles que le calcul (indicateurs/dissolutions.py)
// pour que la liste filtrée compte ce que montre le nombre cliqué.
type Nature = 'association' | 'groupement de fait' | 'non lue'
type Issue = 'attaque' | 'suspendu' | 'annule' | 'confirme'
// Motifs : alinéas de l'article L. 212-1 du code de la sécurité intérieure, tels que les décrets les citent
// (texte relevé dans les décrets de la série le 29/11/2026 ; le 4° n'est invoqué par aucun d'eux)
const ALINEAS = [
  { n: '1', court: 'Manifestations armées, agissements violents', texte: "Qui provoquent à des manifestations armées ou à des agissements violents à l'encontre des personnes ou des biens" },
  { n: '2', court: 'Groupe de combat, milice privée', texte: "qui présentent, par leur forme et leur organisation militaires, le caractère de groupes de combat ou de milices privées" },
  { n: '3', court: 'Intégrité du territoire, forme républicaine', texte: "dont l'objet ou l'action tend à porter atteinte à l'intégrité du territoire national ou à attenter par la force à la forme républicaine du Gouvernement" },
  { n: '4', court: '', texte: '' },
  { n: '5', court: 'Collaboration avec l’ennemi', texte: "qui ont pour but soit de rassembler des individus ayant fait l'objet de condamnation du chef de collaboration avec l'ennemi, soit d'exalter cette collaboration" },
  { n: '6', court: 'Discrimination, haine, violence', texte: "qui, soit provoquent à la discrimination, à la haine ou à la violence envers une personne ou un groupe de personnes à raison de leur origine ou de leur appartenance ou de leur non-appartenance à une ethnie, une nation, une race ou une religion déterminée, soit propagent des idées ou théories tendant à justifier ou encourager cette discrimination, cette haine ou cette violence" },
  { n: '7', court: 'Terrorisme', texte: "qui se livrent, sur le territoire français ou à partir de ce territoire, à des agissements en vue de provoquer des actes de terrorisme en France ou à l'étranger" },
] as const
// Colonnes : alinéas invoqués au moins une fois ; années depuis la première invocation lue (code de 2012)
const alineasCites = computed(() => ALINEAS.filter(a => somme(`decrets/alinea_${a.n}`) > 0))
const anneesMotifs = computed(() => annees.value.filter(a => a >= '2012'))
const motifs = (d: Decret) => d.alineas.length ? d.alineas.map(a => `${a}°`).join(', ') : (d.fondement === 'loi_1936' ? 'loi de 1936 (non découpée en alinéas)' : '—')
interface Filtres { annee?: string; depuis?: string; nature?: Nature; recours?: Issue; alinea?: string }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: q('annee'),
  depuis: q('depuis'),
  nature: (['association', 'groupement de fait', 'non lue'] as const).find(x => x === q('nature')),
  recours: (['attaque', 'suspendu', 'annule', 'confirme'] as const).find(x => x === q('recours')),
  alinea: ALINEAS.find(a => a.n === q('alinea'))?.n,
}))
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#decrets' })
const avec = (f: Filtres) => vers({ ...f })
const NOMS_NATURE: Record<Nature, string> = { association: 'associations', 'groupement de fait': 'groupements de fait', 'non lue': 'nature non lue' }
const NOMS_ISSUE: Record<Issue, string> = { attaque: 'attaqués', suspendu: 'suspendus en référé', annule: 'annulés au fond', confirme: 'confirmés au fond' }
const actifs = computed(() => {
  const f = filtres.value
  const res: { nom: string; sans: Filtres }[] = []
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.depuis) res.push({ nom: `depuis ${f.depuis}`, sans: { ...f, depuis: undefined } })
  if (f.nature) res.push({ nom: NOMS_NATURE[f.nature], sans: { ...f, nature: undefined } })
  if (f.recours) res.push({ nom: `décrets ${NOMS_ISSUE[f.recours]}`, sans: { ...f, recours: undefined } })
  if (f.alinea) res.push({ nom: `motif ${f.alinea}°`, sans: { ...f, alinea: undefined } })
  return res
})
const issues = (d: Decret) => {
  const s = new Set<Issue>()
  for (const r of d.recours.filter(r => r.rattachement !== 'ambigu')) {
    s.add('attaque')
    if (r.solution.toLowerCase().startsWith('satisfaction')) s.add(r.refere ? 'suspendu' : 'annule')
    else if (r.solution && !r.refere) s.add('confirme')
  }
  return s
}
const natureDe = (g: Groupement): Nature => (g.nature || 'non lue') as Nature
const filtres_ok = (d: Decret) => {
  const f = filtres.value
  return (!f.annee || d.date.startsWith(f.annee)) && (!f.depuis || d.date >= f.depuis)
    && (!f.nature || d.groupements.some(g => natureDe(g) === f.nature))
    && (!f.recours || issues(d).has(f.recours))
    && (!f.alinea || d.alineas.includes(f.alinea))
}
const listes = computed(() => principaux.value.filter(filtres_ok))
const groupementsListes = computed(() => listes.value.reduce((t, d) => t + d.groupements.filter(g => !filtres.value.nature || natureDe(g) === filtres.value.nature).length, 0))
// Clic sur une barre : le graphique émet l'année (choisir) puis la série (choisirSerie)
const NATURE_DE_SERIE: Record<string, Nature> = { Associations: 'association', 'Groupements de fait': 'groupement de fait', 'Nature non lue (décrets anciens)': 'non lue' }
let anneeCliquee: string | undefined
function choisirAnnee(a: string) { anneeCliquee = a }
function choisirSerie(s: string) { navigateTo(vers({ annee: anneeCliquee, nature: NATURE_DE_SERIE[s] })) }

useDataset({ nom: () => "Dissolutions d'associations et de groupements de fait", description: () => "Associations et groupements de fait dissous par décret depuis 2000, par année du décret, avec les décisions du Conseil d'État sur ces décrets.", csv: '/api/export/indicateurs/DS.csv', methode: () => ds.value?.definition.texte_methode })
useSeoMeta({ title: "Dissolutions d'associations et de groupements", description: "Associations et groupements de fait dissous par décret depuis 2000, lus au Journal officiel, et issue des recours devant le Conseil d'État : nombre par année et liste de chaque décret." })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane page="Dissolutions d'associations et de groupements" />
    <h1>Dissolutions d'associations et de groupements</h1>
    <ReponseIndicateur :date="ds?.date_calcul">
      Depuis 2000, <strong>{{ somme('groupements') }}</strong> associations et groupements de fait ont été dissous par
      décret, en <strong>{{ somme('decrets') }}</strong> décrets<template v-if="derniere">, dont
        <strong>{{ n(derniere, 'groupements') }}</strong> en {{ derniere }}</template>.
      Les dissolutions d'associations de supporters sont comptées à part.
    </ReponseIndicateur>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 class="titre-graphique">Groupements dissous, par année du décret</h2>
    <p class="invite">Cliquez sur une barre pour voir ses décrets.</p>
    <GraphiqueBarres titre="Associations et groupements de fait dissous par décret, par année du décret, depuis 2000"
      :categories="annees" :series="SERIES" cliquable @choisir="choisirAnnee" @choisir-serie="choisirSerie" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-dissolutions" />
    <p class="source">L'année {{ ANNEE_EN_COURS }} est en cours. Un décret peut dissoudre plusieurs groupements (sept en avril 2019). Avant 2012, les décrets ne
      nomment pas les groupements dans leurs articles&nbsp;: chacun compte pour un, de nature non lue.</p>

    <MesureIndicateur code="G4" />

    <TableauDefilant id="donnees" libelle="Dissolutions par année">
      <caption>Associations et groupements de fait dissous par décret, par année du décret</caption>
      <thead><tr><th>Année</th><th class="nombre">Groupements dissous</th><th class="nombre">dont associations</th>
        <th class="nombre">dont groupements de fait</th><th class="nombre">Décrets</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a">
          <td>{{ a }}<span v-if="incomplete(a)" class="source"> (en cours)</span></td>
          <td class="nombre"><strong><LienNombre :n="n(a, 'groupements')" :to="avec({ annee: a })" quoi="filtrer les décrets" /></strong></td>
          <td class="nombre"><LienNombre :n="n(a, 'groupements/association')" :to="avec({ annee: a, nature: 'association' })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'groupements/groupement de fait')" :to="avec({ annee: a, nature: 'groupement de fait' })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets')" :to="avec({ annee: a })" quoi="filtrer les décrets" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2000</th><td class="nombre"><LienNombre :n="somme('groupements')" :to="avec({})" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="somme('groupements/association')" :to="avec({ nature: 'association' })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="somme('groupements/groupement de fait')" :to="avec({ nature: 'groupement de fait' })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="somme('decrets')" :to="avec({})" quoi="filtrer les décrets" /></td></tr></tfoot>
    </TableauDefilant>

    <h2 id="motifs">Motifs invoqués</h2>
    <p>Chaque décret dit sur quels alinéas de l'article L. 212-1 du code de la sécurité intérieure il s'appuie&nbsp;:
      dans ses visas, dans sa citation de l'article, ou en concluant «&nbsp;sur le fondement des…&nbsp;». Un décret
      invoque souvent plusieurs alinéas&nbsp;: les colonnes ne s'additionnent pas. Avant 2012, les décrets visent la loi de
      1936, qui n'est pas découpée de la même façon.</p>
    <TableauDefilant id="motifs-donnees" libelle="Motifs invoqués par année">
      <caption>Décrets de dissolution par alinéa de l'article L. 212-1 invoqué, par année du décret</caption>
      <thead><tr><th>Année</th><th class="nombre">Décrets</th>
        <th v-for="a in alineasCites" :key="a.n" class="nombre" :title="a.court">{{ a.n }}°<br><span class="source">{{ a.court }}</span></th></tr></thead>
      <tbody>
        <tr v-for="a in anneesMotifs" :key="a">
          <td>{{ a }}<span v-if="incomplete(a)" class="source"> (en cours)</span></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets')" :to="avec({ annee: a })" quoi="filtrer les décrets" /></td>
          <td v-for="x in alineasCites" :key="x.n" class="nombre"><LienNombre :n="n(a, `decrets/alinea_${x.n}`)" :to="avec({ annee: a, alinea: x.n })" quoi="filtrer les décrets" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2012</th>
        <td class="nombre"><LienNombre :n="anneesMotifs.reduce((t, a) => t + n(a, 'decrets'), 0)" :to="avec({ depuis: '2012' })" quoi="filtrer les décrets" /></td>
        <td v-for="x in alineasCites" :key="x.n" class="nombre"><LienNombre :n="somme(`decrets/alinea_${x.n}`)" :to="avec({ alinea: x.n })" quoi="filtrer les décrets" /></td></tr></tfoot>
    </TableauDefilant>
    <details class="alineas">
      <summary>Texte des alinéas, tel que les décrets le citent</summary>
      <dl>
        <template v-for="a in alineasCites" :key="a.n"><dt>{{ a.n }}°</dt><dd>« {{ a.texte }} »</dd></template>
      </dl>
      <p class="source">Les associations et groupements de fait « qui » répondent à l'un de ces alinéas « sont dissous, par
        décret en conseil des ministres » (article L. 212-1). La loi du 24 août 2021 a modifié l'article&nbsp;; le texte
        ci-dessus est celui que citent les décrets récents. Le 4° n'est invoqué par aucun décret de la série.</p>
    </details>

    <h2 id="recours">Recours devant le Conseil d'État</h2>
    <p>Les décisions du Conseil d'État sont publiées en données ouvertes depuis le
      30 septembre 2021&nbsp;: les recours ne sont donc comptés que pour les décrets depuis 2021, et 2021 est
      incomplète. Un décret compte comme suspendu si le juge des référés a fait droit à la demande, comme annulé si
      une décision au fond l'a fait en tout ou partie, comme confirmé si une décision au fond a rejeté la requête.
      Un même décret peut avoir été suspendu, puis confirmé ou annulé.</p>
    <TableauDefilant id="recours-donnees" libelle="Recours par année du décret">
      <caption>Décrets de dissolution attaqués devant le Conseil d'État, et issue, par année du décret</caption>
      <thead><tr><th>Année du décret</th><th class="nombre">Décrets</th><th class="nombre">Attaqués</th>
        <th class="nombre">Suspendus en référé</th><th class="nombre">Annulés au fond</th><th class="nombre">Confirmés au fond</th></tr></thead>
      <tbody>
        <tr v-for="a in anneesRecours" :key="a">
          <td>{{ a }}<span v-if="incomplete(a, 'decrets_attaques')" class="source"> ({{ a === ANNEE_EN_COURS ? 'en cours' : 'incomplète' }})</span></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets')" :to="avec({ annee: a })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets_attaques')" :to="avec({ annee: a, recours: 'attaque' })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets_suspendus')" :to="avec({ annee: a, recours: 'suspendu' })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets_annules')" :to="avec({ annee: a, recours: 'annule' })" quoi="filtrer les décrets" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'decrets_confirmes')" :to="avec({ annee: a, recours: 'confirme' })" quoi="filtrer les décrets" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis {{ anneesRecours[0] }}</th>
        <td class="nombre"><LienNombre :n="sommeRecours('decrets')" :to="avec({ annee: undefined, depuis: anneesRecours[0] })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="sommeRecours('decrets_attaques')" :to="avec({ recours: 'attaque' })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="sommeRecours('decrets_suspendus')" :to="avec({ recours: 'suspendu' })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="sommeRecours('decrets_annules')" :to="avec({ recours: 'annule' })" quoi="filtrer les décrets" /></td>
        <td class="nombre"><LienNombre :n="sommeRecours('decrets_confirmes')" :to="avec({ recours: 'confirme' })" quoi="filtrer les décrets" /></td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Un recours encore en cours n'apparaît qu'à sa décision. La solution est celle que publie la
      juridiction («&nbsp;Rejet&nbsp;», «&nbsp;Satisfaction totale&nbsp;»…)&nbsp;; elle n'est jamais déduite du texte.</p>

    <h2 id="decrets">Chaque décret</h2>
    <p>Du plus récent au plus ancien. Le nom est celui qu'écrit le décret&nbsp;; la date mène au texte publié au
      Journal officiel, et chaque décision du Conseil d'État à son texte sur Légifrance.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ listes.length }} {{ pl(listes.length, 'décret') }}, {{ groupementsListes }} {{ pl(groupementsListes, 'groupement dissous', 'groupements dissous') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <TableauDefilant libelle="Décrets de dissolution">
      <caption>Décrets de dissolution d'associations et de groupements de fait depuis 2000</caption>
      <thead><tr><th>Date du décret</th><th>Groupements dissous</th><th>Fondement et motifs</th><th>Recours devant le Conseil d'État</th></tr></thead>
      <tbody>
        <tr v-if="!listes.length"><td colspan="4">Aucun décret ne correspond à ces filtres.</td></tr>
        <tr v-for="d in listes" :key="d.cid">
          <td><a :href="d.url" rel="external">{{ dateCourte(d.date) }}</a></td>
          <td><span v-for="(g, i) in d.groupements" :key="i" class="groupement">{{ nomGroupement(g) }}<span v-if="g.nature" class="source"> ({{ NATURES[g.nature] }})</span></span></td>
          <td class="source">{{ FONDEMENTS[d.fondement] }}<template v-if="d.alineas.length"><br>motifs&nbsp;: <span class="motifs">{{ motifs(d) }}</span></template></td>
          <td><span v-for="r in d.recours" :key="r.numero + r.date" class="groupement"><a v-if="r.url" :href="r.url" rel="external" :title="`Décision n° ${r.numero} sur Légifrance`">{{ issue(r) }}</a><template v-else>{{ issue(r) }}</template> <span class="source">(n°&nbsp;{{ r.numero }})</span></span>
            <span v-if="!d.recours.length" class="source">aucune décision publiée{{ d.date < '2021-10-01' ? ' (données ouvertes depuis le 30/09/2021)' : '' }}</span></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2 id="supporters">À part&nbsp;: associations de supporters</h2>
    <p>Les associations de supporters peuvent être dissoutes sur le fondement du code du sport (article L. 332-18),
      pour des violences liées à des matchs. Elles forment une série à part, jamais additionnée à la précédente.</p>
    <TableauDefilant libelle="Dissolutions d'associations de supporters">
      <caption>Dissolutions d'associations et de groupements de supporters (code du sport) depuis 2000</caption>
      <thead><tr><th>Date du décret</th><th>Groupements dissous</th></tr></thead>
      <tbody>
        <tr v-for="d in supporters" :key="d.cid">
          <td><a :href="d.url" rel="external">{{ dateCourte(d.date) }}</a></td>
          <td><span v-for="(g, i) in d.groupements" :key="i" class="groupement">{{ nomGroupement(g) }}</span></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <CommentLire>
      <li>Le nombre de dissolutions dit combien de groupements le Gouvernement a dissous, pas s'ils devaient l'être.
        Le site ne classe pas les groupements selon leur orientation et ne juge pas les motifs&nbsp;; le décret, lié
        à chaque ligne, les expose.</li>
      <li>La loi du 24 août 2021 a ajouté des motifs de dissolution&nbsp;: c'est un changement de règle, à garder en tête
        en comparant les années avant et après.</li>
      <li>Les recours ne couvrent que les décrets depuis 2021&nbsp;: avant, les décisions du Conseil d'État ne sont pas
        en données ouvertes.</li>
      <li>Le compte repose sur les décrets dont les visas citent la loi&nbsp;: avant 2000, ces visas manquent souvent au
        Journal officiel, et la série commence donc en 2000.</li>
    </CommentLire>

    <PiedIndicateur :indicateur="ds" donnees="Journal officiel (fonds JORF de la DILA) et décisions du Conseil d'État (données ouvertes de la justice administrative), Licence ouverte 2.0" csv="/api/export/indicateurs/DS.csv" />
    <p class="source">Liste des décrets, une ligne par groupement&nbsp;: <a href="/api/export/dissolutions.csv">télécharger (CSV)</a>.</p>
  </div>
</template>

<style scoped>
.groupement { display: block; }
.motifs { color: var(--encre); white-space: nowrap; }
.alineas { margin: .6rem 0 1rem; max-width: 50rem; }
.alineas dt { font-weight: 600; margin-top: .4rem; }
.alineas dd { margin: 0; }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
