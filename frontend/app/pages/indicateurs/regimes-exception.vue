<script setup lang="ts">
// G6 (code de travail RE) : régimes d'exception, état d'urgence (loi du 3 avril 1955) et état d'urgence sanitaire
// (code de la santé publique), depuis 1990 (phase D du plan du 29/11/2026 ; docs/synthese/sources.md, fiche 3 ;
// réponses du porteur du 30/11/2026 : épisodes et jours par an, sanitaire à part, depuis 1990, mesures reprises
// dans le droit commun plus tard). Le site ne juge ni les motifs ni les mesures : il montre chaque épisode, son
// territoire et les textes qui l'ont déclaré, prorogé ou levé.
import type { Valeur } from '~/composables/useObservatoire'

interface Texte {
  acte: 'declaration' | 'prorogation' | 'fin'; nature: string; numero: string; date: string | null; titre: string
  article: string; debut: string | null; fin: string | null; territoire: string; url: string
}
interface Episode {
  regime: 'urgence' | 'sanitaire'; debut: string; fin: string; en_cours: boolean; jours: number
  territoires: string[]; textes: Texte[]
}

const { data: re, error: e1 } = await useIndicateur('RE', 'annee',
  v => v.ventilation.startsWith('jours') || !!v.incomplet || Number(v.numerateur) !== 0, 'page')
const { data: episodes, error: e2 } = await useFetch<Episode[]>('/api/regimes-exception',
  { key: 'regimes-exception', transform: l => l.map(e => ({ ...e, textes: e.textes.map(t => ({ ...t, titre: '' })) })) })
exigerDonnees(e1, e2)

const annees = computed(() => [...new Set((re.value?.valeurs ?? []).map(v => v.periode))].sort())
const ligne = (a: string, v: string): Valeur | undefined => re.value?.valeurs.find(x => x.periode === a && x.ventilation === v)
const n = (a: string, v: string) => ligne(a, v)?.numerateur ?? 0
const incomplete = (a: string) => !!ligne(a, 'jours_urgence')?.incomplet
const somme = (v: string) => annees.value.reduce((t, a) => t + n(a, v), 0)
// L'état d'urgence sanitaire n'existe que depuis la loi du 23 mars 2020 : pas de valeur avant
const SANITAIRE_DEPUIS = '2020'
const anneesSanitaire = computed(() => annees.value.filter(a => a >= SANITAIRE_DEPUIS))
const SERIES_URGENCE = computed(() => [
  { nom: "Jours sous l'état d'urgence", valeurs: annees.value.map(a => n(a, 'jours_urgence')), couleur: 'principale' as const },
])
const SERIES_SANITAIRE = computed(() => [
  { nom: "Jours sous l'état d'urgence sanitaire", valeurs: anneesSanitaire.value.map(a => n(a, 'jours_sanitaire')), couleur: 'principale' as const },
])
const liste = computed(() => episodes.value ?? [])
const de = (r: Episode['regime']) => liste.value.filter(e => e.regime === r)
const NOMS = { urgence: "État d'urgence", sanitaire: "État d'urgence sanitaire" } as const

