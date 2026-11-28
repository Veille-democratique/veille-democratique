<script setup lang="ts">
useSeoMeta({ title: 'Données et API', description: "Téléchargez les données du site (CSV) ou interrogez l'API publique en lecture." })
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
    <h2>Téléchargements (CSV, UTF-8, séparateur «&nbsp;;&nbsp;»)</h2>
    <ul><li v-for="j in jeux" :key="j.id"><a :href="`/api/export/${j.id}.csv`">{{ j.libelle }}</a></li>
      <!-- Épreuve D2 du jalon 3 (décision du porteur du 21/11/2026) : de quoi refaire les comptes des listes -->
      <li><a href="/api/listes/export/occurrences.csv">Listes de mots&nbsp;: toutes les occurrences classées</a>
        (une ligne par occurrence et par expression&nbsp;: chambre, date, séance, liste, expression, classe, justification,
        correction, orateur et groupe&nbsp;; sans le texte de l'extrait, lisible au compte rendu de la séance)</li></ul>
    <h2>API publique</h2>
    <p>Documentation interactive&nbsp;: <a href="/api/docs">/api/docs</a> (format OpenAPI&nbsp;: <a href="/api/openapi.json">/api/openapi.json</a>).</p>
  </div>
</template>
