<script setup lang="ts">
// C7 : nominations au Conseil constitutionnel depuis 1959 (étude du 05/12/2026,
// docs/synthese/etude-nominations-conseil.md ; réponses du porteur : tous les membres depuis 1959, parcours tel que
// le Conseil l'écrit, seulement le nom de la personne qui exerçait l'autorité, votes des commissions depuis 2010
// avec le seuil des trois cinquièmes, page à part). Une liste datée, pas un taux : le site ne juge ni les
// parcours ni les votes.
interface VoteCommission {
  chambre: 'an' | 'senat'; votants: number | null; blancs_nuls: number | null; exprimes: number | null
  pour: number | null; contre: number | null; url_source: string; remarque: string
}
interface NominationVotes {
  nom: string; autorite: string; date: string; commissions: VoteCommission[]
  exprimes: number | null; pour: number | null; contre: number | null; seuil: number | null; url_nomination: string
}
interface Nomination {
  nom: string; qualite: 'nomme' | 'de_droit'; autorite: string; titulaire: string; date_nomination: string | null
  date_debut: string | null; date_fin: string | null; texte_fonction: string; texte_nomination: string
  observation: string; url_source: string; rubriques: number; votes: NominationVotes[]
}

const { data: nominations, error: e1 } = await useFetch<Nomination[]>('/api/conseil/nominations', { key: 'conseil-nominations' })
const { data: votes, error: e2 } = await useFetch<NominationVotes[]>('/api/conseil/nominations/votes', { key: 'conseil-nominations-votes' })
exigerDonnees(e1, e2)

// Autorités, dans l'ordre de l'article 56 de la Constitution ; « de droit » : anciens Présidents de la République
const AUTORITES = [
  { cle: 'pr', autorite: 'Président de la République', nom: 'Président de la République' },
  { cle: 'senat', autorite: 'Président du Sénat', nom: 'président du Sénat' },
  { cle: 'an', autorite: "Président de l'Assemblée nationale", nom: "président de l'Assemblée nationale" },
] as const
type Cle = typeof AUTORITES[number]['cle'] | 'droit'
const cleDe = (n: Nomination): Cle => n.qualite === 'de_droit' ? 'droit' : (AUTORITES.find(a => a.autorite === n.autorite)?.cle ?? 'pr')
const nommes = computed(() => (nominations.value ?? []).filter(n => n.qualite === 'nomme'))
const deDroit = computed(() => (nominations.value ?? []).filter(n => n.qualite === 'de_droit'))
const compte = (c: Cle) => (nominations.value ?? []).filter(n => cleDe(n) === c).length
const CHAMBRES = { an: 'Assemblée nationale', senat: 'Sénat' } as const

// Votes : nominations soumises à un vote (depuis le 31 août 2010), du plus récent au plus ancien
const votees = computed(() => (votes.value ?? []).filter(v => v.seuil !== null))
const sansVote = computed(() => (votes.value ?? []).filter(v => v.seuil === null))
const ecart = (v: NominationVotes) => v.seuil! - v.contre!
const plusPetitEcart = computed(() => votees.value.reduce<NominationVotes | null>((m, v) => (!m || ecart(v) < ecart(m) ? v : m), null))
const empechees = computed(() => votees.value.filter(v => v.contre! >= v.seuil!).length)
// Une ligne par commission, plus l'addition quand il y en a deux (nominations du Président de la République)
const deux = (v: NominationVotes) => v.commissions.length === 2
const lignes = (v: NominationVotes) => (deux(v) ? 3 : 1)
const blancs = (v: NominationVotes) => v.commissions.reduce((t, c) => t + (c.blancs_nuls ?? 0), 0)