// ---------- Filtres de la liste des épisodes (demande du porteur du 30/11/2026, comme la page G4) ----------
// Dans l'adresse : clic sur une barre (année et régime) ou sur un nombre du tableau (année, régime, acte) ;
// étiquettes retirables juste avant la liste. Mêmes règles que le calcul (indicateurs/regimes.py) : les jours
// d'une année sont ceux des épisodes qui la couvrent ; déclarations et prorogations sont comptées par année du
// texte.
type Regime = Episode['regime']
type Acte = Texte['acte']
interface Filtres { annee?: string; regime?: Regime; acte?: Acte }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: annees.value.includes(q('annee') ?? '') ? q('annee') : undefined,
  regime: (['urgence', 'sanitaire'] as const).find(x => x === q('regime')),
  acte: (['declaration', 'prorogation', 'fin'] as const).find(x => x === q('acte')),
}))
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#episodes' })
const ACTES_PLURIEL = { declaration: 'déclarations', prorogation: 'prorogations', fin: 'fins' } as const
const actifs = computed(() => {
  const f = filtres.value
  const res: { nom: string; sans: Filtres }[] = []
  if (f.regime) res.push({ nom: NOMS[f.regime].toLowerCase(), sans: { ...f, regime: undefined } })
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.acte) res.push({ nom: ACTES_PLURIEL[f.acte], sans: { ...f, acte: undefined } })
  return res
})
const couvre = (e: Episode, a: string) => e.debut.slice(0, 4) <= a && a <= e.fin.slice(0, 4)
const texteRetenu = (t: Texte) => {
  const f = filtres.value
  return !f.acte || (t.acte === f.acte && (!f.annee || (t.date ?? '').startsWith(f.annee)))
}
const filtres_ok = (e: Episode) => {
  const f = filtres.value
  if (f.regime && e.regime !== f.regime) return false
  if (f.acte) return e.textes.some(texteRetenu)
  return !f.annee || couvre(e, f.annee)
}
const listes = computed(() => liste.value.filter(filtres_ok).map(e => ({ ...e, visibles: e.textes.filter(texteRetenu) })))
const textesListes = computed(() => new Set(listes.value.flatMap(e => e.visibles.map(t => t.numero))).size)
const pl = (n: number, un: string, plusieurs = `${un}s`) => n > 1 ? plusieurs : un
// Clic sur une barre : année du graphique de chaque régime
const choisir = (a: string, regime: Regime) => navigateTo(vers({ annee: a, regime }))
const lien = (f: Filtres) => vers(f)
const ACTES = { declaration: 'déclaration', prorogation: 'prorogation', fin: 'fin' } as const
const texte = (t: Texte) => `${t.nature === 'LOI' ? 'loi' : 'décret'} n° ${t.numero}${t.date ? ` du ${dateCourte(t.date)}` : ''}`
const ANNEE_EN_COURS = aujourdhuiParis().slice(0, 4)
const ancre = (e: Episode) => `episode-${e.regime}-${e.debut}`

