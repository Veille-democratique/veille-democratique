<script setup lang="ts">
// Accueil (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.1) : une carte par question (entrée du menu), avec
// les chiffres clés et la date des données ; « Comprendre » en fin de page.
import { MENU } from '#shared/utils/indicateurs'

const c = await useChiffresCles()
const entree = (cle: string) => MENU.find(m => m.cle === cle)!
useSeoMeta({ title: 'Accueil', description: "Données sourcées et vérifiables sur l'usage du 49.3, les motions de censure, le contrôle des lois par le Conseil constitutionnel et les mots des débats de l'Assemblée nationale et du Sénat." })
</script>

<template>
  <div>
    <h1>{{ NOM_SITE }}</h1>
    <p class="chapo">Des données publiques, sourcées et vérifiables sur les décisions de l'Assemblée nationale et du
      Conseil constitutionnel, et sur les mots des débats de l'Assemblée et du Sénat. Chaque indicateur donne sa période&nbsp;: depuis 1958 pour le 49.3, depuis 2010 pour les débats. Chiffres à jour au {{ c.dateDonnees.value }}.</p>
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
        <p>Pendant la 17e législature&nbsp;: <strong>{{ c.engagements.value }}</strong> {{ 'recours' }} au 49.3,
          <strong>{{ c.motionsDeposees.value }}</strong> {{ pl(c.motionsDeposees.value, 'motion') }} de censure,
          dont <strong>{{ c.motionsAdoptees.value }}</strong> {{ pl(c.motionsAdoptees.value, 'adoptée') }}.</p>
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
      <NuxtLink :to="entree('T').chemin" class="carte">
        <Pictogramme nom="droits" />
        <h2>{{ entree('T').libelle }}</h2>
        <p class="question">{{ entree('T').question }}</p>
        <p>Les lois classées par thème par le Sénat&nbsp;: recours au 49.3, passages devant le Conseil constitutionnel et censures, thème par thème.</p>
      </NuxtLink>
    </div>
    <DernieresDonnees />
    <p class="comprendre"><NuxtLink :to="entree('X').chemin">{{ entree('X').libelle }}</NuxtLink>&nbsp;:
      <NuxtLink to="/a-propos">qui fait ce site</NuxtLink>, <NuxtLink to="/methodologie">comment les chiffres sont
      calculés</NuxtLink>, <NuxtLink to="/glossaire">glossaire</NuxtLink>, <NuxtLink to="/donnees">données</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.cartes { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); margin-top: 1.5rem; }
a.carte { text-decoration: none; color: inherit; }
a.carte:hover { border-color: var(--accent); }
.carte h2 { margin-top: .4rem; margin-bottom: .3rem; }
.question { color: var(--encre-douce); font-style: italic; margin-top: 0; }
.pictogramme { color: var(--accent); }
.comprendre { margin-top: 1.5rem; }
.vers-synthese { max-width: 50rem; border-left: 3px solid var(--accent); padding: .3rem 0 .3rem .8rem; margin: 0 0 1.4rem; }
</style>
