<script setup lang="ts">
// Page « Presse » (plan de communication du 22/11/2026, action S4) : ce qu'il faut à un journaliste pressé.
// Réponses écrites seulement (pseudonymat de l'auteur, recommandation D4 du plan).
useSeoMeta({
  title: 'Presse',
  description: `${NOM_SITE} pour les journalistes : ce que fait le site, comment citer un chiffre, contact et réponses écrites.`,
})
</script>

<template>
  <div class="texte">
    <FilAriane page="Presse" />
    <h1>Presse</h1>
    <p class="chapo">{{ NOM_SITE }} publie des séries chiffrées sur le fonctionnement des institutions
      françaises&nbsp;: recours au 49.3, motions de censure, ordonnances, régimes d'exception, contrôle des lois par
      le Conseil constitutionnel, mots des débats parlementaires. Elles sont calculées à partir des seules données
      publiques officielles, avec une méthode publiée avant les résultats et un lien vers chaque source. Site citoyen
      non officiel, il ne commente pas&nbsp;: il permet de comprendre un chiffre et de le vérifier.</p>

    <h2>Trouver un chiffre</h2>
    <ul>
      <li><NuxtLink to="/chiffres-cles">Chiffres clés</NuxtLink>&nbsp;: dix phrases datées, à copier avec leur source.</li>
      <li><NuxtLink to="/synthese">Vue d'ensemble</NuxtLink>&nbsp;: chaque indicateur, ce qu'il mesure et ce qu'il ne
        mesure pas.</li>
      <li>Les chiffres sont mis à jour chaque nuit. Chaque page donne la date de ses données&nbsp;: citez-la.</li>
      <li>Chaque ligne des tableaux renvoie au document officiel (scrutin, décision, texte au Journal officiel).</li>
      <li><NuxtLink to="/citer">Comment citer le site</NuxtLink>, et <NuxtLink to="/donnees">les données à
        télécharger</NuxtLink> ({{ LICENCE.nom }}).</li>
    </ul>

    <h2>Ce que le site ne fait pas</h2>
    <ul>
      <li>Il ne commente ni l'actualité ni ses propres chiffres, et ne donne pas d'avis.</li>
      <li>Il ne compare pas les partis ni les élus, et ne publie aucun classement de personnes.</li>
      <li>Les chiffres de la rubrique <NuxtLink to="/debats">Débats</NuxtLink> reposent sur un classement par
        intelligence artificielle&nbsp;: c'est une interprétation automatisée, à vérifier, qui ne vaut pas jugement
        sur les orateurs.</li>
    </ul>

    <h2>Contact</h2>
    <p><a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>. Les réponses sont faites par écrit, en général sous deux
      jours ouvrés, et portent sur les chiffres et la méthode, pas sur l'actualité. L'auteur du site ne publie pas son
      nom et ne donne pas d'entretien (<NuxtLink to="/a-propos">qui fait le site</NuxtLink>).</p>
    <p>Une erreur dans un chiffre&nbsp;? Elle est examinée sous sept jours, et la correction est publiée
      (<NuxtLink to="/ligne-editoriale">notre ligne éditoriale</NuxtLink>).</p>

    <h2>Pour aller plus loin</h2>
    <ul>
      <li><NuxtLink to="/questions-frequentes">Questions fréquentes</NuxtLink>&nbsp;: financement, rôle de l'IA, choix
        des mots comptés, périodes.</li>
      <li><NuxtLink to="/sources-et-corrections">Sources et corrections</NuxtLink>&nbsp;: les fichiers officiels
        utilisés et les corrections apportées.</li>
      <li><NuxtLink to="/glossaire">Glossaire</NuxtLink>&nbsp;: les termes juridiques et parlementaires.</li>
    </ul>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
</style>
