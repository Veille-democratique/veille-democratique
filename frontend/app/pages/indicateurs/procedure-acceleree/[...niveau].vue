<script setup lang="ts">
// G7 (code de travail PA) : part des lois promulguées dont le Gouvernement a engagé la procédure accélérée
// (article 45, alinéa 2, de la Constitution), par législature de promulgation, depuis la 15e (étude des autres
// procédures du 04/12/2026, docs/synthese/etude-autres-procedures.md ; réponses 1 et 2 du porteur : lois
// ordinaires et organiques ; traités, lois financières et constitutionnelles écartés et comptés à part).
// Barres et nombres cliquables qui filtrent la liste, étiquettes retirables au-dessus (modèle G4). Drill-down
// (demande du porteur du 04/12/2026, comme le 49.3) : /indicateurs/procedure-acceleree → /16 (années
// parlementaires) → /16/2022-2023 (liste de l'année) ; au premier niveau, ?detail=annees : toutes les années.
import { LEGISLATURES_PA, type Categorie } from '~/utils/procedureAcceleree'
import { LIBELLE_DESCENDRE, clesAnnees, enVueAnnees, libelleAnnee, sansVueAnnees, versVueAnnees } from '~/utils/annees'

definePageMeta({ validate: route => niveauValide(route.params.niveau, 2) })

interface LoiPA {
  numero: string | null; date: string; titre: string; url: string; nature: string; legislature: number
  annee_parlementaire: string; categorie: Categorie; date_procedure_acceleree: string | null; dossier_url: string
}

const route = useRoute()
const niveau = computed(() => (route.params.niveau as string[] | undefined)?.filter(Boolean) ?? [])
const legislature = computed(() => niveau.value[0])
const annee = computed(() => niveau.value[1])
const BASE = '/indicateurs/procedure-acceleree'

const { data: pa, error: e1 } = await useIndicateur('PA', 'legislature')
const { data: paAnnees, error: e3 } = await useIndicateur('PA', 'legislature_annee')
const { data: legislatures } = await useLegislatures()
const { data: lois, error: e2 } = await useFetch<LoiPA[]>('/api/procedure-acceleree', { key: 'procedure-acceleree' })
exigerDonnees(e1, e2, e3)
exigerNiveau(() => !annee.value || (lois.value ?? []).some(x => String(x.legislature) === legislature.value && x.annee_parlementaire === annee.value), lois)

const legs = LEGISLATURES_PA
const vueAnnees = computed(() => !legislature.value && enVueAnnees(route))
// Lignes du graphique et du tableau : législatures, années parlementaires de la législature choisie, ou toutes
const cles = computed(() => {
  const periodes = (paAnnees.value?.valeurs ?? []).map(v => v.periode)
  if (vueAnnees.value) return clesAnnees(periodes, legs)
  return legislature.value ? clesAnnees(periodes, [legislature.value]) : legs.map(String)
})
const nomCle = (c: string) => c.includes('/') ? libelleAnnee(c, cles.value) : `${c}e`
const ligne = (l: string, v: string) => (l.includes('/') ? paAnnees.value : pa.value)?.valeurs.find(x => x.periode === l && x.ventilation === v)
const n = (l: string, v: string) => ligne(l, v)?.numerateur ?? 0
const incomplete = (l: string) => !!ligne(l, 'lois')?.incomplet
const part = (l: string) => { const x = ligne(l, 'part_acceleree'); return x?.numerateur != null && x.denominateur ? pourcentage(x.numerateur, x.denominateur) : '—' }
const marge = (l: string) => {
  const x = ligne(l, 'part_acceleree')
  const f = (v: string | null | undefined) => `${(100 * Number(v)).toLocaleString('fr-FR', { maximumFractionDigits: 0 })}\u00a0%`
  return x?.borne_basse ? `${f(x.borne_basse)} à ${f(x.borne_haute)}` : '—'
}
const parts = computed(() => legs.map(l => `${part(l)} en ${l}e${incomplete(l) ? ' (en cours)' : ''}`).join(', '))
const somme = (v: string) => legs.reduce((t, l) => t + n(l, v), 0)
const SERIES = computed(() => [
  { nom: 'Procédure accélérée', valeurs: cles.value.map(l => n(l, 'acceleree')), couleur: 'principale' as const },
  { nom: 'Procédure ordinaire', valeurs: cles.value.map(l => n(l, 'lois') - n(l, 'acceleree')), couleur: 'secondaire' as const },
])
const categories = computed(() => cles.value.map(c => c.includes('/') ? nomCle(c) : libelleLegislature(Number(c), legislatures.value)))
const descendre = computed(() => legislature.value || vueAnnees.value ? undefined : versVueAnnees(route))
// Adresse d'une ligne du tableau (législature ou année), avec la catégorie choisie éventuelle
const chemin = (c: string) => `${BASE}/${c}`
const versLigne = (c: string, categorie?: Categorie) => ({ path: chemin(c), query: categorie ? { categorie } : {}, hash: '#lois' })
const titre = computed(() => annee.value
  ? `Procédure accélérée — ${annee.value} (${legislature.value}e législature)`
  : legislature.value ? `Procédure accélérée — ${legislature.value}e législature` : 'Lois adoptées en procédure accélérée')
