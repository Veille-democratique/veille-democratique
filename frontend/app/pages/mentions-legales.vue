<script setup lang="ts">
// Mentions légales (étape 20). Décisions du porteur du 06/11/2026 : éditeur non professionnel, seules les
// coordonnées de l'hébergeur sont publiées (LCEN, art. 1-1) ; adresse de contact dédiée.
// Texte à faire relire par un juriste avant l'ouverture (AVANCEMENT.md, étape 20).
useSeoMeta({ title: 'Mentions légales', description: "Éditeur, hébergeur, contact et conditions de réutilisation de Veille démocratique, site citoyen non officiel." })
</script>

<template>
  <div>
    <FilAriane page="Mentions légales" />
    <h1>Mentions légales</h1>
    <p class="chapo">{{ NOM_SITE }} est un site citoyen <strong>non officiel</strong>,
      sans lien avec l'Assemblée nationale, le Sénat, le Conseil constitutionnel ou toute autre institution.</p>

    <h2>Éditeur</h2>
    <p>Le site est édité par un particulier, à titre non professionnel. Conformément à l'article 1-1 de la loi n° 2004-575
      du 21 juin 2004 pour la confiance dans l'économie numérique, l'éditeur a choisi de ne pas publier son identité
      personnelle&nbsp;; celle-ci a été communiquée à l'hébergeur ci-dessous.</p>

    <h2>Contact</h2>
    <p>Pour signaler une erreur, demander une correction ou exercer vos droits sur vos données&nbsp;:
      <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>. Les corrections apportées aux données sont
      publiées sur la page <NuxtLink to="/sources-et-corrections">Sources et corrections</NuxtLink>.</p>

    <h2>Hébergeur</h2>
    <p>OVH SAS, 2 rue Kellermann, 59100 Roubaix, France — téléphone&nbsp;: 1007 (depuis la France) —
      <a href="https://www.ovhcloud.com/fr/" rel="external">www.ovhcloud.com</a>.</p>

    <h2>Données et réutilisation</h2>
    <p>Les données affichées proviennent de sources publiques&nbsp;: Assemblée nationale (data.assemblee-nationale.fr),
      Direction de l'information légale et administrative (fonds CONSTIT et DOLE, et Légifrance via l'API Légifrance),
      sous Licence ouverte, Sénat (data.senat.fr&nbsp;: lois promulguées, thèmes, comptes rendus des séances et groupes des sénateurs) et site du Conseil constitutionnel
      (décisions absentes du fonds CONSTIT, tables analytiques, liste des membres). Chaque chiffre
      renvoie à sa source et à sa méthode de calcul (<NuxtLink to="/methodologie">méthodologie</NuxtLink>). Les jeux de
      données du site sont téléchargeables sur la page <NuxtLink to="/donnees">Données et API</NuxtLink>, et
      référencés sur <a :href="DATA_GOUV.url">data.gouv.fr</a>.</p>
    <p>Les contenus et les données du site (textes, chiffres, exports CSV, API) sont publiés sous
      <a :href="LICENCE.url">{{ LICENCE.nom }}</a> (Etalab), compatible
      <a :href="LICENCE.urlCompatible">{{ LICENCE.compatible }}</a>&nbsp;: réutilisation libre, y compris commerciale,
      avec mention de la source et de la date de dernière mise à jour. Les extraits des comptes rendus de
      l'Assemblée nationale et du Sénat restent sous la licence de leur source.</p>
    <p>Le code source du site est publié sous licence
      <a :href="CODE_SOURCE.urlLicence">{{ CODE_SOURCE.licence }}</a> (GNU Affero General Public License, version 3)&nbsp;:
      <a :href="CODE_SOURCE.url">dépôt public du code source</a>, mis à jour à chaque mise en ligne du site.</p>
    <p>Les images sont utilisées selon leurs licences respectives, détaillées sur la page
      <NuxtLink to="/credits">Crédits</NuxtLink>.</p>

    <h2>Données personnelles</h2>
    <p>Voir la page <NuxtLink to="/donnees-personnelles">Données personnelles</NuxtLink>&nbsp;: le site ne dépose aucun cookie,
      n'utilise aucun outil de publicité et mesure sa fréquentation sans cookie, avec un outil installé sur son propre
      serveur (<NuxtLink to="/donnees-personnelles#mesure-audience">refuser la mesure</NuxtLink>).</p>
  </div>
</template>
