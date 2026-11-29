<script setup lang="ts">
// Page de synthèse (phase B du plan du 29/11/2026 ; étude docs/synthese/etude.md, réponses du porteur du même jour) :
// cinq signes observables ; pour chaque indicateur, les deux prédictions écrites avant les données
// (shared/utils/predictions.ts), une série courte, son tableau et une phrase de comparaison factuelle. Le site ne
// conclut pas : ni score, ni indice composite, ni couleur d'alerte ; toutes les séries d'un signe sont montrées.
import { indicateurParCode } from '#shared/utils/indicateurs'
import { HORS_CHAMP, SIGNES, VERSION_PREDICTIONS, predictionsDuSigne, type Prediction, type Signe } from '#shared/utils/predictions'
import type { ParAnnee, ParLegislature } from '~/utils/listes'
import { constat, formatValeur, incomplet, nomAnnee, nomLegislature, valeur, type Carte } from '~/utils/synthese'

type Liste = { par_legislature: ParLegislature[]; par_annee?: ParAnnee[]; import: string }
// Seules les séries affichées sont gardées dans la page (avertissement NUXT_E8006 : 361 Ko embarqués sinon)
const CITE_ = 'decision_cite_loi'
const garder = (ventilations: string[], serie = '') => (v: { ventilation: string; serie?: string }) =>
  ventilations.includes(v.ventilation) && (v.serie ?? '') === serie
const resume = (l: Liste) => ({ par_legislature: l.par_legislature, par_annee: l.par_annee, import: l.import }) as Liste
const [i1, i2, i3, h, c1, c3a, c5, l7, l8a, l9, ds] = await Promise.all([
  useIndicateur('I1', 'legislature', garder(['autres', 'budgetaire', 'total']), 'synthese'),
  useIndicateur('I2', 'legislature', garder(['deposees', 'adoptees']), 'synthese'),
  useIndicateur('I3', 'legislature', garder(['deferees', 'lois_promulguees']), 'synthese'),
  useIndicateur('H', 'legislature', garder(['ensemble_5ans/part_promulguees'], CITE_), 'synthese'),
  useIndicateur('C1', 'legislature', garder(['ensemble_5ans/1/part_promulguees', 'ensemble_5ans/6/part_promulguees'], CITE_), 'synthese'),
  useIndicateur('C3a', 'annee_promulgation', garder(['jamais_5ans'], CITE_), 'synthese'),
  useIndicateur('C5', 'legislature', garder(['lois_avec/total/part_deferees']), 'synthese'),
  useFetch<Liste>('/api/listes/disqualifier-les-arbitres', { key: 'listes-l7-an-synthese', transform: resume }),
  useFetch<Liste>('/api/listes/hors-de-la-communaute-politique', { key: 'listes-l8a-an-synthese', transform: resume }),
  useFetch<Liste>('/api/listes/cadres-de-la-guerre-et-de-l-exception', { key: 'listes-l9-an-synthese', transform: resume }),
  useIndicateur('DS', 'annee', garder(['groupements', 'decrets']), 'synthese'),
])
exigerDonnees(...[i1, i2, i3, h, c1, c3a, c5, l7, l8a, l9, ds].map(x => x.error))

const CITE = 'decision_cite_loi'
const LEGS = ['13', '14', '15', '16', '17']
const EN_COURS = '17' // législature en cours : ses comptes ne sont pas finis
const annee = aujourdhuiParis().slice(0, 4)

