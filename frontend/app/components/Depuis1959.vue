<script setup lang="ts">
// Section « Depuis 1959 » de la page C1 (contrôle des lois avant leur promulgation) : phase E du plan du
// 29/11/2026, docs/synthese/sources.md, fiche 7 ; réponses du porteur du 01/12/2026 (série des décisions DC sur
// l'issue, toute non-conformité ; ruptures de 1974 et 2010 marquées ; pas de réserves).
// Indicateur HC (backend/indicateurs/censures_dc.py) et liste /api/conseil-constitutionnel/depuis-1959
// (législatures 1 à 14). Filtres dans l'adresse, étiquettes retirables au-dessus de la liste (modèle : page G4).
import type { RouteLocationRaw } from 'vue-router'
import type { PointIntervalle } from '~/composables/useObservatoire'

interface DecisionH {
  numero: string; date: string; legislature: number; annee_parlementaire: string; nature: string; titre: string
  solution: string; censure: boolean; loi_numero: string; url: string
}

const { data: parAnnee, error: e1 } = await useIndicateur('HC', 'annee_parlementaire')
const { data: parLeg, error: e2 } = await useIndicateur('HC', 'legislature')
// nom de cache dans une constante (gitleaks, comme dans Depuis1958.vue)
const CACHE_DECISIONS = 'decisions-depuis-1959'
const { data: decisions, error: e3 } = await useFetch<DecisionH[]>('/api/conseil-constitutionnel/depuis-1959', { key: CACHE_DECISIONS })
exigerDonnees(e1, e2, e3)

const BASE = '/indicateurs/conseil-constitutionnel'
const ANNEES_LEG: Record<string, string> = {
  1: '1958-1962', 2: '1962-1967', 3: '1967-1968', 4: '1968-1973', 5: '1973-1978', 6: '1978-1981', 7: '1981-1986',
  8: '1986-1988', 9: '1988-1993', 10: '1993-1997', 11: '1997-2002', 12: '2002-2007', 13: '2007-2012',
  14: '2012-2017', 15: '2017-2022', 16: '2022-2024', 17: 'depuis 2024',
}
const DERNIERE_LISTE = 14 // ensuite, la liste de chaque législature est plus haut, dans sa page
const ordinal = (l: string) => (l === '1' ? '1re' : `${l}e`)
type R = typeof parAnnee.value
const n = (r: R, p: string, v: string) => r?.valeurs.find(x => x.periode === p && x.ventilation === v)?.numerateur ?? 0
const incomplet = (r: R, p: string) => !!r?.valeurs.find(x => x.periode === p)?.incomplet

// Toutes les années parlementaires de 1958-1959 à la dernière calculée, même sans décision (axe régulier)
const annees = computed(() => {
  const fin = Math.max(1958, ...(parAnnee.value?.valeurs ?? []).map(x => Number(x.periode.slice(0, 4))))
  return Array.from({ length: fin - 1958 + 1 }, (_, i) => `${1958 + i}-${1959 + i}`)
})
const legislatures = Object.keys(ANNEES_LEG)
const seriesAnnees = computed(() => [
  { nom: 'Censurées au moins en partie', couleur: 'nc_partielle' as const,
    valeurs: annees.value.map(a => n(parAnnee.value, a, 'censures_lois_ordinaires')) },
  { nom: 'Sans censure', couleur: 'conformite' as const,
    valeurs: annees.value.map(a => n(parAnnee.value, a, 'decisions_lois_ordinaires') - n(parAnnee.value, a, 'censures_lois_ordinaires')) },
])
// 29/10/1974 : année 1974-1975 ; 01/03/2010 : année 2009-2010
const REPERES = [{ categorie: '1974-1975', libelle: 'Saisine par 60 parlementaires' }, { categorie: '2009-2010', libelle: 'QPC' }]

