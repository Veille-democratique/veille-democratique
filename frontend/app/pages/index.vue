<script setup lang="ts">
// Accueil (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.1) : une carte par question (entrée du menu), avec
// les chiffres clés et la date des données ; « Comprendre » en fin de page.
import { MENU } from '#shared/utils/indicateurs'
import { LECTURES, chiffresCles, type CodeLu, type IndicateurLu, type Lus } from '#shared/utils/chiffresCles'

const c = await useChiffresCles()
// Total arrêté à la date du fichier quand l'Assemblée ne le republie plus (24/12/2026)
const { data: figees } = await useSourcesFigees()
const arret = computed(() => arretSource(figees.value, ['49-3', 'motions-de-censure']))
const entree = (cle: string) => MENU.find(m => m.cle === cle)!
// Carte « Regards extérieurs » : dernière année du tableau de la Cour (seules les années sont gardées dans la page).
// Sans réponse de l'API, la carte garde une phrase sans chiffre.
type AnneeCedh = { annee: number; source: string; total: number; violation: number }
const { data: cedh } = await useFetch('/api/cedh', { key: 'cedh-accueil',
  transform: (x: { annees: AnneeCedh[] }) => x.annees.filter(a => a.source === 'cour').at(-1) ?? null })
// Premier écran (24/12/2026) : trois des dix chiffres clés, avant toute explication (même règle que les pages
// d'indicateur). Mêmes calculs que /chiffres-cles ; sans réponse de l'API, l'accueil s'affiche sans eux.
const TROIS: { cle: string; code: CodeLu; texte: string }[] = [
  { cle: 'cavaliers', code: 'C5', texte: "articles censurés depuis 2010 par le Conseil constitutionnel parce qu'ils n'avaient pas leur place dans la loi ou y avaient été ajoutés trop tard" },
  { cle: 'ordonnances', code: 'OR', texte: '' },
  { cle: 'lois-jamais-examinees', code: 'C3a', texte: 'des lois promulguées depuis 2010 jamais examinées par le Conseil constitutionnel, hors traités et lois organiques' },
]
const { data: trois } = await useAsyncData('accueil-trois-chiffres', async () => {
  const lus = await Promise.all(TROIS.map(t => $fetch<IndicateurLu>(`/api/indicateurs/${t.code}`, { query: { periode_type: LECTURES[t.code] } }).catch(() => null)))
  const calcules = chiffresCles(Object.fromEntries(TROIS.map((t, i) => [t.code, lus[i]])) as Lus)
  return TROIS.flatMap(t => calcules.filter(x => x.cle === t.cle).map(x => ({ cle: x.cle, page: x.page, grand: x.grand, texte: t.texte || x.legende })))
})
// Référencement (19/12/2026, décision du porteur) : un titre qui dit ce que contient le site, sans le gabarit
// « Accueil · … » ; « observatoire citoyen » (nom d'origine du projet) dans le titre, la description et le chapô ;
// données structurées schema.org WebSite.
const DESCRIPTION = "Observatoire citoyen non officiel : données sourcées et vérifiables sur l'usage du 49.3, les motions de censure, le contrôle des lois par le Conseil constitutionnel et les mots des débats de l'Assemblée nationale et du Sénat."
useSeoMeta({
  title: `${NOM_SITE}, observatoire citoyen : 49.3, motions de censure, Conseil constitutionnel (non officiel)`,
  titleTemplate: '%s',
  description: DESCRIPTION,
})
useHead({
  script: [{
    type: 'application/ld+json',
    innerHTML: jsonLd({
      '@context': 'https://schema.org',
      '@type': 'WebSite',
      name: NOM_SITE,
      alternateName: ['Observatoire citoyen des décisions politiques', NOM_COMPLET],
      url: `https://${DOMAINE}/`,
      description: DESCRIPTION,
      inLanguage: 'fr',
    }),
  }],
})
</script>