function parLegislature(code: string, mesure: string, unite: Carte['unite'], series: { nom: string; v: (l: string) => number | null }[],
  o: { legs?: string[]; incomplete?: (l: string) => boolean; note?: string } = {}): Carte {
  const legs = o.legs ?? LEGS
  const incompletes = legs.map(l => o.incomplete ? o.incomplete(l) : l === EN_COURS)
  const c = { code, mesure, unite, periodes: legs, incompletes, series: series.map(s => ({ nom: s.nom, valeurs: legs.map(s.v) })), note: o.note }
  return { ...c, constat: constat(c, nomLegislature) }
}
function parAnnee(code: string, mesure: string, l: Liste | null | undefined, note: string): Carte {
  const lignes = (l?.par_annee ?? []).map(a => ({ ...a, a: String(a.annee) }))
  const periodes = [...new Set(lignes.map(a => a.a))]
  // une année à cheval sur deux législatures a deux lignes : emplois et mots additionnés
  const somme = (p: string, k: 'emploi' | 'mots' | 'gouvernement') => lignes.filter(a => a.a === p).reduce((t, a) => t + (a[k] ?? 0), 0)
  const c = {
    code, mesure, unite: 'par_million' as const, periodes, note,
    incompletes: periodes.map(p => p === annee || p === '2017'),
    series: [
      { nom: 'Emplois pour 1 million de mots prononcés', valeurs: periodes.map(p => somme(p, 'mots') ? Math.round(1e8 * somme(p, 'emploi') / somme(p, 'mots')) / 100 : null) },
      { nom: 'dont emplois au banc du Gouvernement (nombre)', valeurs: periodes.map(p => somme(p, 'gouvernement')) },
    ],
  }
  return { ...c, constat: constat(c, nomAnnee) }
}
const leg = (l: Liste | null | undefined, n: string, k: 'emploi' | 'gouvernement') =>
  l?.par_legislature.find(x => String(x.legislature) === n)?.[k] ?? null