const point = (l: string, v: string): PointIntervalle | null => pointPart(parLeg.value, l, v)
const seriesParts = computed(() => [
  { nom: 'lois ordinaires examinées', couleur: 'principale' as const, points: legislatures.map(l => point(l, 'part_censure_ordinaires')) },
  { nom: 'lois ordinaires promulguées', couleur: 'secondaire' as const, points: legislatures.map(l => point(l, 'part_promulguees_censurees')) },
])
const somme = (v: string) => legislatures.reduce((t, l) => t + n(parLeg.value, l, v), 0)
const marge = (p: PointIntervalle) => `${pourcent(p.basse)} à ${pourcent(p.haute)}`

// ---------- Filtres de la liste (législatures 1 à 14) ----------
type Censure = 'oui' | 'non'
type Nature = 'ordinaire' | 'organique'
interface Filtres { annee?: string; legislature?: string; censure?: Censure; nature?: Nature }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: annees.value.includes(q('annee') ?? '') ? q('annee') : undefined,
  legislature: legislatures.includes(q('legislature') ?? '') ? q('legislature') : undefined,
  censure: (['oui', 'non'] as const).find(x => x === q('censure')),
  nature: (['ordinaire', 'organique'] as const).find(x => x === q('nature')),
}))
const vers = (f: Filtres): RouteLocationRaw => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#liste-1959' })
const actifs = computed(() => {
  const f = filtres.value
  const res: { nom: string; sans: Filtres }[] = []
  if (f.legislature) res.push({ nom: `${ordinal(f.legislature)} législature`, sans: { ...f, legislature: undefined } })
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.nature) res.push({ nom: `lois ${f.nature}s`, sans: { ...f, nature: undefined } })
  if (f.censure) res.push({ nom: f.censure === 'oui' ? 'censurées au moins en partie' : 'sans censure', sans: { ...f, censure: undefined } })
  return res
})
const liste = computed(() => (decisions.value ?? []).filter((d) => {
  const f = filtres.value
  return (!f.legislature || String(d.legislature) === f.legislature)
    && (!f.annee || d.annee_parlementaire === f.annee)
    && (!f.nature || d.nature === `loi ${f.nature}`)
    && (!f.censure || d.censure === (f.censure === 'oui'))
}))
const horsListe = computed(() => (filtres.value.legislature && Number(filtres.value.legislature) > DERNIERE_LISTE)
  || (filtres.value.annee && Number(filtres.value.annee.slice(0, 4)) >= 2017))
const choisirAnnee = (a: string) => navigateTo(vers({ annee: a, nature: 'ordinaire' }))
const choisirLeg = (i: number) => {
  const l = legislatures[i]!
  return navigateTo(Number(l) > DERNIERE_LISTE ? `${BASE}/${l}` : vers({ legislature: l }))
}
const lienLeg = (l: string, f: Filtres = {}): RouteLocationRaw | string =>
  Number(l) > DERNIERE_LISTE ? `${BASE}/${l}` : vers({ legislature: l, ...f })
const quoiLien = (l: string) => Number(l) > DERNIERE_LISTE ? 'voir la législature' : 'filtrer la liste'
</script>

