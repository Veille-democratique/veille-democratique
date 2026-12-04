<script setup lang="ts">
// L9, cadres de la guerre et de l'exception (définitions § 5.3, décision du porteur du 26/11/2026) : même gabarit
// que L8 a (classes, taux par année, par expression), plus les domaines auxquels les cadres à case libre sont
// appliqués : domaines distincts par année, premier emploi de chaque domaine, et par le Gouvernement.
import type { CouleurDonnee } from '~/composables/useObservatoire'
import { CLASSES, type Comptes, type Contexte, type ExpressionResume, type ParAnnee, type ParGroupe, type ParLegislature, type PremierEmploi } from '~/utils/listes'

interface Annee extends Comptes {
  annee: number; legislature: number | null; mots: number; emplois_par_million: number | null
  mises_a_distance_par_million: number | null; groupes: number
}
interface Domaine { domaine: string; cadres: string[]; emplois: number; premier: PremierEmploi; gouvernement: PremierEmploi }
type L9 = Contexte & Comptes & { par_groupe?: ParGroupe[] | null;
  par_legislature: ParLegislature[]; par_annee: Annee[]; par_annee_orateurs: ParAnnee[]; expressions: ExpressionResume[]
  domaines_par_annee: { annee: number; domaines: number; nouveaux: number }[]; domaines: Domaine[]
}
const { senat, requete, t, lien } = useChambre()
const { data, error } = await useFetch<L9>('/api/listes/cadres-de-la-guerre-et-de-l-exception', {
  key: computed(() => `listes-l9-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
const n = (x: number) => x.toLocaleString('fr-FR')
const annees = computed(() => data.value?.par_annee ?? [])
const sommeAnnees = (x: 'emploi' | 'gouvernement' | 'interruptions' | 'mise_a_distance') => annees.value.reduce((s, a) => s + (a[x] ?? 0), 0)
const doubles = computed(() => [...new Set(annees.value.map(a => a.annee).filter((a, i, l) => l.indexOf(a) !== i))])
const taux = (x: number | null) => x === null ? '—' : x.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
// Taux par année, empilé par législature (même calcul que la page « Hors de la communauté politique »)
const motsAnnee = computed(() => {
  const m = new Map<number, number>()
  for (const a of annees.value) m.set(a.annee, (m.get(a.annee) ?? 0) + a.mots)
  return m
})
const parMillion = (k: number, annee: number) => {
  const m = motsAnnee.value.get(annee) ?? 0
  return m ? Math.round(k / m * 1e7) / 10 : null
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
const legs = computed(() => senat.value ? [] : (data.value?.par_legislature ?? []).map(x => x.legislature))
const versFiche = (slug: string, query: Record<string, string | number>) => lien(`/indicateurs/listes-de-mots/expressions/${slug}`, query, '#extraits')
const cellule = (e: ExpressionResume, leg: number) => e.par_legislature.find(x => x.legislature === leg)
const totalExpr = (e: ExpressionResume, x: 'emploi' | 'mise_a_distance') => e.par_legislature.reduce((s, c) => s + (c[x] ?? 0), 0)

// Domaines (cadres à case libre) : graphique et tableaux
const parAnneeDomaines = computed(() => data.value?.domaines_par_annee ?? [])
const seriesDomaines = computed(() => [{
  nom: 'Domaines distincts', couleur: 'cat1' as CouleurDonnee, valeurs: parAnneeDomaines.value.map(a => a.domaines),
}])
const domaines = computed(() => data.value?.domaines ?? [])
const domainesGouvernement = computed(() => domaines.value.filter(d => d.gouvernement).length)
const NOM_CADRE: Record<string, string> = { "état d'urgence + domaine": "état d'urgence", 'réarmement + domaine': 'réarmement' }
const nomCadre = (c: string) => NOM_CADRE[c] ?? c

// Extraits sur leur page (audit des pages Débats, réponse 4 du porteur du 27/11/2026)
const occurrencesTotal = computed(() => data.value ? CLASSES.reduce((t, c) => t + (data.value![c] ?? 0), 0) : 0)

useSeoMeta({
  title: () => senat.value ? "Cadres de la guerre et de l'exception (Sénat)" : "Cadres de la guerre et de l'exception",
  description: () => `Cadres de la guerre et de l'exception appliqués à la vie civile (« état d'urgence sociale », « réarmement démographique », « nous sommes en guerre », « union sacrée ») et nombre de domaines auxquels ils s'appliquent, dans les débats ${senat.value ? 'du Sénat' : "de l'Assemblée nationale"} depuis 2017.`,
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Cadres de la guerre et de l'exception" />
    <EnTeteListe titre="Cadres de la guerre et de l'exception" :date="data.import">
      Depuis juin 2017, des cadres de la guerre ou de l'exception appliqués à la vie civile («&nbsp;état d'urgence
      sociale&nbsp;», «&nbsp;réarmement démographique&nbsp;», «&nbsp;nous sommes en guerre&nbsp;», «&nbsp;union
      sacrée&nbsp;») ont été employés <strong>{{ n(data.emploi) }}</strong> fois dans {{ t.hemicycle }}, dont
      {{ n(data.gouvernement) }} par un membre du Gouvernement, et mis à distance {{ n(data.mise_a_distance) }} fois.
      «&nbsp;État d'urgence&nbsp;» et «&nbsp;réarmement&nbsp;» y ont été appliqués à
      <strong>{{ n(domaines.length) }}</strong> domaines différents.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque passage est classé par un modèle
      d'intelligence artificielle, qui écarte les emplois au sens propre (guerres armées, défense, état d'urgence de la
      loi de 1955 ou état d'urgence sanitaire). Sa fiabilité a été mesurée avant la publication, sur des passages
      classés à la main&nbsp;; deux cadres prévus ont été écartés parce que leur sens propre dominait.
      <NuxtLink to="/methodologie/listes-de-mots#v10">Mesure et cadres écartés</NuxtLink>.</template>
      <template #comment-lire>
      <li>Emploi&nbsp;: l'orateur reprend le cadre à son compte, pour un sujet civil. Mise à distance&nbsp;: il le cite
        pour le critiquer («&nbsp;arrêtez de dire que nous sommes en guerre&nbsp;»). Les deux ne s'additionnent jamais.</li>
      <li>Le nombre de domaines mesure l'extension du cadre à de nouveaux sujets, pas son approbation&nbsp;: un domaine
        compte dès qu'il est employé, par un orateur de n'importe quel bord.</li>
      <li>Le domaine est un mot, pas un sujet&nbsp;: deux mots voisins comptent pour deux domaines.</li>
      <li v-if="senat">Le Sénat ne marque pas les interruptions dans ses comptes rendus&nbsp;: une interjection depuis
        les bancs est comptée avec les sénateurs.</li>
      <li>Les chiffres de l'Assemblée et du Sénat ne s'additionnent pas&nbsp;: chaque taux est rapporté aux mots de sa chambre.</li>
      <li>Le choix des cadres est en partie arbitraire&nbsp;: chacun est inscrit et daté au registre avant d'être compté.</li>
      <li>Les comptes ne valent que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</li>
    </template>
    </EnTeteListe>
    <MesureIndicateur code="D5" />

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
    <TableauDefilant class="figee" id="donnees" libelle="Cadres de la guerre et de l'exception, par année">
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
    <p class="source">Groupes&nbsp;: nombre de groupes politiques dont au moins un {{ senat ? 'sénateur' : 'député' }} a
      employé un cadre de la liste dans l'année{{ senat ? '' : " (groupes nommés : tableau par groupe ci-dessous)" }}. Gouvernement&nbsp;: nombre d'emplois par un membre du
      Gouvernement. 2017 et l'année en cours sont incomplètes&nbsp;: le taux reste comparable, le compte non.</p>

    <EmploisParGroupe v-if="!senat && data.par_groupe" :lignes="data.par_groupe" titre="Cadres de la guerre et de l'exception, emplois par groupe" />

    <h2 id="par-cadre">Par cadre</h2>
    <p class="invite">Cliquez sur un cadre pour voir sa trajectoire&nbsp;: premier emploi, comptes et tous ses
      extraits.</p>
    <TableauDefilant class="figee" libelle="Cadres de la guerre et de l'exception, par cadre">
      <caption>Emplois par cadre{{ senat ? '' : ' et par législature' }} (mises à distance entre parenthèses), séances où le cadre est employé, premier emploi</caption>
      <thead><tr><th>Cadre</th><th v-for="l in legs" :key="l" class="nombre">{{ l }}e</th>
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
    <p class="source">Séances&nbsp;: nombre de séances différentes où le cadre est employé. Les extraits de chaque
      cadre, avec leur classement, sont sur sa page.</p>

    <h2 id="domaines">Domaines auxquels les cadres sont appliqués</h2>
    <p>«&nbsp;État d'urgence&nbsp;» et «&nbsp;réarmement&nbsp;» sont suivis d'un domaine («&nbsp;état d'urgence
      <em>sociale</em>&nbsp;», «&nbsp;réarmement <em>démographique</em>&nbsp;», «&nbsp;réarmement <em>de
      l'hôpital</em>&nbsp;»). Le domaine est le dernier mot de l'expression, lu par une règle fixe, sans
      interprétation. Seuls les emplois comptent.</p>
    <GraphiqueBarres titre="Nombre de domaines différents auxquels un cadre est appliqué, par année" toutes-etiquettes
      :decimales="0" :categories="parAnneeDomaines.map(a => String(a.annee))" :series="seriesDomaines" sans-legende />
    <p class="source">Une barre par année. Un domaine employé plusieurs fois dans l'année ne compte qu'une fois.
      {{ parAnneeDomaines[0]?.annee }} commence en juin et {{ parAnneeDomaines.at(-1)?.annee }} est en cours.</p>
    <ActionsGraphique tableau="#domaines-annee" methode="/methodologie/listes-de-mots#v10" />
    <TableauDefilant id="domaines-annee" libelle="Domaines par année">
      <caption>Par année&nbsp;: domaines différents, dont domaines employés pour la première fois</caption>
      <thead><tr><th>Année</th><th class="nombre">Domaines différents</th><th class="nombre">dont nouveaux</th></tr></thead>
      <tbody>
        <tr v-for="a in parAnneeDomaines" :key="a.annee">
          <td>{{ a.annee }}</td><td class="nombre">{{ a.domaines }}</td><td class="nombre">{{ a.nouveaux }}</td>
        </tr>
      </tbody>
      <tfoot v-if="parAnneeDomaines.length > 1"><tr><th scope="row">Depuis juin 2017</th>
        <td class="nombre">{{ domaines.length }}</td><td class="nombre">—</td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Nouveau&nbsp;: domaine dont c'est le premier emploi depuis juin 2017 dans {{ t.hemicycle }}. Les
      cadres ont été inscrits le 26 novembre 2026&nbsp;: les premiers emplois antérieurs sont retrouvés après coup.</p>

    <!-- Tableau de référence, replié (audit des pages Débats, 27/11/2026) -->
    <details class="reference">
      <summary>Les {{ domaines.length }} domaines, du premier employé au plus récent</summary>
    <TableauDefilant class="figee" libelle="Domaines, du premier employé au plus récent">
      <caption>Chaque domaine&nbsp;: cadre, emplois, premier emploi et premier emploi par un membre du Gouvernement
        ({{ domainesGouvernement }} domaines sur {{ domaines.length }} ont été employés au banc du Gouvernement)</caption>
      <thead><tr><th>Domaine</th><th>Cadre</th><th class="nombre">Emplois</th><th>Premier emploi</th>
        <th>Premier emploi par le Gouvernement</th></tr></thead>
      <tbody>
        <tr v-for="d in domaines" :key="d.domaine">
          <td>{{ d.domaine }}</td><td>{{ d.cadres.map(nomCadre).join(', ') }}</td><td class="nombre">{{ d.emplois }}</td>
          <td><PremierEmploi :p="d.premier" court /></td><td><PremierEmploi :p="d.gouvernement" court /></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Domaines rangés par date de premier emploi. La date mène au compte rendu de la séance. Un
      adjectif est ramené au masculin singulier («&nbsp;sociale&nbsp;» devient «&nbsp;social&nbsp;»)&nbsp;; un nom est
      gardé tel qu'il est écrit («&nbsp;réarmement de l'État&nbsp;» donne «&nbsp;état&nbsp;»).</p>
    </details>

    <GraphiqueClasses titre="Fiabilité du classement : occurrences par classe"
      sujet="Cadres de la guerre et de l'exception" :comptes="data" :par-legislature="data.par_legislature"
      :par-annee="data.par_annee_orateurs" tableau="#par-cadre" methode="/methodologie#indicateur-cadres-de-la-guerre-et-de-l-exception"
      extraits="/indicateurs/listes-de-mots/cadres-de-la-guerre-et-de-l-exception/extraits" />
    <LienExtraits liste="cadres-de-la-guerre-et-de-l-exception" :total="occurrencesTotal" />
    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
/* Tableau de référence des domaines, replié (audit des pages Débats, 27/11/2026) */
.reference { margin: 1rem 0; border: 1px solid var(--bordure); border-radius: .4rem; padding: .6rem 1rem; }
.reference summary { font-weight: 600; cursor: pointer; min-height: 1.75rem; }
.reference[open] summary { margin-bottom: .5rem; }
</style>