const CARTES = computed<Record<string, Carte>>(() => ({
  C1: parLegislature('C1', 'Part des lois promulguées soumises au Conseil constitutionnel avant leur promulgation', 'part', [
    { nom: 'Lois soumises au Conseil', v: l => { const d = valeur(i3.data.value, l, 'deferees'), n = valeur(i3.data.value, l, 'lois_promulguees'); return d !== null && n ? d / n : null } },
  ], { legs: ['15', '16', '17'] }),
  C2: parLegislature('C2', 'Part des lois promulguées censurées pour atteinte aux droits et libertés (avant promulgation ou dans les 5 ans)', 'part', [
    { nom: 'Lois censurées (la décision cite la loi)', v: l => valeur(h.data.value, l, 'ensemble_5ans/part_promulguees', CITE) },
  ], { incomplete: l => incomplet(h.data.value, l, 'ensemble_5ans/part_promulguees', CITE), note: 'Lois promulguées depuis le 1er janvier 2010.' }),
  C3: parLegislature('C3', 'Part des lois promulguées censurées, dans deux familles de normes (avant promulgation ou dans les 5 ans)', 'part', [
    { nom: 'Libertés personnelles et publiques', v: l => valeur(c1.data.value, l, 'ensemble_5ans/1/part_promulguees', CITE) },
    { nom: 'Organisation des pouvoirs', v: l => valeur(c1.data.value, l, 'ensemble_5ans/6/part_promulguees', CITE) },
  ], { incomplete: l => incomplet(c1.data.value, l, 'ensemble_5ans/1/part_promulguees', CITE), note: 'Lois promulguées depuis le 1er janvier 2010.' }),
  C4: (() => {
    const r = c3a.data.value
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].filter(p => p !== 'ensemble').sort()
    const c = {
      code: 'C4', mesure: "Part des lois promulguées jamais examinées par le Conseil constitutionnel dans les 5 ans, par année de promulgation", unite: 'part' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'jamais_5ans', CITE)),
      series: [{ nom: 'Lois jamais examinées', valeurs: periodes.map(p => valeur(r, p, 'jamais_5ans', CITE)) }],
      note: "Par année de promulgation, et non par législature : une loi a 5 ans pour être contestée.",
    }
    return { ...c, constat: constat(c, nomAnnee) }
  })(),
  D2: parLegislature('D2', "Emplois en séance à l'Assemblée nationale (nombre)", 'nombre', [
    { nom: 'Emplois', v: l => leg(l7.data.value, l, 'emploi') },
    { nom: 'dont au banc du Gouvernement', v: l => leg(l7.data.value, l, 'gouvernement') },
  ], { legs: ['15', '16', '17'], note: 'Depuis juin 2017. Nombres bruts : les législatures n’ont pas la même durée.' }),
  G1: parLegislature('G1', 'Engagements de responsabilité (49.3), nombre', 'nombre', [
    { nom: 'Hors textes budgétaires', v: l => valeur(i1.data.value, l, 'autres') ?? (valeur(i1.data.value, l, 'total') !== null ? 0 : null) },
    { nom: 'Textes budgétaires', v: l => valeur(i1.data.value, l, 'budgetaire') ?? (valeur(i1.data.value, l, 'total') !== null ? 0 : null) },
  ], { legs: ['15', '16', '17'], note: 'Nombres bruts : les législatures n’ont pas la même durée.' }),
  G2: parLegislature('G2', 'Motions de censure, nombre', 'nombre', [
    { nom: 'Déposées', v: l => valeur(i2.data.value, l, 'deposees') },
    { nom: 'dont adoptées', v: l => valeur(i2.data.value, l, 'adoptees') ?? (valeur(i2.data.value, l, 'deposees') !== null ? 0 : null) },
  ], { legs: ['15', '16', '17'], note: 'Nombres bruts : les législatures n’ont pas la même durée.' }),
  C6: parLegislature('C6', 'Part des lois soumises au Conseil dont au moins un article est censuré comme sans place dans la loi', 'part', [
    { nom: 'Lois avec au moins un tel article', v: l => valeur(c5.data.value, l, 'lois_avec/total/part_deferees') },
  ], { note: 'Décisions depuis 2010 (13e législature à partir de 2010).' }),
  D5: parAnnee('D5', "Cadres de la guerre et de l'exception appliqués à la vie civile, à l'Assemblée nationale", l9.data.value, 'Par année, depuis juin 2017 ; l’année en cours et 2017 sont incomplètes.'),
  G4: (() => {
    const r = ds.data.value
    const periodes = [...new Set((r?.valeurs ?? []).map(v => v.periode))].sort()
    const c = {
      code: 'G4', mesure: "Associations et groupements de fait dissous par décret, par année du décret", unite: 'nombre' as const, periodes,
      incompletes: periodes.map(p => incomplet(r, p, 'groupements')),
      series: [
        { nom: 'Groupements dissous', valeurs: periodes.map(p => valeur(r, p, 'groupements')) },
        { nom: 'Décrets', valeurs: periodes.map(p => valeur(r, p, 'decrets')), tableauSeul: true },
      ],
      note: 'Depuis 2000, hors associations de supporters (série à part). Recours devant le Conseil d’État : sur la page de l’indicateur.',
    }
    return { ...c, constat: constat(c, nomAnnee) }
  })(),
  D3: parAnnee('D3', "Expressions qui placent un adversaire hors de la communauté politique, à l'Assemblée nationale", l8a.data.value, 'Par année, depuis juin 2017 ; l’année en cours et 2017 sont incomplètes.'),
}))

const pageDe = (code: string) => indicateurParCode(code)?.page ?? '/'
const nomDe = (code: string) => indicateurParCode(code)?.nom ?? code
const libellePeriode = (c: Carte, p: string) => (c.periodes[0]?.length === 4 ? p : `${p}e`)
// Séries « dont … » : comprises dans la première, jamais empilées sur elle (tableau seulement)
const graphiques = (c: Carte) => c.series.filter((x, i) => i === 0 || (c.unite !== 'par_million' && !x.nom.startsWith('dont ') && !x.tableauSeul))
const valeursGraphique = (c: Carte, v: (number | null)[]) => c.unite === 'part' ? v.map(x => x === null ? null : Math.round(1000 * x) / 10) : v
const cellule = (c: Carte, _j: number, v: number | null | undefined) =>
  formatValeur(v ?? null, c.unite === 'par_million' ? 'nombre' : c.unite)
