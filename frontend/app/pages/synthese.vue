<script setup lang="ts">
// Page de synthèse (phase B du plan du 29/11/2026 ; étude docs/synthese/etude.md, réponses du porteur du même jour) :
// cinq signes observables ; pour chaque indicateur, les deux prédictions écrites avant les données
// (shared/utils/predictions.ts), une série courte, son tableau et une phrase de comparaison factuelle. Le site ne
// conclut pas : ni score, ni indice composite, ni couleur d'alerte ; toutes les séries d'un signe sont montrées.
import { indicateurParCode } from '#shared/utils/indicateurs'
import { HORS_CHAMP, SIGNES, VERSION_PREDICTIONS, predictionsDuSigne, type Prediction, type Signe } from '#shared/utils/predictions'
import { formatValeur, type Carte } from '~/utils/synthese'

const { cartes: CARTES, erreurs } = await useCartesSynthese()
exigerDonnees(...erreurs)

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
  courbes: !!c.courbes || (c.series.length > 1 && c.unite === 'part'),
  sansLegende: graphiques(c).length === 1,
  hauteur: graphiques(c).length > 1 ? '240px' : '180px',
  incompletes: c.incompletes,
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
            <p v-if="CARTES[p.code]!.incompletes.some(Boolean)" class="source">{{ optionsGraphique(CARTES[p.code]!).courbes ? 'Points creux' : 'Barres vides, à bord tireté' }}&nbsp;:
              périodes en cours ou incomplètes.</p>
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