useDataset({ nom: () => "Régimes d'exception : état d'urgence et état d'urgence sanitaire", description: () => "Jours passés sous l'état d'urgence et sous l'état d'urgence sanitaire, par année depuis 1990, épisodes et textes qui les ont déclarés, prorogés ou levés.", csv: '/api/export/indicateurs/RE.csv', methode: () => re.value?.definition.texte_methode })
useSeoMeta({ title: "Régimes d'exception", description: "État d'urgence et état d'urgence sanitaire depuis 1990, lus au Journal officiel : jours par année, chaque épisode avec son territoire, et les décrets et lois qui l'ont déclaré, prorogé ou levé." })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane page="Régimes d'exception" />
    <h1>Régimes d'exception</h1>
    <ReponseIndicateur :date="re?.date_calcul">
      Depuis 1990, l'état d'urgence s'est appliqué sur tout ou partie du territoire pendant
      <strong>{{ nombreFr(somme('jours_urgence')) }}</strong> jours, en {{ de('urgence').length }} épisodes&nbsp;;
      l'état d'urgence sanitaire, créé en 2020, pendant <strong>{{ nombreFr(somme('jours_sanitaire')) }}</strong>
      jours, en {{ de('sanitaire').length }} épisodes.
    </ReponseIndicateur>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 class="titre-graphique">Jours sous l'état d'urgence, par année</h2>
    <p class="invite">Cliquez sur une barre pour voir ses épisodes.</p>
    <GraphiqueBarres titre="Jours de l'année sous l'état d'urgence, sur tout ou partie du territoire, depuis 1990"
      :categories="annees" :series="SERIES_URGENCE" cliquable @choisir="a => choisir(a, 'urgence')" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-regimes-exception" />

    <h2>Jours sous l'état d'urgence sanitaire, par année</h2>
    <GraphiqueBarres titre="Jours de l'année sous l'état d'urgence sanitaire, sur tout ou partie du territoire, depuis 2020"
      :categories="anneesSanitaire" :series="SERIES_SANITAIRE" cliquable @choisir="a => choisir(a, 'sanitaire')" />
    <p class="source">Deux régimes distincts, en deux séries jamais additionnées. Un jour compte dès que le régime
      s'applique quelque part, même sur un seul territoire&nbsp;: le territoire de chaque épisode est écrit plus bas.
      L'année {{ ANNEE_EN_COURS }} est en cours.</p>

    <MesureIndicateur code="G6" />
    <p>L'état d'urgence (loi du 3 avril 1955) permet au Gouvernement, par un décret en Conseil des ministres, de
      restreindre certaines libertés sur tout ou partie du territoire&nbsp;: assignations à résidence, perquisitions
      administratives, interdictions de rassemblement. Au-delà de 12 jours, seule une loi peut le proroger.
      L'état d'urgence sanitaire (articles L.&nbsp;3131-12 et suivants du code de la santé publique), créé en mars
      2020, suit le même schéma pour une catastrophe sanitaire&nbsp;; au-delà d'un mois, seule une loi peut le
      proroger.</p>

    <TableauDefilant id="donnees" libelle="Jours et textes par année">
      <caption>Jours sous chaque régime, déclarations et lois de prorogation, par année</caption>
      <thead><tr><th>Année</th><th class="nombre">Jours, état d'urgence</th><th class="nombre">Déclarations</th>
        <th class="nombre">Prorogations</th><th class="nombre">Jours, état d'urgence sanitaire</th>
        <th class="nombre">Déclarations</th><th class="nombre">Prorogations</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="a">
          <td>{{ a }}<span v-if="incomplete(a)" class="source"> (en cours)</span></td>
          <td class="nombre"><strong><LienNombre :n="n(a, 'jours_urgence')" :to="lien({ annee: a, regime: 'urgence' })" quoi="filtrer les épisodes" /></strong></td>
          <td class="nombre"><LienNombre :n="n(a, 'declarations_urgence')" :to="lien({ annee: a, regime: 'urgence', acte: 'declaration' })" quoi="filtrer les textes" /></td>
          <td class="nombre"><LienNombre :n="n(a, 'prorogations_urgence')" :to="lien({ annee: a, regime: 'urgence', acte: 'prorogation' })" quoi="filtrer les textes" /></td>
          <template v-if="a >= SANITAIRE_DEPUIS">
            <td class="nombre"><strong><LienNombre :n="n(a, 'jours_sanitaire')" :to="lien({ annee: a, regime: 'sanitaire' })" quoi="filtrer les épisodes" /></strong></td>
            <td class="nombre"><LienNombre :n="n(a, 'declarations_sanitaire')" :to="lien({ annee: a, regime: 'sanitaire', acte: 'declaration' })" quoi="filtrer les textes" /></td>
            <td class="nombre"><LienNombre :n="n(a, 'prorogations_sanitaire')" :to="lien({ annee: a, regime: 'sanitaire', acte: 'prorogation' })" quoi="filtrer les textes" /></td>
          </template>
          <template v-else><td class="nombre source">—</td><td class="nombre source">—</td><td class="nombre source">—</td></template>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 1990</th>
        <td class="nombre"><LienNombre :n="somme('jours_urgence')" :to="lien({ regime: 'urgence' })" quoi="filtrer les épisodes" /></td>
        <td class="nombre"><LienNombre :n="somme('declarations_urgence')" :to="lien({ regime: 'urgence', acte: 'declaration' })" quoi="filtrer les textes" /></td>
        <td class="nombre"><LienNombre :n="somme('prorogations_urgence')" :to="lien({ regime: 'urgence', acte: 'prorogation' })" quoi="filtrer les textes" /></td>
        <td class="nombre"><LienNombre :n="somme('jours_sanitaire')" :to="lien({ regime: 'sanitaire' })" quoi="filtrer les épisodes" /></td>
        <td class="nombre"><LienNombre :n="somme('declarations_sanitaire')" :to="lien({ regime: 'sanitaire', acte: 'declaration' })" quoi="filtrer les textes" /></td>
        <td class="nombre"><LienNombre :n="somme('prorogations_sanitaire')" :to="lien({ regime: 'sanitaire', acte: 'prorogation' })" quoi="filtrer les textes" /></td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Déclarations&nbsp;: décrets (ou, en 2020 et 2021, lois) qui déclarent le régime, un par
      territoire ou groupe de territoires. Prorogations&nbsp;: lois qui prolongent un régime déjà déclaré.</p>

    <h2 id="episodes">Chaque épisode</h2>
    <p>Du plus récent au plus ancien, avec les textes qui déclarent, prorogent ou lèvent le régime. Chaque texte
      mène à son article publié au Journal officiel.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ listes.length }} {{ pl(listes.length, 'épisode') }}, {{ textesListes }} {{ pl(textesListes, 'texte') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <p v-if="!listes.length" class="source">Aucun épisode ne correspond à ces filtres.</p>
    <section v-for="e in listes" :id="ancre(e)" :key="ancre(e)" class="episode">
      <h3>{{ NOMS[e.regime] }}, du {{ dateFr(e.debut) }} au {{ dateFr(e.fin) }}<span v-if="e.en_cours"> (en cours)</span>&nbsp;:
        {{ nombreFr(e.jours) }} jours</h3>
      <p v-if="e.territoires.length" class="source">Territoires, dans l'ordre des textes&nbsp;: {{ e.territoires.join(' ; ') }}</p>
      <TableauDefilant :libelle="`Textes de l'épisode du ${dateCourte(e.debut)}`">
        <caption>Textes qui déclarent, prorogent ou lèvent le régime<template v-if="e.visibles.length < e.textes.length"> ({{ e.visibles.length }} sur {{ e.textes.length }}, selon les filtres)</template></caption>
        <thead><tr><th>Acte</th><th>Texte</th><th>Effet</th></tr></thead>
        <tbody>
          <tr v-for="t in e.visibles" :key="t.url + t.acte + t.fin">
            <td>{{ ACTES[t.acte] }}</td>
            <td><a :href="t.url" rel="external">{{ texte(t) }}</a>, article {{ t.article }}</td>
            <td><template v-if="t.debut">à compter du {{ dateCourte(t.debut) }}</template><template v-if="t.debut && t.fin">, </template><template v-if="t.fin">jusqu'au {{ dateCourte(t.fin) }}</template>
              <span v-if="t.territoire" class="source"> — {{ t.territoire }}</span></td>
          </tr>
        </tbody>
      </TableauDefilant>
    </section>

    <h2>Avant 1990</h2>
    <p>La série commence en 1990&nbsp;: avant, le Journal officiel en données ouvertes est incomplet. Il contient
      notamment la <a href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000695350" rel="external">loi
      n°&nbsp;55-385 du 3 avril 1955</a>, qui institue l'état d'urgence et en déclare l'application en Algérie, la
      <a href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000520815" rel="external">décision du
      29 septembre 1961</a> qui met fin à l'application de l'article 16 de la Constitution, et la
      <a href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000512200" rel="external">loi n°&nbsp;85-96 du
      25 janvier 1985</a> relative à l'état d'urgence en Nouvelle-Calédonie. Ces épisodes ne sont pas comptés.</p>

    <CommentLire>
      <li>Un jour compte si le régime s'applique ce jour-là sur au moins une partie du territoire&nbsp;: un jour
        d'état d'urgence en Nouvelle-Calédonie compte comme un jour d'état d'urgence dans tout le pays. Le
        territoire est écrit à chaque épisode.</li>
      <li>Les dates viennent des textes eux-mêmes&nbsp;: «&nbsp;à compter du&nbsp;», «&nbsp;jusqu'au&nbsp;», ou
        une durée. Quand aucun texte lu ne prolonge ni ne lève une déclaration, la durée légale s'applique&nbsp;:
        12 jours pour l'état d'urgence (c'est le cas en Nouvelle-Calédonie en 2024), un mois pour l'état
        d'urgence sanitaire. Une fin décidée pour une partie seulement du territoire n'arrête pas l'épisode.</li>
      <li>Le site ne juge ni les motifs de ces régimes ni les mesures prises pendant leur durée. Il ne mesure pas
        encore la reprise de certaines de ces mesures dans le droit commun, comme la loi du 30 octobre 2017 après
        l'état d'urgence de 2015-2017.</li>
      <li>Certains événements pèsent lourd&nbsp;: les attentats de 2015, l'épidémie de covid-19 de 2020 à 2022,
        les troubles outre-mer. L'état d'urgence sanitaire n'existe que depuis 2020&nbsp;: sa série n'a pas
        d'antécédent.</li>
    </CommentLire>

    <PiedIndicateur :indicateur="re" donnees="Journal officiel (fonds JORF de la DILA), Licence ouverte 2.0" csv="/api/export/indicateurs/RE.csv" />
    <p class="source">Épisodes et textes depuis 1990&nbsp;: <a href="/api/export/regimes-exception.csv">télécharger (CSV)</a>.</p>
  </div>
</template>

<style scoped>
.episode { margin: 1rem 0 1.5rem; }
.episode h3 { margin-bottom: .2rem; }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