const categories = (c: Carte) => c.periodes.map(x => libellePeriode(c, x))
const seriesGraphique = (c: Carte) => graphiques(c).map((x, i) =>
  ({ nom: x.nom, valeurs: valeursGraphique(c, x.valeurs), couleur: (i ? 'secondaire' : 'principale') as CouleurDonnee }))
const optionsGraphique = (c: Carte) => ({
  titre: c.mesure, categories: categories(c), series: seriesGraphique(c),
  pourcent: c.unite === 'part', decimales: c.unite === 'nombre' ? 0 : 1,
  courbes: c.series.length > 1 && c.unite === 'part',
  sansLegende: graphiques(c).length === 1,
  hauteur: graphiques(c).length > 1 ? '240px' : '180px',
})
const nonMesure = (s: Signe) =>
  `${s.nonMesure.map(n => `${n.texte.charAt(0).toLowerCase()}${n.texte.slice(1)} (${n.etat})`).join('\u00a0; ')}.`
const signes = SIGNES.map(s => ({ ...s, predictions: predictionsDuSigne(s.code) }))
const avecCarte = (p: Prediction) => !!CARTES.value[p.code]

useSeoMeta({
  title: 'Synthèse : que montrent les indicateurs ?',
  description: "Pour cinq signes d'un glissement autoritaire du pouvoir, ce qu'on devrait observer s'il a lieu, ce qu'on devrait observer sinon, et ce que montrent les indicateurs du site. Le site ne conclut pas.",
})
</script>

