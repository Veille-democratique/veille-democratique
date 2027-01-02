<script setup lang="ts">
useSeoMeta({ title: 'Données et API', description: "Téléchargez les données du site (CSV), suivez les nouveaux événements (fil Atom), interrogez l'API publique en lecture ou faites-la lire par un assistant d'IA." })
const jeux = [
  { id: 'engagements', libelle: 'Engagements de responsabilité (49.3)' },
  { id: 'motions', libelle: 'Motions de censure' },
  { id: 'decisions', libelle: 'Décisions DC du Conseil constitutionnel' },
]
</script>

<template>
  <div>
    <FilAriane page="Données et API" />
    <h1>Données et API</h1>
    <p class="chapo">Les données et les contenus du site sont publiés sous
      <a :href="LICENCE.url">{{ LICENCE.nom }}</a>, compatible <a :href="LICENCE.urlCompatible">{{ LICENCE.compatible }}</a>&nbsp;:
      réutilisation libre, y compris commerciale, à condition de citer la source («&nbsp;{{ NOM_SITE }}&nbsp;») et la date de dernière mise à jour. Merci de citer aussi les sources primaires
      (Assemblée nationale, Conseil constitutionnel, DILA, Sénat).</p>
    <!-- Republication sur data.gouv.fr (10/12/2026) : quatre jeux, liens distants vers les exports ci-dessous -->
    <p>Les principaux jeux de données sont aussi référencés sur
      <a :href="DATA_GOUV.url">data.gouv.fr</a>, la plateforme ouverte des données publiques, avec leur description
      et celle de leurs colonnes. Les fichiers y sont les mêmes qu'ici&nbsp;: data.gouv.fr renvoie vers les exports du site.</p>
    <!-- Dépôt Zenodo (publié par le porteur le 23/12/2026) : copie figée, citable par un DOI -->
    <p>Pour un article ou un travail de recherche, une partie des données a aussi une copie datée et figée sur
      <a :href="urlDoi(ZENODO.doi)">Zenodo</a>, avec un identifiant permanent (DOI)&nbsp;: les ordonnances et leur
      ratification, et le contrôle des lois par le Conseil constitutionnel. Version {{ ZENODO.version }}, extraite le
      {{ dateFr(ZENODO.date) }}. <NuxtLink to="/citer">Comment la citer</NuxtLink>.</p>
    <h2>Téléchargements (CSV, UTF-8, séparateur «&nbsp;;&nbsp;»)</h2>
    <ul><li v-for="j in jeux" :key="j.id"><a :href="`/api/export/${j.id}.csv`">{{ j.libelle }}</a></li>
      <!-- Épreuve D2 du jalon 3 (décision du porteur du 21/11/2026) : de quoi refaire les comptes des listes -->
      <li><a href="/api/listes/export/occurrences.csv">Listes de mots&nbsp;: toutes les occurrences classées</a>
        (une ligne par occurrence et par expression&nbsp;: chambre, date, séance, liste, expression, classe, justification,
        correction, orateur et groupe&nbsp;; sans le texte de l'extrait, lisible au compte rendu de la séance)</li></ul>
    <!-- Fil Atom (porteur, 01/01/2027) -->
    <h2 id="suivre">Suivre le site</h2>
    <p>Le fil Atom annonce les nouveaux événements, sans inscription ni adresse électronique&nbsp;: recours au 49.3,
      motions de censure, décisions du Conseil constitutionnel sur une loi, arrêts de la Cour européenne des droits de
      l'homme contre la France, ordonnances et dissolutions. Copiez cette adresse dans un lecteur de flux (Thunderbird ou
      Feedly, par exemple)&nbsp;:</p>
    <p><a href="/fil.xml"><code>https://{{ DOMAINE }}/fil.xml</code></a></p>
    <p>Chaque entrée porte la date de l'événement, avec le lien vers le tableau du site et vers la source officielle. Les
      données sont relevées chaque nuit&nbsp;: un événement peut apparaître quelques jours après sa date. Une motion de
      censure est annoncée une fois votée ou retirée. Les mots des débats n'y figurent pas, car ils sont classés par une
      intelligence artificielle.</p>
    <h2>API publique</h2>
    <p>Documentation interactive&nbsp;: <a href="/api/docs">/api/docs</a> (format OpenAPI&nbsp;: <a href="/api/openapi.json">/api/openapi.json</a>).</p>
    <!-- Interroger l'observatoire avec un LLM, couches 1 et 2 (demande du porteur du 28/11/2026) -->
    <h2>Interroger les données avec un assistant d'IA</h2>
    <p>Un assistant conversationnel qui peut consulter le web peut répondre à une question sur ces données à partir de
      l'API. Le fichier <a href="/llms.txt">/llms.txt</a>, destiné aux modèles de langue, lui indique les adresses utiles et
      la façon de citer les chiffres&nbsp;: source, date du calcul et méthode.</p>
    <p>Pour les agents qui écrivent et exécutent du code (Claude Code, par exemple), une fiche d'instructions prête à
      l'emploi (un «&nbsp;skill&nbsp;») est publiée avec le code source du site&nbsp;:
      <a :href="`${CODE_SOURCE.url}/tree/main/skill/veille-democratique`">skill/veille-democratique</a>.</p>
    <p class="avertissement">Un assistant peut se tromper ou mal lire un chiffre&nbsp;: vérifiez toujours sur la page de
      l'indicateur. Ce qu'il conclut de ces données n'engage que lui&nbsp;: le site publie des faits et sa méthode, pas
      d'interprétation.</p>
  </div>
</template>