// ---------- Filtres de la liste (modèle des dissolutions : clic sur un nombre, étiquettes retirables) ----------
interface Filtres { autorite?: Cle; vote?: '1' }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  autorite: (['pr', 'senat', 'an', 'droit'] as const).find(x => x === q('autorite')),
  vote: q('vote') === '1' ? '1' : undefined,
}))
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#membres' })
const NOMS_FILTRE: Record<Cle, string> = { pr: 'nommés par le Président de la République', senat: 'nommés par le président du Sénat', an: "nommés par le président de l'Assemblée nationale", droit: 'membres de droit' }
const actifs = computed(() => {
  const f = filtres.value
  const res: { nom: string; sans: Filtres }[] = []
  if (f.autorite) res.push({ nom: NOMS_FILTRE[f.autorite], sans: { ...f, autorite: undefined } })
  if (f.vote) res.push({ nom: 'avec un vote des commissions', sans: { ...f, vote: undefined } })
  return res
})
const liste = computed(() => [...(nominations.value ?? [])]
  .filter(n => (!filtres.value.autorite || cleDe(n) === filtres.value.autorite) && (!filtres.value.vote || n.votes.some(v => v.seuil !== null)))
  .sort((a, b) => (b.date_debut ?? '').localeCompare(a.date_debut ?? '')))
const avecVote = computed(() => (nominations.value ?? []).filter(n => n.votes.some(v => v.seuil !== null)).length)

const autoriteDe = (n: Nomination) => n.qualite === 'de_droit' ? 'membre de droit (ancien Président de la République)'
  : `${AUTORITES.find(a => a.autorite === n.autorite)?.nom ?? n.autorite}${n.titulaire ? ` (${n.titulaire})` : ''}`
const membre = (url: string) => new URL(url).pathname
const dateOuTiret = (d: string | null) => d ? dateCourte(d) : '—'

useSeoMeta({ title: 'Nominations au Conseil constitutionnel', description: "Membres du Conseil constitutionnel depuis 1959 : autorité qui les a nommés, personne qui l'exerçait, parcours publié par le Conseil, et votes des commissions des lois sur chaque nomination depuis 2010." })
</script>