<template>
  <section aria-labelledby="depuis-1959">
    <h2 id="depuis-1959">Depuis 1959</h2>
    <p>Toutes les <Terme slug="decision-dc">décisions DC</Terme> du Conseil sur une loi ordinaire ou organique depuis
      1959, lues dans le fonds CONSTIT de la DILA. Une censure est ici toute <Terme slug="non-conformite">non-conformité</Terme>,
      totale ou partielle, quel qu'en soit le motif (atteinte à une règle de fond, vice de procédure, article sans
      lien avec la loi)&nbsp;; les <Terme slug="reserve-d-interpretation">réserves</Terme> ne sont pas comptées.</p>
    <p>Deux repères&nbsp;: depuis la révision constitutionnelle du 29 octobre 1974, 60 députés ou 60 sénateurs peuvent
      <Terme slug="saisine">saisir</Terme> le Conseil (avant, seuls le président de la République, le Premier ministre
      et les présidents des deux assemblées le pouvaient)&nbsp;; depuis le 1er mars 2010, la
      <Terme slug="qpc">question prioritaire de constitutionnalité</Terme> permet aussi de contester une loi déjà en
      vigueur, ce que cette série ne compte pas. Les périodes ne se comparent pas sans ces repères.</p>

    <p class="invite">Cliquez sur une barre, ou sur un nombre du tableau, pour filtrer la liste.</p>
    <GraphiqueBarres titre="Décisions sur les lois ordinaires par année parlementaire, depuis 1959"
      :categories="annees" :series="seriesAnnees" :reperes="REPERES" cliquable @choisir="choisirAnnee" />
    <p class="source"><Terme slug="annee-parlementaire">Année parlementaire</Terme>&nbsp;: d'octobre à septembre.
      Lignes tiretées&nbsp;: saisine par 60 parlementaires (1974), question prioritaire de constitutionnalité (2010).
      L'année {{ annees.at(-1) }} est en cours. Les lois organiques, toujours examinées, sont dans le tableau.</p>

    <GraphiqueIntervalles titre="Part des lois ordinaires censurées au moins en partie, par législature"
      :categories="legislatures.map(ordinal)" :series="seriesParts" :max="1" cliquable
      @choisir="choisirLeg" />
    <p class="source">Chaque point est une part, prolongée de sa <Terme slug="marge-d-incertitude">marge à 95&nbsp;%</Terme>.
      Années de chaque législature&nbsp;: tableau ci-dessous. Parmi les lois promulguées&nbsp;: à partir de la 6e
      législature. Avant la 5e législature, une ou deux décisions par législature sur des lois ordinaires&nbsp;: les parts n'y ont
      guère de sens. Lois promulguées&nbsp;: liste des lois promulguées du Sénat (depuis 1977), hors lois organiques,
      constitutionnelles et autorisant la ratification d'un traité (nature lue à l'Assemblée nationale quand elle connaît
      la loi). Ce sont des lois ordinaires seulement&nbsp;: le tableau du haut de la page compte aussi les lois organiques.
      L'écart d'une ou deux lois avec les données de l'Assemblée vient des dates de mise à jour des deux sources.</p>

    <TableauDefilant id="donnees-1959" libelle="Décisions sur les lois par législature depuis 1959">
      <caption>Décisions DC sur les lois par législature, depuis 1959 (toute non-conformité, hors décisions annexes)</caption>
      <thead><tr><th>Législature</th>
        <th class="nombre">Lois ordinaires examinées</th><th class="nombre serie-nc_partielle"><span class="pastille-serie" aria-hidden="true" />dont censurées</th>
        <th class="nombre">Part (marge à 95&nbsp;%)</th>
        <th class="nombre">Lois organiques examinées</th><th class="nombre">dont censurées</th>
        <th class="nombre">Lois ordinaires promulguées</th><th class="nombre">Part des promulguées censurées</th></tr></thead>
      <tbody>
        <tr v-for="l in legislatures" :key="l">
          <td>{{ ordinal(l) }} ({{ ANNEES_LEG[l] }})<span v-if="incomplet(parLeg, l)" class="source"> (en cours)</span></td>
          <td class="nombre"><LienNombre :n="n(parLeg, l, 'decisions_lois_ordinaires')" :to="lienLeg(l, { nature: 'ordinaire' })" :quoi="quoiLien(l)" /></td>
          <td class="nombre serie-nc_partielle"><LienNombre :n="n(parLeg, l, 'censures_lois_ordinaires')" :to="lienLeg(l, { nature: 'ordinaire', censure: 'oui' })" :quoi="quoiLien(l)" /></td>
          <td class="nombre"><template v-if="point(l, 'part_censure_ordinaires')">{{ pourcent(point(l, 'part_censure_ordinaires')!.part) }}<br><span class="source marge">{{ marge(point(l, 'part_censure_ordinaires')!) }}</span></template><template v-else>—</template></td>
          <td class="nombre"><LienNombre :n="n(parLeg, l, 'decisions_lois_organiques')" :to="lienLeg(l, { nature: 'organique' })" :quoi="quoiLien(l)" /></td>
          <td class="nombre"><LienNombre :n="n(parLeg, l, 'censures_lois_organiques')" :to="lienLeg(l, { nature: 'organique', censure: 'oui' })" :quoi="quoiLien(l)" /></td>
          <td class="nombre">{{ Number(l) >= 6 ? nombreFr(n(parLeg, l, 'lois_ordinaires_promulguees')) : '—' }}</td>
          <td class="nombre"><template v-if="point(l, 'part_promulguees_censurees')">{{ pourcent(point(l, 'part_promulguees_censurees')!.part) }}<br><span class="source marge">{{ marge(point(l, 'part_promulguees_censurees')!) }}</span></template><template v-else>—</template></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 1959</th>
        <td class="nombre">{{ nombreFr(somme('decisions_lois_ordinaires')) }}</td><td class="nombre">{{ nombreFr(somme('censures_lois_ordinaires')) }}</td><td />
        <td class="nombre">{{ nombreFr(somme('decisions_lois_organiques')) }}</td><td class="nombre">{{ nombreFr(somme('censures_lois_organiques')) }}</td>
        <td /><td /></tr></tfoot>
    </TableauDefilant>
    <p class="source">Pour les 15e, 16e et 17e législatures, lois ordinaires et organiques additionnées, ce sont les
      nombres du haut de la page. Lois de finances et de financement de la sécurité sociale comprises parmi les lois
      ordinaires.</p>

    <h3 id="liste-1959">Décisions de la 1re à la 14e législature</h3>
    <p>Du plus récent au plus ancien, tels que le fonds CONSTIT les décrit. Pour la 15e législature et les suivantes,
      la liste est dans la page de chaque législature&nbsp;:
      <NuxtLink :to="`${BASE}/15`">15e</NuxtLink>, <NuxtLink :to="`${BASE}/16`">16e</NuxtLink>,
      <NuxtLink :to="`${BASE}/17`">17e</NuxtLink>.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ liste.length }} {{ pl(liste.length, 'décision') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Tout afficher</NuxtLink>
    </div>
    <p v-if="!liste.length" class="source">
      <template v-if="horsListe">À partir de la 15e législature, la liste est dans la page de chaque législature (liens ci-dessus).</template>
      <template v-else>Aucune décision ne correspond à ces filtres.</template></p>
    <TableauDefilant v-else class="large" libelle="Décisions sur les lois de 1959 à 2017">
      <thead><tr><th>Date</th><th>Décision</th><th>Loi examinée</th><th>Issue, telle qu'écrite dans la source</th></tr></thead>
      <tbody>
        <tr v-for="d in liste" :key="`${d.numero}${d.date}`">
          <td class="date">{{ dateCourte(d.date) }}</td>
          <td><a :href="d.url" rel="external" class="numero">n°&nbsp;{{ d.numero }}&nbsp;DC</a></td>
          <td>{{ d.titre }}<span v-if="d.nature === 'loi organique'" class="source"> (loi organique)</span><span v-if="d.loi_numero" class="source"> — loi n°&nbsp;{{ d.loi_numero }}</span></td>
          <td :class="d.censure ? 'serie-nc_partielle' : 'serie-conformite'"><span class="pastille-serie" aria-hidden="true" />{{ d.solution }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Liste de 1959 à 2017&nbsp;: <a href="/api/export/censures-depuis-1959.csv">télécharger (CSV)</a>.
      Série par année et par législature&nbsp;: <a href="/api/export/indicateurs/HC.csv">télécharger (CSV)</a>.
      <NuxtLink to="/methode/censures-depuis-1959">Comment ces chiffres sont produits</NuxtLink>.</p>
  </section>
</template>

<style scoped>
.numero, .marge { white-space: nowrap; }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
</style>
