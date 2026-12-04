<script setup lang="ts">
// L7 : comptes par législature (emplois, mises à distance, Gouvernement) et tous les extraits ; ni série, ni taux,
// ni L4 (effectifs trop faibles ; définitions, § 7 bis, décision du porteur du 19/11/2026). Sénat (jalon 5) :
// comptes par année, au choix du lecteur, jamais additionnés à ceux de l'Assemblée.
import { CLASSES, etatRelecture, type Comptes, type Contexte, type ExpressionResume, type ParAnnee, type ParGroupe, type ParLegislature } from '~/utils/listes'

type L7 = Contexte & Comptes & { par_groupe?: ParGroupe[] | null; par_legislature: ParLegislature[]; par_annee_orateurs: ParAnnee[]; expressions: ExpressionResume[] }
const { senat, requete, t, lien } = useChambre()
const { data, error } = await useFetch<L7>('/api/listes/disqualifier-les-arbitres', {
  key: computed(() => `listes-l7-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
// Extraits sur leur page (audit des pages Débats, réponse 4 du porteur du 27/11/2026) : chaque nombre y mène filtré
const EXTRAITS = '/indicateurs/listes-de-mots/disqualifier-les-arbitres/extraits'
const { versPageExtraits } = useFiltresExtraits()
const versExtraits = versPageExtraits(EXTRAITS)
const occurrencesTotal = computed(() => data.value ? CLASSES.reduce((t, c) => t + (data.value![c] ?? 0), 0) : 0)
// Sénat : pas de colonne par législature, le total seul (les années sont sur la page de chaque expression)
const legs = computed(() => senat.value ? [] : (data.value?.par_legislature ?? []).map(x => x.legislature))
const cellule = (e: ExpressionResume, leg: number) => e.par_legislature.find(x => x.legislature === leg)
// Ligne « Total » (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const totalExpr = (e: ExpressionResume, x: 'emploi' | 'mise_a_distance') => e.par_legislature.reduce((t, c) => t + (c[x] ?? 0), 0)

useSeoMeta({
  title: () => senat.value ? 'Disqualifier les arbitres (Sénat)' : 'Disqualifier les arbitres',
  description: () => senat.value
    ? 'Expressions qui disqualifient les juges, le Conseil constitutionnel ou les élections, dans les débats du Sénat depuis 2017 : comptes par année et tous les extraits classés.'
    : "Expressions qui disqualifient les juges, le Conseil constitutionnel ou les élections, dans les débats de l'Assemblée nationale depuis 2017 : comptes par législature et tous les extraits classés.",
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Disqualifier les arbitres" />
    <EnTeteListe titre="Disqualifier les arbitres" :date="data.import">
      Depuis juin 2017, les expressions qui présentent les juges, les juridictions ou les élections françaises comme
      illégitimes («&nbsp;gouvernement des juges&nbsp;», «&nbsp;juges politisés&nbsp;», «&nbsp;hold-up
      électoral&nbsp;»…) ont été employées <strong>{{ data.emploi }}</strong> fois dans {{ t.hemicycle }}, dont
      {{ data.gouvernement ? data.gouvernement : 'aucune' }} par un membre du Gouvernement, et mises à distance
      {{ data.mise_a_distance }} fois.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque passage est classé par un modèle
      d'intelligence artificielle, puis tous ont été relus une seconde fois par une IA
      ({{ etatRelecture(data.relecture?.['L7']) }})&nbsp;; les désaccords sont corrigés et signalés sur l'extrait.
      <NuxtLink to="/methodologie/listes-de-mots">Méthode</NuxtLink>.</template>
      <template #comment-lire>
      <li>Emploi&nbsp;: l'orateur reprend l'expression à son compte. Mise à distance&nbsp;: il la cite pour la
        critiquer ou l'attribuer à d'autres. Les deux ne s'additionnent jamais.</li>
      <li>Seuls comptent les juges, juridictions et élections françaises (ou européennes, pour la France).</li>
      <li v-if="senat">Effectifs trop faibles pour une série&nbsp;: comptes par année, sans taux.</li>
      <li v-else>Effectifs trop faibles pour une série&nbsp;: comptes par législature seulement.</li>
      <li v-if="senat">Le Sénat ne marque pas les interruptions dans ses comptes rendus&nbsp;: une interjection depuis
        les bancs est comptée avec les sénateurs.</li>
      <li>Les chiffres de l'Assemblée et du Sénat ne s'additionnent pas&nbsp;: chaque chambre a son propre volume de parole.</li>
      <li>Les comptes ne valent que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</li>
    </template>
    </EnTeteListe>
    <MesureIndicateur code="D2" />

    <!-- Gabarit A de l'audit des pages Débats (27/11/2026) : le phénomène d'abord, la fiabilité ensuite -->
    <h2 id="emplois">Emplois {{ senat ? 'par année' : 'par législature' }}</h2>
    <p class="source">Pas de série ni de taux pour un million de mots&nbsp;: les effectifs sont trop faibles. Les comptes
      sont donnés {{ senat ? 'par année' : 'par législature' }}&nbsp;; chaque nombre mène à ses extraits.</p>
    <TableauLegislatureListes :titre="`Disqualifier les arbitres, ${senat ? 'Sénat, par année' : 'par législature'}`"
      :par-legislature="data.par_legislature" :par-annee="data.par_annee_orateurs" :vers="versExtraits" />

    <EmploisParGroupe v-if="!senat && data.par_groupe" :lignes="data.par_groupe" titre="Disqualifier les arbitres, emplois par groupe" />

    <h2>Par expression</h2>
    <p class="invite">Cliquez sur une expression pour voir sa trajectoire&nbsp;: premier emploi, comptes et tous ses
      extraits.</p>
    <TableauDefilant class="figee" libelle="Disqualifier les arbitres, par expression">
      <caption>Emplois par expression{{ senat ? '' : ' et par législature' }} (mises à distance entre parenthèses), premier emploi</caption>
      <thead><tr><th>Expression</th><th v-for="l in legs" :key="l" class="nombre">{{ l }}e</th>
        <th class="nombre">Total</th><th>Premier emploi</th><th>Premier emploi par le Gouvernement</th></tr></thead>
      <tbody>
        <tr v-for="e in data.expressions" :key="e.slug">
          <td><NuxtLink :to="lien(`/indicateurs/listes-de-mots/expressions/${e.slug}`)">{{ e.expression }}</NuxtLink></td>
          <td v-for="l in legs" :key="l" class="nombre">
            <LienNombre :n="cellule(e, l)?.emploi ?? 0" :to="versExtraits({ classe: 'emploi', leg: l, expr: e.slug })" />{{ ' ' }}<span class="effectif">(<LienNombre :n="cellule(e, l)?.mise_a_distance ?? 0" :to="versExtraits({ classe: 'mise_a_distance', leg: l, expr: e.slug })" />)</span></td>
          <td class="nombre"><strong><LienNombre :n="totalExpr(e, 'emploi')" :to="versExtraits({ classe: 'emploi', expr: e.slug })" /></strong>{{ ' ' }}<span class="effectif">(<LienNombre :n="totalExpr(e, 'mise_a_distance')" :to="versExtraits({ classe: 'mise_a_distance', expr: e.slug })" />)</span></td>
          <td><PremierEmploi :p="e.premier_emploi" court /></td>
          <td><PremierEmploi :p="e.premier_emploi_gouvernement" court /></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <GraphiqueClasses titre="Fiabilité du classement : occurrences par classe" sujet="Disqualifier les arbitres"
      :comptes="data" :par-legislature="data.par_legislature"
      :par-annee="senat ? data.par_annee_orateurs : null" tableau="#par-legislature" methode="/methodologie#indicateur-disqualifier-les-arbitres"
      extraits="/indicateurs/listes-de-mots/disqualifier-les-arbitres/extraits" />
    <LienExtraits liste="disqualifier-les-arbitres" :total="occurrencesTotal" />
    <PiedListes :contexte="data" />
  </div>
</template>