const parNiveau = computed(() => vueAnnees.value ? 'par année parlementaire, toutes législatures'
  : legislature.value ? 'par année parlementaire' : 'par législature')
const parent = computed(() => annee.value ? `${BASE}/${legislature.value}` : legislature.value ? BASE
  : vueAnnees.value ? sansVueAnnees(route) : undefined)
const periodeCourante = computed(() => annee.value ? `${legislature.value}/${annee.value}` : legislature.value)

// ---------- filtres de la liste (barres et nombres cliquables, étiquettes retirables) ----------
const NOMS: Record<Categorie, string> = {
  acceleree: 'procédure accélérée', non_acceleree: 'procédure ordinaire', sans_dossier: 'procédure inconnue',
  ecartees_traites: 'traités (écartés)', ecartees_finances: 'lois financières (écartées)',
  ecartees_constitutionnelles: 'lois constitutionnelles (écartées)',
}
const categorie = computed(() => {
  const c = route.query.categorie
  return typeof c === 'string' && c in NOMS ? c as Categorie : undefined
})
const actifs = computed(() => {
  const q = categorie.value ? { categorie: categorie.value } : {}
  const res: { nom: string; vers: object }[] = []
  if (legislature.value) res.push({ nom: `${legislature.value}e législature`, vers: { path: BASE, query: q, hash: '#lois' } })
  if (annee.value) res.push({ nom: `année ${annee.value}`, vers: { path: `${BASE}/${legislature.value}`, query: q, hash: '#lois' } })
  if (categorie.value) res.push({ nom: NOMS[categorie.value], vers: { path: route.path, query: {}, hash: '#lois' } })
  return res
})
const liste = computed(() => (lois.value ?? []).filter(x =>
  (!legislature.value || String(x.legislature) === legislature.value)
  && (!annee.value || x.annee_parlementaire === annee.value)
  && (categorie.value ? x.categorie === categorie.value : !x.categorie.startsWith('ecartees'))))
function choisir(c: string) {
  const cle = cles.value[categories.value.indexOf(c)]
  if (cle) navigateTo(versLigne(cle, categorie.value))
}

