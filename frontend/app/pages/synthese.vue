<script setup lang="ts">
// Vue d'ensemble (refonte de la partie analyse, 04/12/2026 ; docs/synthese/refonte-analyse.md, réponses 1, 2 et 5) :
// toutes les séries, en trois étages (règles, usage des procédures, contre-pouvoirs) plus les paroles des débats ;
// pour chacune, ce qu'elle mesure, ce qu'elle ne mesure pas, ce qui peut la faire varier, sa série courte et son
// tableau. Ni prédiction, ni hypothèse, ni phrase de comparaison : le lecteur lit les séries. Même adresse que
// l'ancienne synthèse (/synthese), pour ne pas casser les liens.
import type { PageFigee } from '#shared/utils/sourcesFigees'
import { indicateurParCode } from '#shared/utils/indicateurs'
import { ETAGES, LIBELLE_SENS, mesureDe, type MesureIndicateur } from '#shared/utils/mesures'
import { formatValeur, type Carte } from '~/utils/synthese'

const { cartes: CARTES, erreurs } = await useCartesSynthese()
exigerDonnees(...erreurs)

const pageDe = (code: string) => indicateurParCode(code)?.page ?? '/'
const nomDe = (code: string) => indicateurParCode(code)?.nom ?? code
const libellePeriode = (c: Carte, p: string) => (c.periodes[0]?.length === 4 ? p : `${p}e`)
// Séries « dont … » : comprises dans la première, jamais empilées sur elle (tableau seulement)
const graphiques = (c: Carte) => c.series.filter((x, i) => i === 0 || (c.unite !== 'par_million' && !x.nom.startsWith('dont ') && !x.tableauSeul))
const valeursGraphique = (c: Carte, v: (number | null)[]) => c.unite === 'part' ? v.map(x => x === null ? null : Math.round(1000 * x) / 10) : v
const cellule = (c: Carte, v: number | null | undefined) => formatValeur(v ?? null, c.unite === 'par_million' ? 'nombre' : c.unite)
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
const etages = ETAGES.map(e => ({ ...e, mesures: e.codes.map(c => mesureDe(c)).filter((m): m is MesureIndicateur => !!m) }))
const carte = (code: string) => CARTES.value[code]
// Séries tirées d'un fichier que l'Assemblée ne republie plus (24/12/2026) ; clé = fin de l'adresse de la page
const { data: figees } = await useSourcesFigees()
const arret = (code: string) => arretSource(figees.value, [pageDe(code).split('/').pop() as PageFigee])

useSeoMeta({
  title: "Vue d'ensemble : ce que mesurent les indicateurs",
  description: "Toutes les séries du site : l'usage que le Gouvernement fait de certaines procédures, l'activité des contre-pouvoirs institutionnels et les paroles des débats, avec ce que chaque série mesure et ce qu'elle ne mesure pas.",
})
</script>