<template>
  <div>
    <FilAriane />
    <h1>Synthèse&nbsp;: que montrent les indicateurs&nbsp;?</h1>
    <p class="chapo">Le site ne conclut pas. Pour cinq signes souvent cités d'un glissement autoritaire du pouvoir,
      voici ce qu'on devrait observer s'il a lieu, ce qu'on devrait observer sinon, et ce que montrent les données.
      Ces prédictions ont été écrites avant de lire les données nouvelles (version {{ VERSION_PREDICTIONS.version }} du
      {{ dateFr(VERSION_PREDICTIONS.date) }})&nbsp;; c'est à vous de les comparer.</p>
    <nav aria-label="Signes" class="sommaire">
      <ol><li v-for="s in signes" :key="s.code"><a :href="`#${s.code.toLowerCase()}`">{{ s.titre }}</a></li></ol>
    </nav>

    <section v-for="s in signes" :id="s.code.toLowerCase()" :key="s.code" class="signe" :aria-labelledby="`titre-${s.code}`">
      <h2 :id="`titre-${s.code}`">{{ s.titre }}</h2>
      <p class="question">{{ s.question }}</p>
      <p v-if="!s.predictions.length" class="vide">Aucun indicateur du site ne mesure encore ce signe.</p>
      <div class="cartes">
        <article v-for="p in s.predictions" :key="p.code" class="carte" :aria-labelledby="`carte-${p.code}`">
          <h3 :id="`carte-${p.code}`"><NuxtLink :to="pageDe(p.code)">{{ nomDe(p.code) }}</NuxtLink></h3>
          <dl class="predictions">
            <dt>Si le pouvoir glisse vers l'autoritarisme</dt><dd>{{ p.siGlissement }}.</dd>
            <dt>Sinon</dt><dd>{{ p.sinon }}.</dd>
          </dl>
          <template v-if="avecCarte(p)">
            <p class="mesure">{{ CARTES[p.code]!.mesure }}</p>
            <GraphiqueBarres v-bind="optionsGraphique(CARTES[p.code]!)" />
            <p v-if="CARTES[p.code]!.constat" class="constat"><strong>Observé&nbsp;:</strong> {{ CARTES[p.code]!.constat }}</p>
            <TableauDefilant class="etroit" :libelle="CARTES[p.code]!.mesure">
              <caption class="visuellement-cache">{{ CARTES[p.code]!.mesure }}</caption>
              <thead><tr><th>Période</th><th v-for="x in CARTES[p.code]!.series" :key="x.nom" class="nombre">{{ x.nom }}</th></tr></thead>
              <tbody>
                <tr v-for="(per, i) in CARTES[p.code]!.periodes" :key="per">
                  <td>{{ libellePeriode(CARTES[p.code]!, per) }}<span v-if="CARTES[p.code]!.incompletes[i]" class="source"> (en cours ou incomplète)</span></td>
                  <td v-for="(x, j) in CARTES[p.code]!.series" :key="x.nom" class="nombre">{{ cellule(CARTES[p.code]!, j, x.valeurs[i]) }}</td>
                </tr>
              </tbody>
            </TableauDefilant>
            <p v-if="CARTES[p.code]!.note" class="source">{{ CARTES[p.code]!.note }}</p>
          </template>
          <p v-else class="constat">Pas de série courte pour cet indicateur&nbsp;: plusieurs familles de termes, chacune
            sur sa page. <NuxtLink :to="pageDe(p.code)">Voir les familles</NuxtLink>.</p>
          <p class="confondants"><strong>Ce qui peut faire varier la série&nbsp;:</strong> {{ p.confondants.join(' ; ') }}.</p>
        </article>
      </div>
      <p v-if="s.nonMesure.length" class="non-mesure"><strong>Pas encore mesuré&nbsp;:</strong> {{ nonMesure(s) }}</p>
      <p class="source">D'où vient ce signe&nbsp;: {{ s.origine }}.</p>
    </section>

    <section aria-labelledby="titre-hors-champ">
      <h2 id="titre-hors-champ">Hors du champ du site</h2>
      <p>Le site ne mesure pas {{ HORS_CHAMP.slice(0, -1).join(', ') }} ni {{ HORS_CHAMP.at(-1) }}&nbsp;: aucune source
        primaire ouverte ne permet de les compter avec la même rigueur, ou d'autres s'en chargent.</p>
    </section>

    <CommentLire>
      <li>Chaque carte place côte à côte deux prédictions et la série observée. Le site ne dit pas laquelle des deux
        se vérifie.</li>
      <li>Les axes partent de zéro. Les périodes en cours ou incomplètes sont signalées, et la phrase «&nbsp;Observé&nbsp;»
        ne les compare pas aux autres.</li>
      <li>Aucune série n'est écartée parce qu'elle irait dans un sens ou dans l'autre. La méthode de chaque série
        est sur la page de l'indicateur, en cliquant sur son titre.</li>
    </CommentLire>
  </div>
</template>

<style scoped>
.sommaire ol { display: flex; flex-wrap: wrap; gap: .3rem 1.4rem; padding-left: 1.2rem; }
.signe { margin-top: 2rem; }
.question { font-size: 1.1rem; max-width: 50rem; }
.cartes { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr)); gap: 1rem; }
.carte { border: 1px solid var(--bordure); border-radius: .4rem; padding: .6rem 1rem; min-width: 0; }
.carte h3 { font-size: 1.05rem; margin: 0 0 .4rem; }
.predictions { margin: 0 0 .6rem; }
.predictions dt { font-weight: 600; margin-top: .3rem; }
.predictions dd { margin: 0; }
.predictions dd::first-letter, .confondants::first-letter { text-transform: uppercase; }
.mesure { font-size: .95rem; color: var(--encre-douce); margin: .4rem 0 0; }
.constat { margin: .4rem 0; }
.confondants, .non-mesure { font-size: .95rem; }
.vide { font-style: italic; }
</style>
