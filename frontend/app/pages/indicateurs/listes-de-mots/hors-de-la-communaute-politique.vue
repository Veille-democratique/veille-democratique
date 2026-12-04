<script setup lang="ts">
// L8 a : graphique commun des listes (classes, législatures, années ; porteur, 21/11/2026), puis taux par année pour
// la liste entière (emplois, taux pour un million de mots empilé par législature, L4, Gouvernement ; années de
// changement de législature en deux lignes du tableau), par législature pour chaque expression (décisions du porteur du 19/11/2026).
// Sénat (jalon 5) : mêmes taux, propres au Sénat (ses mots), une ligne par année, jamais additionnés à l'Assemblée.
import type { CouleurDonnee } from '~/composables/useObservatoire'
import { CLASSES, etatRelecture, type Comptes, type Contexte, type ExpressionResume, type ParAnnee, type ParGroupe, type ParLegislature } from '~/utils/listes'

interface Annee extends Comptes {
  annee: number; legislature: number | null; mots: number; emplois_par_million: number | null
  mises_a_distance_par_million: number | null; groupes: number
}
type L8a = Contexte & Comptes & { par_groupe?: ParGroupe[] | null;
  par_legislature: ParLegislature[]; par_annee: Annee[]; par_annee_orateurs: ParAnnee[]; expressions: ExpressionResume[]
}
const { senat, requete, t, lien } = useChambre()
const { data, error } = await useFetch<L8a>('/api/listes/hors-de-la-communaute-politique', {
  key: computed(() => `listes-l8a-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
const annees = computed(() => data.value?.par_annee ?? [])
const sommeAnnees = (x: 'emploi' | 'gouvernement' | 'interruptions' | 'mise_a_distance') => annees.value.reduce((t, a) => t + (a[x] ?? 0), 0)
const doubles = computed(() => [...new Set(annees.value.map(a => a.annee).filter((a, i, t) => t.indexOf(a) !== i))])
const taux = (x: number | null) => x === null ? '—' : x.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
// Une barre par année, empilée par législature (porteur, 21/11/2026) : chaque bloc rapporte les emplois de la
// législature aux mots de toute l'année, si bien que les blocs s'additionnent au taux de l'année. Les taux propres à
// chaque moitié d'année (quelques mois de séance) ne sont plus montrés : petits dénominateurs, peu comparables.
const motsAnnee = computed(() => {
  const m = new Map<number, number>()
  for (const a of annees.value) m.set(a.annee, (m.get(a.annee) ?? 0) + a.mots)
  return m
})
const parMillion = (n: number, annee: number) => {
  const m = motsAnnee.value.get(annee) ?? 0
  return m ? Math.round(n / m * 1e7) / 10 : null
}
const listeAnnees = computed(() => [...motsAnnee.value.keys()])
const COULEURS_LEG: CouleurDonnee[] = ['cat1', 'cat3', 'cat4', 'cat5', 'cat6']
const seriesTaux = computed(() => [...new Set(annees.value.map(a => a.legislature))].map((leg, i) => ({
  nom: leg === null ? 'Sénat' : `${leg}e législature`, couleur: COULEURS_LEG[i % COULEURS_LEG.length],
  valeurs: listeAnnees.value.map(y => {
    const a = annees.value.find(x => x.annee === y && x.legislature === leg)
    return a ? parMillion(a.emploi, y) : null
  }),
})))
// Sénat : le total seul par expression (les années sont sur la page de chaque expression)
const legs = computed(() => senat.value ? [] : (data.value?.par_legislature ?? []).map(x => x.legislature))
// Nombres reliés aux extraits de la fiche d'expression, filtrés (relecture œil neuf du 22/11/2026)
const versFiche = (slug: string, query: Record<string, string | number>) => lien(`/indicateurs/listes-de-mots/expressions/${slug}`, query, '#extraits')
const cellule = (e: ExpressionResume, leg: number) => e.par_legislature.find(x => x.legislature === leg)
// Ligne « Total » (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const totalExpr = (e: ExpressionResume, x: 'emploi' | 'mise_a_distance') => e.par_legislature.reduce((t, c) => t + (c[x] ?? 0), 0)

// Extraits sur leur page (audit des pages Débats, réponse 4 du porteur du 27/11/2026)
const occurrencesTotal = computed(() => data.value ? CLASSES.reduce((t, c) => t + (data.value![c] ?? 0), 0) : 0)

useSeoMeta({
  title: () => senat.value ? 'Hors de la communauté politique (Sénat)' : 'Hors de la communauté politique',
  description: () => senat.value
    ? "Expressions qui présentent un adversaire comme étranger ou hostile à la nation ou à la République (« anti-France », « ennemis de l'intérieur », « parti de l'étranger »…), dans les débats du Sénat depuis 2017."
    : "Expressions qui présentent un adversaire comme étranger ou hostile à la nation ou à la République (« anti-France », « ennemis de l'intérieur », « parti de l'étranger »…), dans les débats de l'Assemblée nationale depuis 2017.",
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Hors de la communauté politique" />
    <EnTeteListe titre="Hors de la communauté politique" :date="data.import">
      Depuis juin 2017, les expressions qui présentent un adversaire comme étranger ou hostile à la nation ou à la
      République («&nbsp;anti-France&nbsp;», «&nbsp;ennemis de l'intérieur&nbsp;», «&nbsp;parti de
      l'étranger&nbsp;»…) ont été employées <strong>{{ data.emploi.toLocaleString('fr-FR') }}</strong> fois dans
      {{ t.hemicycle }}, dont {{ data.gouvernement }} par un membre du Gouvernement, et mises à distance
      {{ data.mise_a_distance }} fois.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque passage est classé par un modèle
      d'intelligence artificielle, puis tous les emplois ont été relus une seconde fois par une IA
      ({{ etatRelecture(data.relecture?.['L8 a'], 'emploi') }})&nbsp;; les erreurs (surtout des désignations dénoncées
      comptées comme emplois) sont corrigées et signalées sur chaque extrait. Une seconde sous-liste, les comparaisons
      avec un régime autoritaire, est écartée&nbsp;: son classement n'est pas assez fiable.
      <NuxtLink to="/methodologie/listes-de-mots#i8b">Pourquoi</NuxtLink>.</template>
      <template #comment-lire>
      <li>Emploi&nbsp;: l'orateur reprend l'expression à son compte. Mise à distance&nbsp;: il la cite pour la
        critiquer ou l'attribuer à d'autres. Les deux ne s'additionnent jamais.</li>
      <li>Le taux pour un million de mots se compare d'une année à l'autre&nbsp;; le nombre d'emplois, non, car les
        années n'ont pas toutes le même nombre de séances.</li>
      <li v-if="senat">Le Sénat ne marque pas les interruptions dans ses comptes rendus&nbsp;: une interjection depuis
        les bancs est comptée avec les sénateurs.</li>
      <li>Les chiffres de l'Assemblée et du Sénat ne s'additionnent pas&nbsp;: chaque taux est rapporté aux mots de sa chambre.</li>
      <li>Le choix des expressions est en partie arbitraire&nbsp;: chacune est inscrite et datée au registre avant d'être comptée.</li>
      <li v-if="!senat">Réaction de la salle après ces expressions (applaudissements, protestations)&nbsp;:
        <NuxtLink to="/indicateurs/listes-de-mots/reception">réception en séance</NuxtLink>.</li>
      <li>Les comptes ne valent que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</li>
    </template>
    </EnTeteListe>
    <MesureIndicateur code="D3" />

    <!-- Gabarit A de l'audit des pages Débats (27/11/2026) : le phénomène d'abord, la fiabilité ensuite -->
    <h2 id="emplois">Emplois pour un million de mots, par année</h2>
    <GraphiqueBarres :titre="senat ? 'Emplois de la liste pour un million de mots prononcés en séance au Sénat, par année' : 'Emplois de la liste pour un million de mots prononcés en séance, par année et par législature'"
      toutes-etiquettes :decimales="1" :categories="listeAnnees.map(String)" :series="seriesTaux" :sans-legende="senat" />
    <p v-if="senat" class="source">Une barre par année. Le taux est calculé sur les mots prononcés en séance au Sénat,
      jamais additionné à celui de l'Assemblée. 2017 commence le 21 juin et {{ listeAnnees.at(-1) }} est en
      cours&nbsp;: le taux reste comparable, le compte non.</p>
    <p v-else class="source">Une barre par année, une couleur par législature. Le taux est calculé sur les mots de toute
      l'année&nbsp;: en {{ doubles.join(' et ') }}, années de changement de législature, les deux blocs s'additionnent au
      taux de l'année. {{ listeAnnees[0] }} commence en juin et {{ listeAnnees.at(-1) }} est en cours&nbsp;: le taux reste
      comparable, le compte non.</p>
    <ActionsGraphique tableau="#donnees" methode="/methodologie/listes-de-mots#indicateurs" />
    <TableauDefilant class="figee" id="donnees" libelle="Hors de la communauté politique, par année">
      <caption>Par année&nbsp;: emplois, taux pour un million de mots, nombre de groupes et Gouvernement</caption>
      <thead><tr><th>Année</th><th v-if="!senat">Législature</th><th class="nombre">Emplois</th><th class="nombre">pour 1 M de mots</th>
        <th class="nombre">Groupes</th><th class="nombre">Gouvernement</th><th v-if="!senat" class="nombre">Interruptions</th>
        <th class="nombre">Mises à distance</th><th class="nombre">pour 1 M de mots</th></tr></thead>
      <tbody>
        <tr v-for="a in annees" :key="`${a.annee}-${a.legislature}`">
          <td>{{ a.annee }}</td><td v-if="!senat">{{ a.legislature }}e</td><td class="nombre">{{ a.emploi }}</td>
          <td class="nombre">{{ taux(parMillion(a.emploi, a.annee)) }}</td><td class="nombre">{{ a.groupes }}</td>
          <td class="nombre">{{ a.gouvernement }}</td><td v-if="!senat" class="nombre">{{ a.interruptions }}</td>
          <td class="nombre">{{ a.mise_a_distance }}</td><td class="nombre">{{ taux(parMillion(a.mise_a_distance, a.annee)) }}</td>
        </tr>
      </tbody>
      <tfoot v-if="annees.length > 1"><tr><th scope="row" :colspan="senat ? 1 : 2">Total</th>
        <td class="nombre">{{ sommeAnnees('emploi') }}</td><td class="nombre">—</td><td class="nombre">—</td>
        <td class="nombre">{{ sommeAnnees('gouvernement') }}</td><td v-if="!senat" class="nombre">{{ sommeAnnees('interruptions') }}</td>
        <td class="nombre">{{ sommeAnnees('mise_a_distance') }}</td><td class="nombre">—</td></tr></tfoot>
    </TableauDefilant>
    <p v-if="senat" class="source">Groupes&nbsp;: nombre de groupes politiques dont au moins un sénateur a employé une
      expression de la liste dans l'année&nbsp;; un groupe renommé compte comme le groupe qu'il suit.
      Gouvernement&nbsp;: nombre d'emplois par un membre du Gouvernement. Taux&nbsp;: pour un million de mots prononcés
      au Sénat dans toute l'année. 2017 et l'année en cours sont incomplètes&nbsp;: le taux reste comparable, le compte
      non.</p>
    <p v-else class="source">Groupes&nbsp;: nombre de groupes politiques dont au moins un député a employé une expression de
      la liste dans l'année (groupes nommés&nbsp;: tableau par groupe ci-dessous)&nbsp;; un groupe renommé compte comme le groupe qu'il suit, et les années de
      changement de législature sont données en deux lignes. Gouvernement&nbsp;: nombre d'emplois par un membre du
      Gouvernement. Taux&nbsp;: pour un million de mots prononcés dans toute l'année, comme le graphique&nbsp;; les deux
      lignes d'une année de changement de législature s'additionnent. 2017 et l'année en cours sont incomplètes&nbsp;: le
      taux reste comparable, le compte non.</p>

    <EmploisParGroupe v-if="!senat && data.par_groupe" :lignes="data.par_groupe" titre="Hors de la communauté politique, emplois par groupe" />

    <h2 id="par-expression">Par expression</h2>
    <p class="invite">Cliquez sur une expression pour voir sa trajectoire&nbsp;: premier emploi, comptes et tous ses
      extraits.</p>
    <TableauDefilant class="figee" libelle="Hors de la communauté politique, par expression">
      <caption>Emplois par expression{{ senat ? '' : ' et par législature' }} (mises à distance entre parenthèses), séances où l'expression est employée, premier emploi</caption>
      <thead><tr><th>Expression</th><th v-for="l in legs" :key="l" class="nombre">{{ l }}e</th>
        <th class="nombre">Total</th><th class="nombre">Séances</th><th>Premier emploi</th><th>Premier emploi par le Gouvernement</th></tr></thead>
      <tbody>
        <tr v-for="e in data.expressions" :key="e.slug">
          <td><NuxtLink :to="lien(`/indicateurs/listes-de-mots/expressions/${e.slug}`)">{{ e.expression }}</NuxtLink></td>
          <td v-for="l in legs" :key="l" class="nombre">
            <LienNombre :n="cellule(e, l)?.emploi ?? 0" :to="versFiche(e.slug, { classe: 'emploi', leg: l })" />{{ ' ' }}<span class="effectif">(<LienNombre :n="cellule(e, l)?.mise_a_distance ?? 0" :to="versFiche(e.slug, { classe: 'mise_a_distance', leg: l })" />)</span></td>
          <td class="nombre"><strong><LienNombre :n="totalExpr(e, 'emploi')" :to="versFiche(e.slug, { classe: 'emploi' })" /></strong>{{ ' ' }}<span class="effectif">(<LienNombre :n="totalExpr(e, 'mise_a_distance')" :to="versFiche(e.slug, { classe: 'mise_a_distance' })" />)</span></td>
          <td class="nombre">{{ e.seances }}</td>
          <td><PremierEmploi :p="e.premier_emploi" court /></td>
          <td><PremierEmploi :p="e.premier_emploi_gouvernement" court /></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Séances&nbsp;: nombre de séances différentes où l'expression est employée. Les extraits de chaque
      expression, avec leur classement, sont sur sa page.</p>

    <GraphiqueClasses titre="Fiabilité du classement : occurrences par classe"
      sujet="Hors de la communauté politique" :comptes="data" :par-legislature="data.par_legislature"
      :par-annee="data.par_annee_orateurs" tableau="#par-expression" methode="/methodologie#indicateur-hors-de-la-communaute-politique"
      extraits="/indicateurs/listes-de-mots/hors-de-la-communaute-politique/extraits" />
    <LienExtraits liste="hors-de-la-communaute-politique" :total="occurrencesTotal" />
    <PiedListes :contexte="data" />
  </div>
</template>
