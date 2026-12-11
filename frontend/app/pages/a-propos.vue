<script setup lang="ts">
// À propos (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.3 et questions 3 et 4) : qui, pourquoi, neutralité,
// rôle de l'IA dit une fois et clairement ; anonymat de l'auteur (aucun nom, aucune profession).
useSeoMeta({ title: 'À propos', description: `Qui fait ${NOM_SITE}, pourquoi, avec quelles règles, et le rôle de l'intelligence artificielle.` })
</script>

<template>
  <div class="texte">
    <FilAriane page="À propos" />
    <h1>À propos</h1>
    <p class="chapo">{{ NOM_SITE }} rend lisibles les décisions de l'Assemblée nationale et du Conseil
      constitutionnel, et les mots des débats de l'Assemblée et du Sénat, avec des chiffres que chacun peut vérifier.</p>

    <h2>Pourquoi ce site</h2>
    <p>Les données publiques sur le travail du Parlement et le contrôle des lois existent, mais elles sont dispersées
      et difficiles à lire. Ce site les rassemble, compte ce qui peut l'être et montre d'où vient chaque chiffre.
      Il ne commente pas&nbsp;: il aide à comprendre un chiffre et à le vérifier.</p>

    <h2>Qui le fait</h2>
    <p>Le site est conçu et tenu par un citoyen bénévole, à titre personnel, avec l'aide d'un assistant
      d'intelligence artificielle. Il est sans lien avec l'Assemblée nationale, le Sénat, le Conseil constitutionnel, un parti
      ou une organisation, et ne reçoit ni financement ni publicité. L'identité de l'éditeur est connue de
      l'hébergeur (voir les <NuxtLink to="/mentions-legales">mentions légales</NuxtLink>).</p>

    <h2>Le rôle de l'intelligence artificielle</h2>
    <ul>
      <li>Un assistant d'intelligence artificielle (Claude, d'Anthropic) écrit le code et la plupart des textes du
        site&nbsp;; tout est relu avant d'être publié.</li>
      <li>Les chiffres des rubriques Gouvernement et Parlement et Conseil constitutionnel sont calculés par des
        programmes à partir des données officielles, sans intelligence artificielle.</li>
      <li>Dans la rubrique <NuxtLink to="/debats">Débats</NuxtLink>, un modèle d'intelligence artificielle classe
        chaque passage où une expression apparaît. Ce classement est une interprétation automatisée, à vérifier&nbsp;:
        sa fiabilité est mesurée et publiée, et la justification de chaque classement est affichée.</li>
    </ul>

    <h2>Les règles suivies</h2>
    <ul>
      <li><strong>Neutralité</strong>&nbsp;: un chiffre, sa date, son périmètre, sa source et sa limite&nbsp;; aucun
        adjectif, aucune comparaison entre camps.</li>
      <li><strong>Méthode fixée à l'avance</strong>&nbsp;: chaque indicateur est défini et daté avant d'être
        calculé&nbsp;; tout changement est daté et justifié.</li>
      <li><strong>Sources primaires</strong>&nbsp;: chaque donnée renvoie à l'Assemblée nationale, au Conseil
        constitutionnel, à Légifrance ou au Sénat (<NuxtLink to="/sources-et-corrections">sources et corrections</NuxtLink>).</li>
      <li><strong>Données ouvertes</strong>&nbsp;: tout se télécharge (<NuxtLink to="/donnees">données et API</NuxtLink>),
        sous {{ LICENCE.nom }}.</li>
      <li><strong>Code ouvert</strong>&nbsp;: le <a :href="CODE_SOURCE.url">code source du site</a> est publié sous
        licence {{ CODE_SOURCE.licence }}, à chaque mise en ligne&nbsp;; on peut y relire chaque calcul.</li>
    </ul>

    <p>Le détail de ces règles et de la correction des erreurs&nbsp;: <NuxtLink to="/ligne-editoriale">notre ligne
      éditoriale</NuxtLink>. Les questions qu'on nous pose&nbsp;: <NuxtLink to="/questions-frequentes">questions
      fréquentes</NuxtLink>.</p>

    <h2>Contact</h2>
    <p>Une erreur, une question, une source à proposer&nbsp;: <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.
      Pour aider le site&nbsp;: <NuxtLink to="/contribuer">contribuer</NuxtLink>&nbsp;; pour les journalistes&nbsp;:
      <NuxtLink to="/presse">presse</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
</style>