<template>
  <div>
    <FilAriane />
    <h1>Vue d'ensemble&nbsp;: ce que mesurent les indicateurs</h1>
    <p class="chapo">Ce site mesure l'usage que le pouvoir fait de certaines procédures (49.3, ordonnances, régimes
      d'exception, dissolutions d'associations) et l'activité des contre-pouvoirs institutionnels (motions de censure,
      contrôle du Conseil constitutionnel). Chaque série est donnée avec ce qu'elle mesure, ce qu'elle ne mesure pas et
      ce qui peut la faire varier.</p>
    <nav aria-label="Parties" class="sommaire">
      <ol><li v-for="e in etages" :key="e.code"><a :href="`#${e.code}`">{{ e.titre }}</a></li></ol>
    </nav>
    <p class="texte-etage">Lecture par sujet&nbsp;: <NuxtLink to="/themes">Thèmes</NuxtLink>, les lois classées par thème
      par le Sénat, avec les recours au 49.3, les passages devant le Conseil constitutionnel et les censures.</p>

    <section v-for="e in etages" :id="e.code" :key="e.code" class="etage" :aria-labelledby="`titre-${e.code}`">
      <h2 :id="`titre-${e.code}`">{{ e.titre }}</h2>
      <p class="texte-etage">{{ e.texte }}</p>
      <p v-if="e.lien" class="texte-etage"><NuxtLink :to="e.lien.chemin">{{ e.lien.libelle }}</NuxtLink></p>
      <div v-if="e.mesures.length" class="cartes">
        <article v-for="m in e.mesures" :id="`serie-${m.code.toLowerCase()}`" :key="m.code" class="carte" :aria-labelledby="`carte-${m.code}`">
          <h3 :id="`carte-${m.code}`"><NuxtLink :to="pageDe(m.code)">{{ nomDe(m.code) }}</NuxtLink></h3>
          <p class="sens">{{ LIBELLE_SENS[m.sens] }}.</p>
          <dl class="limites">
            <dt>Elle mesure</dt><dd>{{ m.mesure }}.</dd>
            <dt>Elle ne mesure pas</dt><dd>{{ m.neMesurePas }}.</dd>
            <dt>Ce qui peut la faire varier</dt><dd>{{ m.variations.join(' ; ') }}.</dd>
            <template v-if="m.regle"><dt>Règle à connaître</dt><dd>{{ m.regle }}.</dd></template>
            <template v-if="m.repere"><dt>Repère</dt><dd>{{ m.repere }}.</dd></template>
            <template v-if="m.bilan"><dt>Quand la lire</dt><dd>{{ m.bilan }}.</dd></template>
          </dl>
          <template v-if="carte(m.code)">
            <p class="mesure">{{ carte(m.code)!.mesure }}</p>
            <GraphiqueBarres v-bind="optionsGraphique(carte(m.code)!)" />
            <p v-if="carte(m.code)!.incompletes.some(Boolean)" class="source">{{ optionsGraphique(carte(m.code)!).courbes ? 'Points creux' : 'Barres vides, à bord tireté' }}&nbsp;:
              périodes en cours ou incomplètes.</p>
            <p v-if="arret(m.code)" class="source">Législature en cours&nbsp;: dernières données publiées par l'Assemblée le {{ dateFr(arret(m.code)!.date) }}.</p>
            <TableauDefilant class="etroit" :libelle="carte(m.code)!.mesure">
              <caption class="visuellement-cache">{{ carte(m.code)!.mesure }}</caption>
              <thead><tr><th>Période</th><th v-for="x in carte(m.code)!.series" :key="x.nom" class="nombre">{{ x.nom }}</th></tr></thead>
              <tbody>
                <tr v-for="(per, i) in carte(m.code)!.periodes" :key="per">
                  <td>{{ libellePeriode(carte(m.code)!, per) }}<span v-if="carte(m.code)!.incompletes[i]" class="source"> (en cours ou incomplète)</span></td>
                  <td v-for="x in carte(m.code)!.series" :key="x.nom" class="nombre">{{ cellule(carte(m.code)!, x.valeurs[i]) }}</td>
                </tr>
              </tbody>
            </TableauDefilant>
            <p v-if="carte(m.code)!.note" class="source">{{ carte(m.code)!.note }}</p>
          </template>
          <p v-else-if="m.code === 'G8'" class="source">Registre d'événements, sans série courte&nbsp;: chaque recours est
            daté et lié à son compte rendu. <NuxtLink :to="pageDe(m.code)">Voir les recours</NuxtLink>.</p>
          <p v-else class="source">Pas de série courte pour cet indicateur&nbsp;: plusieurs familles de termes, chacune
            sur sa page. <NuxtLink :to="pageDe(m.code)">Voir les familles</NuxtLink>.</p>
        </article>
      </div>
    </section>

    <CommentLire>
      <li>Les séries sont regroupées par ce qu'elles mesurent&nbsp;: l'usage que le Gouvernement fait d'une procédure,
        ou l'activité d'un contre-pouvoir. Les séries au sens ambigu le disent.</li>
      <li>Les axes partent de zéro. Les législatures n'ont pas toutes la même durée (de 2 à 5 ans)&nbsp;: un nombre par
        législature se compare avec prudence. Les périodes en cours ou incomplètes sont signalées.</li>
      <li>La méthode de chaque série est sur la page de l'indicateur, en cliquant sur son titre.</li>
    </CommentLire>
  </div>
</template>

<style scoped>
.sommaire ol { display: flex; flex-wrap: wrap; gap: .3rem 1.4rem; padding-left: 1.2rem; }
.etage { margin-top: 2rem; }
.texte-etage { max-width: 50rem; }
.cartes { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr)); gap: 1rem; }
.carte { border: 1px solid var(--bordure); border-radius: .4rem; padding: .6rem 1rem; min-width: 0; }
.carte h3 { font-size: 1.05rem; margin: 0 0 .3rem; }
.sens { margin: 0 0 .3rem; color: var(--encre-douce); font-size: .95rem; }
.limites { margin: 0 0 .6rem; font-size: .95rem; }
.limites dt { font-weight: 600; margin-top: .3rem; }
.limites dd { margin: 0; }
.limites dd::first-letter { text-transform: uppercase; }
.mesure { font-size: .95rem; color: var(--encre-douce); margin: .4rem 0 0; }
</style>