<template>
  <div>
    <FilAriane page="Nominations au Conseil constitutionnel" />
    <h1>Nominations au Conseil constitutionnel</h1>
    <ReponseIndicateur>
      Depuis 1959, <strong>{{ nommes.length }}</strong> membres ont été nommés au Conseil constitutionnel&nbsp;:
      {{ compte('pr') }} par le Président de la République, {{ compte('senat') }} par le président du Sénat,
      {{ compte('an') }} par le président de l'Assemblée nationale. {{ deDroit.length }} anciens Présidents de la
      République en ont été membres de droit. Depuis août 2010, chaque nomination est soumise au vote des
      commissions des lois&nbsp;: <strong>{{ votees.length }}</strong> nominations ont été votées, et
      {{ empechees ? `${empechees} ont atteint` : 'aucune n’a atteint' }} le seuil des trois cinquièmes de votes
      contre qui l'aurait empêchée<template v-if="plusPetitEcart">&nbsp;; l'écart le plus faible est de
        {{ ecart(plusPetitEcart) }}&nbsp;voix ({{ plusPetitEcart.nom }}, {{ dateFr(plusPetitEcart.date) }})</template>.
    </ReponseIndicateur>
    <MesureIndicateur code="C7" />

    <h2 id="regle">La règle</h2>
    <p>Le Conseil compte neuf membres nommés pour neuf ans, renouvelés par tiers tous les trois ans&nbsp;: trois
      par le Président de la République, trois par le président du Sénat, trois par le président de l'Assemblée
      nationale (article&nbsp;56 de la Constitution). Les anciens Présidents de la République en sont membres de
      droit. Depuis la révision de 2008 et la loi organique du 23 juillet 2010, chaque nomination est précédée
      d'une audition et d'un vote à bulletin secret de la commission des lois de l'assemblée concernée, ou des deux
      commissions pour une nomination du Président de la République (article&nbsp;13, dernier alinéa). La
      nomination ne peut avoir lieu si les votes contre atteignent les trois cinquièmes des suffrages exprimés,
      additionnés dans les deux commissions s'il y en a deux.</p>

    <h2 id="votes">Votes des commissions des lois depuis 2010</h2>
    <GraphiqueSeuil titre="Votes contre chaque nomination et seuil des trois cinquièmes, depuis 2010"
      :etiquettes="votees.map(v => `${v.nom} (${v.date.slice(0, 4)})`)" :pour="votees.map(v => v.contre!)"
      :seuils="votees.map(v => v.seuil)" :adoptees="votees.map(v => v.contre! >= v.seuil!)"
      barres="Votes contre (nomination possible)" barres-atteint="Votes contre (seuil atteint)"
      seuil="Seuil des trois cinquièmes" description="Graphique des votes contre et du seuil des trois cinquièmes" />
    <ActionsGraphique tableau="#votes-donnees" methode="#regle" />
    <p class="source">Le seuil est calculé sur les suffrages exprimés&nbsp;: les bulletins blancs ou nuls n'en font pas partie.
      Chaque résultat est relevé dans le compte rendu de la commission, accessible par le lien de chaque ligne.</p>

    <TableauDefilant id="votes-donnees" class="large" libelle="Votes des commissions des lois">
      <caption>Votes des commissions des lois sur les nominations au Conseil constitutionnel, depuis 2010, du plus récent au plus ancien</caption>
      <thead><tr><th>Date du vote</th><th>Personne proposée</th><th>Commission</th><th class="nombre">Votants</th>
        <th class="nombre">Blancs ou nuls</th><th class="nombre">Pour</th><th class="nombre">Contre</th>
        <th class="nombre">Seuil</th><th class="nombre">Écart au seuil</th></tr></thead>
      <tbody>
        <template v-for="v in [...votees].reverse()" :key="v.nom + v.date">
          <tr v-for="(c, i) in v.commissions" :key="c.chambre">
            <td v-if="i === 0" :rowspan="lignes(v)" class="date">{{ dateCourte(v.date) }}</td>
            <td v-if="i === 0" :rowspan="lignes(v)">{{ v.nom }}<br><span class="source">{{ v.autorite }}</span></td>
            <td><a :href="c.url_source" rel="external">{{ CHAMBRES[c.chambre] }}</a><span v-if="c.remarque" class="source"><br>{{ typo(c.remarque) }}</span></td>
            <td class="nombre">{{ c.votants }}</td><td class="nombre">{{ c.blancs_nuls }}</td>
            <td class="nombre">{{ c.pour }}</td><td class="nombre">{{ c.contre }}</td>
            <template v-if="v.commissions.length === 1">
              <td class="nombre">{{ v.seuil }}</td><td class="nombre">{{ ecart(v) }}</td>
            </template>
            <template v-else><td class="nombre">—</td><td class="nombre">—</td></template>
          </tr>
          <tr v-if="deux(v)" class="addition">
            <td>Deux commissions</td>
            <td class="nombre">{{ v.commissions.reduce((t, c) => t + (c.votants ?? 0), 0) }}</td><td class="nombre">{{ blancs(v) }}</td>
            <td class="nombre">{{ v.pour }}</td><td class="nombre">{{ v.contre }}</td>
            <td class="nombre"><strong>{{ v.seuil }}</strong></td><td class="nombre"><strong>{{ ecart(v) }}</strong></td>
          </tr>
        </template>
      </tbody>
    </TableauDefilant>
    <p class="source">Écart au seuil&nbsp;: nombre de votes contre qui manquaient pour empêcher la nomination.
      En février 2010, {{ sansVote.map(v => v.nom).join(', ') }} ont été entendus sans vote&nbsp;: la loi
      d'application de l'article&nbsp;13 n'était pas encore définitive. Claire Bazy Malaurie a été entendue deux
      fois&nbsp;: en 2010 pour achever le mandat de Jean-Louis Pezant, en 2013 pour un mandat complet.</p>

    <h2 id="membres">Chaque membre depuis 1959</h2>
    <p>Du plus récent au plus ancien. La personne entre parenthèses est celle qui exerçait l'autorité de nomination
      à la date de la nomination. Le parcours est celui qu'écrit la fiche du membre sur le site du Conseil, avec ses
      rubriques&nbsp;; le nom mène à cette fiche.</p>
    <TableauDefilant libelle="Membres par autorité de nomination">
      <caption>Membres du Conseil constitutionnel depuis 1959, par autorité de nomination</caption>
      <thead><tr><th>Autorité</th><th class="nombre">Membres</th></tr></thead>
      <tbody>
        <tr v-for="a in AUTORITES" :key="a.cle"><td>{{ a.autorite }}</td>
          <td class="nombre"><LienNombre :n="compte(a.cle)" :to="vers({ ...filtres, autorite: a.cle })" quoi="filtrer la liste" /></td></tr>
        <tr><td>Membres de droit</td><td class="nombre"><LienNombre :n="compte('droit')" :to="vers({ ...filtres, autorite: 'droit' })" quoi="filtrer la liste" /></td></tr>
      </tbody>
      <tfoot><tr><th scope="row">Avec un vote des commissions</th>
        <td class="nombre"><LienNombre :n="avecVote" :to="vers({ ...filtres, vote: '1' })" quoi="filtrer la liste" /></td></tr></tfoot>
    </TableauDefilant>

    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} {{ pl(liste.length, 'membre') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <TableauDefilant class="large" libelle="Membres du Conseil constitutionnel depuis 1959">
      <caption>Membres du Conseil constitutionnel depuis 1959, du plus récent au plus ancien</caption>
      <thead><tr><th>Membre</th><th>Nomination</th><th>En fonction</th><th>Vote des commissions</th><th>Parcours</th></tr></thead>
      <tbody>
        <tr v-if="!liste.length"><td colspan="5">Aucun membre ne correspond à ces filtres.</td></tr>
        <tr v-for="n in liste" :key="n.url_source">
          <td><a :href="n.url_source" rel="external">{{ n.nom }}</a></td>
          <td>{{ dateOuTiret(n.date_nomination) }}<br><span class="source">{{ autoriteDe(n) }}</span></td>
          <td class="date">{{ dateOuTiret(n.date_debut) }} – {{ n.date_fin ? dateCourte(n.date_fin) : 'en fonction' }}
            <span v-if="n.observation" class="source"><br>{{ typo(n.observation) }}</span></td>
          <td><template v-for="v in n.votes" :key="v.date">
            <span v-if="v.seuil !== null" class="vote">{{ v.pour }} pour, {{ v.contre }} contre (seuil&nbsp;: {{ v.seuil }})<span class="source">, {{ dateCourte(v.date) }}</span></span>
            <span v-else class="vote source">audition sans vote, {{ dateCourte(v.date) }}</span>
          </template><span v-if="!n.votes.length" class="source">—</span></td>
          <td><ParcoursMembre :membre="membre(n.url_source)" :nom="n.nom" :rubriques="n.rubriques" /></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Sources&nbsp;: page <a href="https://www.conseil-constitutionnel.fr/les-membres-depuis-1959" rel="external">«&nbsp;Les membres depuis 1959&nbsp;»</a>
      et fiches des membres du Conseil constitutionnel, lues chaque nuit (fiches lues une fois)&nbsp;; comptes rendus des
      commissions des lois de l'Assemblée nationale et du Sénat, relevés le 5 décembre 2026. Le Conseil date du
      12 février 2013 les nominations de Nicole Belloubet et de Nicole Maestracci, votées le 20&nbsp;; les décisions
      publiées au Journal officiel sont datées des 20 au 22 février. Composition du Conseil à une date choisie&nbsp;:
      page <NuxtLink to="/composition#conseil">Composition</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.vote { display: block; }
.addition td { border-top: 1px solid var(--bordure); font-style: italic; }
</style>
