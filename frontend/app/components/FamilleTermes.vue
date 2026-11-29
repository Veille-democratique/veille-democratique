<script setup lang="ts">
// Une famille de termes (L6) : parts de chaque terme par année, emplois pour un million de mots, tableau sourcé.
// Bloc de la page de chaque famille (audit des pages Débats, réponse 3 du porteur du 27/11/2026 : vue d'ensemble et
// une page par famille), repris de l'ancienne page qui empilait les sept familles.
import type { CouleurDonnee } from '~/composables/useObservatoire'
import type { FamilleL6 as Famille, TermeL6 as Terme } from '~/utils/listes'

const props = defineProps<{ f: Famille; seuilFamille: number; seuilTerme: number }>()
const { lien } = useChambre()
const n = (x: number) => x.toLocaleString('fr-FR')
// Nombres reliés aux extraits de la fiche d'expression, filtrés (relecture œil neuf du 22/11/2026)
const versFiche = (slug: string, annee?: number) => lien(`/indicateurs/listes-de-mots/expressions/${slug}`, { classe: 'emploi', ...(annee ? { annee } : {}) }, '#extraits')
// Tableau : le total d'un terme sans aucune part s'écrit comme ses années, entre parenthèses sur la première ligne
const sansPart = (t: Terme) => t.par_annee.every(a => a.part === null)
const part = (x: number) => `${x.toLocaleString('fr-FR', { maximumFractionDigits: 0 })} %`
// Part du Gouvernement dans les emplois du terme (étape 2 b du plan du 25/11/2026) : même seuil que les parts annuelles
// (au moins 20 emplois sur la période), sinon nombre seul ; le nombre mène aux extraits du Gouvernement
const partGouv = (c: { emploi: number; gouvernement: number }, seuil: number) => c.emploi >= seuil ? part(100 * c.gouvernement / c.emploi) : null
const versGouv = (slug: string) => lien(`/indicateurs/listes-de-mots/expressions/${slug}`, { classe: 'emploi', orateur: 'gouvernement' }, '#extraits')
// Graphique (décision du porteur du 19/11/2026) : années où les parts sont données ; une couleur par terme dans
// l'ordre de la famille (au plus six termes ont des parts), « autres termes » en gris pour les termes sans part
const COULEURS = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'cat6'] as const
const avecPart = (t: Terme) => t.par_annee.some(a => a.part !== null)
const couleur = (t: Terme) => avecPart(t) ? COULEURS[props.f.termes.filter(avecPart).indexOf(t)] ?? 'autres' : 'autres'
const graphique = (f: Famille) => {
  const termes = f.termes.filter(avecPart).slice(0, COULEURS.length)
  const annees = f.par_annee.map(a => a.annee).filter(an => termes.some(t => t.par_annee.find(x => x.annee === an)?.part != null))
  const valeur = (t: Terme, an: number) => Math.round(10 * (t.par_annee.find(x => x.annee === an)?.part ?? 0)) / 10
  const series: { nom: string; valeurs: number[]; couleur: CouleurDonnee; inerte?: boolean }[] = termes.map((t, i) => ({ nom: t.expression, valeurs: annees.map(an => valeur(t, an)), couleur: COULEURS[i]! }))
  // « autres termes » : emplois des termes sans part, rapportés aux emplois de la famille (pas un reste d'arrondi)
  const sans = f.termes.filter(t => !termes.includes(t))
  const autres = annees.map((an) => {
    const total = f.par_annee.find(a => a.annee === an)?.emploi ?? 0
    const n = sans.reduce((s, t) => s + (t.par_annee.find(x => x.annee === an)?.emploi ?? 0), 0)
    return total ? Math.round(1000 * n / total) / 10 : 0
  })
  if (autres.some(x => x > 0)) series.push({ nom: 'autres termes', valeurs: autres, couleur: 'autres', inerte: true })
  const sansPart = f.par_annee.map(a => a.annee).filter(an => !annees.includes(an))
  // Volumes (relecture du porteur du 20/11/2026) : une part qui baisse peut aller avec un emploi qui monte. Courbes
  // des emplois de chaque terme pour un million de mots prononcés dans l'année (calcul de l'API), toutes les années
  // (pas de seuil pour un taux annuel calculé sur des millions de mots), mêmes couleurs que les parts
  const toutes = f.par_annee.map(a => a.annee)
  const taux = (t: Terme, an: number) => t.par_annee.find(x => x.annee === an)?.par_million ?? 0
  const volumes: typeof series = termes.map((t, i) => ({ nom: t.expression, valeurs: toutes.map(an => taux(t, an)), couleur: COULEURS[i]! }))
  const mots = (an: number) => f.par_annee.find(a => a.annee === an)?.mots ?? 0
  const autresN = toutes.map((an) => {
    const m = mots(an)
    return m ? Math.round(100 * 1e6 * sans.reduce((s, t) => s + (t.par_annee.find(x => x.annee === an)?.emploi ?? 0), 0) / m) / 100 : 0
  })
  if (autresN.some(x => x > 0)) volumes.push({ nom: 'autres termes', valeurs: autresN, couleur: 'autres', inerte: true })
  return { annees, series, sansPart, toutes, volumes }
}
const g = computed(() => graphique(props.f))
// Clic sur une barre ou un point : page du terme (demande du porteur du 21/11/2026) ; « autres termes » ne mène nulle part
const versTerme = (nom: string) => {
  const t = props.f.termes.find(x => x.expression === nom)
  if (t) navigateTo(lien(`/indicateurs/listes-de-mots/expressions/${t.slug}`))
}
</script>