useDataset({ nom: () => 'Lois adoptées en procédure accélérée', description: () => "Part des lois promulguées depuis 2017 dont le Gouvernement a engagé la procédure accélérée (article 45, alinéa 2, de la Constitution), par législature, avec la liste des lois.", csv: '/api/export/indicateurs/PA.csv', methode: () => pa.value?.definition.texte_methode })
useSeoMeta({ title: titre, description: "Part des lois promulguées depuis 2017 dont le Gouvernement a engagé la procédure accélérée, par législature, lue dans les dossiers législatifs de l'Assemblée nationale, et liste de chaque loi." })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane>
      <NuxtLink v-if="legislature" :to="BASE">Procédure accélérée</NuxtLink><template v-else>Procédure accélérée</template>
      <template v-if="legislature"> › <NuxtLink v-if="annee" :to="`${BASE}/${legislature}`">{{ legislature }}e législature</NuxtLink><template v-else>{{ legislature }}e législature</template></template>
      <template v-if="annee"> › {{ annee }}</template>
    </FilAriane>
    <h1>{{ titre }}</h1>
    <ReponseIndicateur :date="pa?.date_calcul" page="procedure-acceleree" :legislature="legislature ? Number(legislature) : undefined">
      <template v-if="periodeCourante">{{ annee ? `Année parlementaire ${annee}` : `${legislature}e législature` }}&nbsp;:
      <strong>{{ n(periodeCourante, 'acceleree') }}</strong> lois sur <strong>{{ n(periodeCourante, 'lois') }}</strong>
      en procédure accélérée, soit <strong>{{ part(periodeCourante) }}</strong><template v-if="incomplete(periodeCourante)"> (période en cours)</template>.</template>
      <template v-else>
      Depuis 2017, le Gouvernement a engagé la procédure accélérée sur <strong>{{ somme('acceleree') }}</strong> des
      <strong>{{ somme('lois') }}</strong> lois ordinaires et organiques promulguées dont le dossier est connu&nbsp;:
      {{ parts }}.
      </template>
    </ReponseIndicateur>
    <AvisSourceFigee court page="procedure-acceleree" :legislature="legislature ? Number(legislature) : undefined" />
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 id="graphique" class="titre-graphique">Lois promulguées, {{ parNiveau }}</h2>
    <p class="invite">Cliquez sur une barre pour voir {{ legislature || vueAnnees ? 'ses lois' : 'ses années' }}.</p>
    <GraphiqueBarres :titre="`Lois ordinaires et organiques promulguées, en procédure accélérée ou non, ${parNiveau}${legislature ? `, ${legislature}e législature` : ', depuis 2017'}`"
      :categories="categories" :series="SERIES" :incompletes="cles.map(incomplete)" cliquable @choisir="choisir" />
    <ActionsGraphique :descendre="descendre" :descendre-libelle="LIBELLE_DESCENDRE" :parent="parent" tableau="#donnees" methode="/methodologie#indicateur-procedure-acceleree" />

    <p v-if="periodeCourante" class="periode">
      Depuis 2017, le Gouvernement a engagé la procédure accélérée sur <strong>{{ somme('acceleree') }}</strong> des
      <strong>{{ somme('lois') }}</strong> lois ordinaires et organiques promulguées dont le dossier est connu&nbsp;:
      {{ parts }}.
    </p>
    <AvisSourceFigee page="procedure-acceleree" :legislature="legislature ? Number(legislature) : undefined" />
    <MesureIndicateur v-if="!legislature" code="G7" />
    <p>Sans procédure accélérée, un texte est examiné au moins deux fois par chaque assemblée avant qu'une commission
      mixte paritaire puisse être réunie. Avec elle, une seule lecture par assemblée suffit, et les délais minimaux
      entre le dépôt et la discussion en séance ne s'appliquent pas (articles 42 et 45 de la Constitution).</p>

    <TableauDefilant id="donnees" libelle="Procédure accélérée par législature">
      <caption>Lois promulguées {{ parNiveau }}{{ legislature ? ` (${legislature}e législature)` : '' }}&nbsp;: procédure accélérée, part et marge à 95&nbsp;%, lois écartées</caption>
      <thead><tr><th>{{ legislature || vueAnnees ? 'Année parlementaire' : 'Législature' }}</th><th class="nombre">Lois retenues</th><th class="nombre">Procédure accélérée</th>
        <th class="nombre">Part</th><th class="nombre">Marge à 95&nbsp;%</th><th class="nombre">Procédure inconnue</th>
        <th class="nombre">Traités</th><th class="nombre">Lois financières</th><th class="nombre">Lois constitutionnelles</th></tr></thead>
      <tbody>
        <tr v-for="l in cles" :key="l" :aria-current="l === periodeCourante ? 'true' : undefined">
          <td><NuxtLink :to="chemin(l)">{{ nomCle(l) }}</NuxtLink><span v-if="incomplete(l)" class="source"> (en cours)</span></td>
          <td class="nombre"><LienNombre :n="n(l, 'lois')" :to="versLigne(l)" quoi="afficher les lois" /></td>
          <td class="nombre"><strong><LienNombre :n="n(l, 'acceleree')" :to="versLigne(l, 'acceleree')" quoi="afficher les lois" /></strong></td>
          <td class="nombre">{{ part(l) }}</td><td class="nombre">{{ marge(l) }}</td>
          <td class="nombre"><LienNombre :n="n(l, 'sans_dossier')" :to="versLigne(l, 'sans_dossier')" quoi="afficher les lois" /></td>
          <td class="nombre"><LienNombre :n="n(l, 'ecartees_traites')" :to="versLigne(l, 'ecartees_traites')" quoi="afficher les lois" /></td>
          <td class="nombre"><LienNombre :n="n(l, 'ecartees_finances')" :to="versLigne(l, 'ecartees_finances')" quoi="afficher les lois" /></td>
          <td class="nombre"><LienNombre :n="n(l, 'ecartees_constitutionnelles')" :to="versLigne(l, 'ecartees_constitutionnelles')" quoi="afficher les lois" /></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Lois retenues&nbsp;: lois ordinaires et organiques dont le dossier figure dans les données de
      l'Assemblée nationale. Les lois de ratification de traités, de finances, de financement de la sécurité sociale
      et les lois constitutionnelles sont écartées&nbsp;: leurs délais sont fixés par la Constitution ou la procédure
      accélérée ne s'y applique pas. La législature en cours n'est pas terminée.</p>

    <h2 id="lois">Chaque loi</h2>
    <p>De la plus récente à la plus ancienne. Le numéro mène au texte publié, la procédure au dossier législatif de
      l'Assemblée nationale.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} {{ liste.length > 1 ? 'lois' : 'loi' }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="a.vers" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="{ path: BASE, hash: '#lois' }">Tout afficher</NuxtLink>
    </div>
    <TableauDefilant libelle="Lois et procédure">
      <caption>Lois promulguées depuis 2017 et procédure suivie</caption>
      <thead><tr><th>Loi</th><th>Titre</th><th>Procédure</th></tr></thead>
      <tbody>
        <tr v-if="!liste.length"><td colspan="3">Aucune loi ne correspond à ces filtres.</td></tr>
        <tr v-for="x in liste" :key="x.url + x.date">
          <td class="loi"><a :href="x.url" rel="external">{{ x.numero ? `n° ${x.numero}` : 'loi' }}</a><br><span class="source">{{ dateCourte(x.date) }}</span></td>
          <td>{{ x.titre }}</td>
          <td><a v-if="x.dossier_url" :href="x.dossier_url" rel="external">{{ NOMS[x.categorie] }}</a><span v-else>{{ NOMS[x.categorie] }}</span>
            <span v-if="x.date_procedure_acceleree" class="source"><br>engagée le {{ dateCourte(x.date_procedure_acceleree) }}</span></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <CommentLire>
      <li>La part dit combien de lois ont suivi la procédure accélérée, pas combien de temps elles ont été
        débattues&nbsp;: un texte accéléré peut être examiné longuement, un texte ordinaire très vite.</li>
      <li>Une proposition de loi, déposée par des parlementaires, peut aussi être accélérée par le Gouvernement.</li>
      <li>Les législatures n'ont pas la même durée (de 2 à 5 ans)&nbsp;: comparez les parts, pas les nombres.</li>
      <li>La marge à 95&nbsp;% indique la précision de la part compte tenu du nombre de lois.</li>
    </CommentLire>

    <PiedIndicateur :indicateur="pa" donnees="dossiers législatifs de l'Assemblée nationale, Licence ouverte 2.0" csv="/api/export/indicateurs/PA.csv" />
  </div>
</template>

<style scoped>
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.loi { white-space: nowrap; }
.periode { max-width: 50rem; }
tr[aria-current] td { background: var(--accent-clair); }
</style>