<template>
  <div>
    <h1>Les décisions politiques en chiffres vérifiables</h1>
    <p class="chapo">Observatoire citoyen, non officiel. Chaque chiffre mène aux documents officiels dont il est tiré.</p>
    <section v-if="trois?.length" aria-label="Trois chiffres clés">
      <ul class="trois">
        <li v-for="t in trois" :key="t.cle">
          <NuxtLink :to="t.page"><strong>{{ t.grand }}</strong> <span>{{ typo(t.texte) }}</span></NuxtLink>
        </li>
      </ul>
      <p class="vers-chiffres"><NuxtLink to="/chiffres-cles">Les dix chiffres clés, à copier avec leur source</NuxtLink></p>
    </section>
    <p class="portee">Des données publiques sur les décisions de l'Assemblée nationale et du Conseil constitutionnel, et sur les mots des
      débats de l'Assemblée et du Sénat. Chaque indicateur donne sa période&nbsp;: depuis 1958 pour le 49.3, depuis 2010
      pour les débats. Chiffres à jour au {{ c.dateDonnees.value }}<ReserveSourceFigee :pages="['49-3', 'motions-de-censure']" />.</p>
    <p class="vers-synthese">
      <NuxtLink :to="entree('S').chemin"><strong>{{ entree('S').libelle }}&nbsp;:</strong> {{ entree('S').question }}</NuxtLink>
      Ce site mesure l'usage que le pouvoir fait de certaines procédures (49.3, ordonnances, régimes d'exception,
      dissolutions d'associations) et l'activité des contre-pouvoirs institutionnels (motions de censure, contrôle du
      Conseil constitutionnel). Toutes les séries, avec ce qu'elles mesurent et ce qu'elles ne mesurent pas.
    </p>
    <div class="cartes">
      <NuxtLink :to="entree('G').chemin" class="carte">
        <Pictogramme nom="engagement" />
        <h2>{{ entree('G').libelle }}</h2>
        <p class="question">{{ entree('G').question }}</p>
        <p>Pendant la 17e législature<template v-if="arret">, au {{ dateFr(arret.date) }}</template>&nbsp;: <strong>{{ c.engagements.value }}</strong> {{ 'recours' }} au 49.3,
          <strong>{{ c.motionsDeposees.value }}</strong> {{ pl(c.motionsDeposees.value, 'motion') }} de censure,
          dont <strong>{{ c.motionsAdoptees.value }}</strong> {{ pl(c.motionsAdoptees.value, 'adoptée') }}.
          <em v-if="arret" class="figee">L'Assemblée n'a pas mis à jour ses données depuis&nbsp;: les faits plus récents manquent.</em></p>
      </NuxtLink>
      <NuxtLink :to="entree('C').chemin" class="carte">
        <Pictogramme nom="controle" />
        <h2>{{ entree('C').libelle }}</h2>
        <p class="question">{{ entree('C').question }}</p>
        <p><strong>{{ pourcent(c.partCensures.value) }}</strong> des lois soumises au Conseil pendant la
          17e législature ont été censurées au moins en partie,
          contre {{ pourcent(c.partCensures15.value) }} pendant la 15e et {{ pourcent(c.partCensures16.value) }} pendant la 16e.</p>
      </NuxtLink>
      <NuxtLink :to="entree('D').chemin" class="carte">
        <Pictogramme nom="mots" />
        <h2>{{ entree('D').libelle }}</h2>
        <p class="question">{{ entree('D').question }}</p>
        <p>Des expressions comptées dans les débats depuis 2010. Partie moins factuelle&nbsp;: passages classés par
          une intelligence artificielle, à vérifier.</p>
      </NuxtLink>
      <NuxtLink :to="entree('R').chemin" class="carte">
        <Pictogramme nom="droits" />
        <h2>{{ entree('R').libelle }}</h2>
        <p class="question">{{ entree('R').question }}</p>
        <p v-if="cedh">En {{ cedh.annee }}, la Cour européenne des droits de l'homme a rendu
          <strong>{{ cedh.total }}</strong> {{ pl(cedh.total, 'arrêt') }} contre la France, dont
          <strong>{{ cedh.violation }}</strong> constatant au moins une violation de la Convention.</p>
        <p v-else>Les arrêts de la Cour européenne des droits de l'homme contre la France, chacun lié à sa source.</p>
      </NuxtLink>
    </div>
    <DernieresDonnees />
    <p class="comprendre"><NuxtLink :to="entree('X').chemin">{{ entree('X').libelle }}</NuxtLink>&nbsp;:
      <NuxtLink to="/a-propos">qui fait ce site</NuxtLink>, <NuxtLink to="/methodologie">comment les chiffres sont
      calculés</NuxtLink>, <NuxtLink to="/glossaire">glossaire</NuxtLink>, <NuxtLink to="/donnees">données</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.trois { list-style: none; padding: 0; margin: 1.2rem 0 0; display: grid; gap: .7rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); }
.trois li { display: flex; }
.trois a { flex: 1; border: 1px solid var(--bordure); border-radius: .4rem; padding: .7rem 1rem; text-decoration: none; color: inherit; }
.trois a:hover { border-color: var(--accent); }
.trois strong { display: block; color: var(--accent); font-size: 1.8rem; line-height: 1.2; }
.vers-chiffres { margin: .8rem 0 1.4rem; }
.portee { max-width: 50rem; }
.cartes { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); margin-top: 1.5rem; }
a.carte { text-decoration: none; color: inherit; }
a.carte:hover { border-color: var(--accent); }
.carte h2 { margin-top: .4rem; margin-bottom: .3rem; }
.question { color: var(--encre-douce); font-style: italic; margin-top: 0; }
.figee { display: block; margin-top: .3rem; font-size: .95rem; }
.pictogramme { color: var(--accent); }
.comprendre { margin-top: 1.5rem; }
.vers-synthese { max-width: 50rem; border-left: 3px solid var(--accent); padding: .3rem 0 .3rem .8rem; margin: 0 0 1.4rem; }
</style>