<template>
  <div>
  <template v-if="g.annees.length">
    <ul class="legende" aria-hidden="true">
      <li v-for="x in g.series" :key="x.nom" :class="`serie-${x.couleur}`"><span class="pastille-serie" />{{ x.nom }}</li>
    </ul>
    <p class="invite">Cliquez sur une barre ou un point pour voir la trajectoire du terme&nbsp;: premier emploi,
      comptes et tous ses extraits.</p>
    <GraphiqueBarres pourcent toutes-etiquettes sans-legende cliquable @choisir-serie="versTerme($event)" :titre="`Famille « ${f.famille} » : part de chaque terme dans les emplois de l'année`"
      :categories="g.annees.map(String)" :series="g.series" />
    <ActionsGraphique :tableau="`#tableau-${f.slug}`" methode="/methodologie#indicateur-familles-de-termes" />
    <p class="source fin-graphique">Part de chaque terme dans les emplois de la famille, année par année<template
      v-if="g.sansPart.length">&nbsp;; sans {{ g.sansPart.join(', ') }}, années de moins de
      {{ seuilFamille }} emplois</template>. «&nbsp;Autres termes&nbsp;»&nbsp;: termes de moins de {{ seuilTerme }}
      emplois sur toute la période. Couleurs attribuées dans l'ordre des termes, sans rapport avec les partis.</p>
    <h2 :id="`volumes-${f.slug}`">Emplois de chaque terme pour un million de mots, par année</h2>
    <GraphiqueBarres courbes :decimales="1" toutes-etiquettes sans-legende cliquable @choisir-serie="versTerme($event)"
      :titre="`Famille « ${f.famille} » : emplois de chaque terme pour un million de mots prononcés en séance, par année`"
      :categories="g.toutes.map(String)" :series="g.volumes" />
    <ActionsGraphique :tableau="`#tableau-${f.slug}`" methode="/methodologie#indicateur-familles-de-termes" />
    <p class="source fin-graphique">Emplois de chaque terme pour un million de mots prononcés en séance dans l'année, toutes les
      années&nbsp;: une part qui baisse peut aller avec un emploi plus fréquent. Mêmes couleurs que le graphique des
      parts&nbsp;; volume de parole mesuré sur les comptes rendus (<NuxtLink to="/methodologie/listes-de-mots#volume">mots
      témoins</NuxtLink>).</p>
  </template>
  <p v-else class="source">Pas de graphique&nbsp;: la famille n'atteint {{ seuilFamille }} emplois dans aucune année.</p>
  <TableauDefilant :id="`tableau-${f.slug}`" class="figee" :libelle="`Famille ${f.famille}`">
    <caption>Famille «&nbsp;{{ f.famille }}&nbsp;»&nbsp;: part de chaque terme dans les emplois de l'année et, dessous, nombre d'emplois
      (nombre seul, entre parenthèses, quand la part n'est pas calculée)&nbsp;; puis part des emplois du terme prononcés
      par un membre du Gouvernement, et nombre de séances où il est employé
      <span class="invite invite-tableau">Cliquez sur un terme pour en voir la trajectoire&nbsp;: premier emploi,
        comptes et tous ses extraits.</span></caption>
    <thead><tr><th>Terme</th><th v-for="a in f.par_annee" :key="a.annee" class="nombre">{{ a.annee }}</th><th class="nombre">Total</th>
      <th class="nombre">dont Gouvernement</th><th class="nombre">Séances</th></tr></thead>
    <tbody>
      <tr v-for="t in f.termes" :key="t.slug">
        <td :class="g.annees.length ? `serie-${couleur(t)}` : ''"><span class="terme"><span v-if="g.annees.length" class="pastille-serie" aria-hidden="true" /><NuxtLink :to="lien(`/indicateurs/listes-de-mots/expressions/${t.slug}`)">{{ t.expression }}</NuxtLink></span></td>
        <td v-for="a in t.par_annee" :key="a.annee" class="nombre"><span v-if="a.part === null" class="effectif">(<LienNombre :n="a.emploi" :to="versFiche(t.slug, a.annee)" />)</span><template v-else>{{ part(a.part) }}<span class="effectif nombre-sous"><LienNombre :n="a.emploi" :to="versFiche(t.slug, a.annee)" /></span></template></td>
        <td class="nombre"><span v-if="sansPart(t)" class="effectif">(<LienNombre :n="t.emploi" :to="versFiche(t.slug)" />)</span><template v-else>&nbsp;<span
          class="effectif nombre-sous"><LienNombre :n="t.emploi" :to="versFiche(t.slug)" /></span></template></td>
        <td class="nombre"><span v-if="partGouv(t, seuilTerme) === null" class="effectif">(<LienNombre :n="t.gouvernement" :to="versGouv(t.slug)" />)</span><template
          v-else>{{ partGouv(t, seuilTerme) }}<span class="effectif nombre-sous"><LienNombre :n="t.gouvernement" :to="versGouv(t.slug)" /></span></template></td>
        <td class="nombre">{{ n(t.seances) }}</td>
      </tr>
    </tbody>
    <tfoot><tr><th scope="row">Emplois de la famille</th><td v-for="a in f.par_annee" :key="a.annee" class="nombre">{{ n(a.emploi) }}</td>
      <td class="nombre">{{ n(f.emploi) }}</td>
      <td class="nombre">{{ partGouv(f, seuilTerme) ?? '' }}<span class="effectif nombre-sous">{{ n(f.gouvernement) }}</span></td>
      <td class="nombre">{{ n(f.seances) }}</td></tr></tfoot>
  </TableauDefilant>
  </div>
</template>

<style scoped>
.terme { display: inline-flex; gap: .35rem; align-items: baseline; }
.terme .pastille-serie { margin-right: 0; flex: none; }
.legende { display: flex; flex-wrap: wrap; gap: .2rem 1rem; list-style: none; padding: 0; margin: .6rem 0 0; font-size: .9rem; }
.fin-graphique { margin-bottom: 2.5rem; }
.invite-tableau { display: block; font-weight: normal; }
.nombre-sous { display: block; font-size: .8rem; }
</style>
