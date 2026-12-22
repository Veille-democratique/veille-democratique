<script setup lang="ts">
// Crédits du logo, des pictogrammes et des données. Les photos d'illustration ont été retirées le 22/11/2026
// (jalon 4) : elles ne figuraient que sur quatre pages et nuisaient à l'harmonie des pages.
useSeoMeta({ title: 'Crédits', description: "Origine du logo et des pictogrammes, et sources des données de Veille démocratique." })
</script>

<template>
  <div>
    <FilAriane page="Crédits" />
    <h1>Crédits</h1>
    <p class="chapo">Origine du logo et des pictogrammes, et sources des données. Le site n'utilise
      aucune photographie.</p>

    <h2>Logo</h2>
    <p>Dessin du bénévole qui tient le site, à partir d'une image générée par intelligence artificielle puis retouchée
      (GIMP)&nbsp;; utilisée en monochrome sur le site, et en couleurs avec un drapeau gris uni pour l'icône du site.</p>

    <h2>Pictogrammes et icônes</h2>
    <p>Dessinés pour le site (SVG), sans emblème officiel.</p>

    <h2>Images d'aperçu</h2>
    <p>Dessinées pour le site avec la police Noto Sans (licence SIL Open Font License 1.1).</p>

    <h2>Données</h2>
    <p>Les données publiées viennent de sources publiques, réutilisées selon leurs licences&nbsp;:</p>
    <ul>
      <li>Assemblée nationale (data.assemblee-nationale.fr)&nbsp;: Licence ouverte.</li>
      <li>DILA&nbsp;: fonds CONSTIT et DOLE, et Légifrance via l'API Légifrance&nbsp;: Licence ouverte 2.0 (Etalab), source et
        date de mise à jour citées.</li>
      <li>Conseil constitutionnel&nbsp;: tables analytiques et liste des membres, reproduites sans altération avec la citation
        du site comme source, selon ses mentions légales.</li>
      <li>Sénat (data.senat.fr)&nbsp;: liste des lois promulguées et thèmes des lois&nbsp;; comptes rendus intégraux de la séance publique et groupes des sénateurs (Licence ouverte).</li>
    </ul>
    <p>Détail des fichiers et des corrections&nbsp;: <NuxtLink to="/sources-et-corrections">sources et corrections</NuxtLink>.</p>
  </div>
</template>
