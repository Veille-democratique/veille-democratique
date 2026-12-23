<script setup lang="ts">
// Citer le site (plan de communication du 22/11/2026, action S5) : citation d'une page, d'un jeu de données et du
// code, en texte et en BibTeX. La date des données et la date de consultation font partie de la citation.
useSeoMeta({
  title: `Citer ${NOM_SITE}`,
  description: `Comment citer une page, un chiffre ou un jeu de données de ${NOM_SITE} : modèles en texte et en BibTeX.`,
})
const url = `https://${DOMAINE}`
const bibtex = `@misc{veille_democratique_49_3,
  title        = {Engagements de responsabilité du Gouvernement (article 49, alinéa 3)},
  author       = {{${NOM_SITE}}},
  howpublished = {Site citoyen non officiel},
  note         = {Données au [date des données], consulté le [date]},
  url          = {${url}/indicateurs/49-3}
}`
const bibtexZenodo = `@dataset{veille_democratique_zenodo,
  title        = {${ZENODO.titre}},
  author       = {{${NOM_SITE}}},
  year         = {${ZENODO.date.slice(0, 4)}},
  publisher    = {Zenodo},
  version      = {${ZENODO.version}},
  doi          = {${ZENODO.doiVersion}},
  url          = {${urlDoi(ZENODO.doiVersion)}}
}`
</script>

<template>
  <div class="texte">
    <FilAriane page="Citer le site" />
    <h1>Citer {{ NOM_SITE }}</h1>
    <p class="chapo">Les contenus et les données sont sous <a :href="LICENCE.url">{{ LICENCE.nom }}</a>&nbsp;: vous
      pouvez les reprendre librement, à condition de citer la source et la date des données. Un chiffre change avec les
      données&nbsp;: sa date fait partie de la citation.</p>

    <h2>Une page ou un chiffre</h2>
    <p>Nom du site, mention «&nbsp;site citoyen non officiel&nbsp;», titre de la page, date des données (indiquée
      sur la page), adresse et date de consultation. Par exemple&nbsp;:</p>
    <blockquote>{{ NOM_SITE }} (site citoyen non officiel), «&nbsp;Engagements de responsabilité du Gouvernement
      (article&nbsp;49, alinéa&nbsp;3)&nbsp;», données au [date des données], {{ url }}/indicateurs/49-3, consulté le [date].</blockquote>
    <p>En BibTeX&nbsp;:</p>
    <pre><code>{{ bibtex }}</code></pre>
    <p>Dans un article de presse, une forme courte suffit&nbsp;: «&nbsp;selon {{ NOM_SITE }}, site citoyen non
      officiel, d'après les données de l'Assemblée nationale au [date]&nbsp;», avec un lien vers la page.</p>

    <h2>Un jeu de données</h2>
    <p>Pour un fichier téléchargé (<NuxtLink to="/donnees">données et API</NuxtLink>), citez le nom du fichier, la date
      du téléchargement et le site&nbsp;:</p>
    <blockquote>{{ NOM_SITE }}, «&nbsp;Motions de censure&nbsp;» (fichier CSV), téléchargé le [date],
      {{ url }}/api/export/motions.csv, {{ LICENCE.nom }}.</blockquote>
    <p>Les principaux jeux ont aussi une fiche sur <a :href="DATA_GOUV.url">data.gouv.fr</a>, que vous pouvez citer à
      la place.</p>

    <h2 id="zenodo">Une copie datée, avec un DOI</h2>
    <p>Les fichiers du site changent chaque nuit. Pour un article ou un travail de recherche, citez plutôt la copie
      figée déposée sur <a :href="urlDoi(ZENODO.doi)">Zenodo</a>&nbsp;: elle contient les ordonnances et leur
      ratification, et le contrôle des lois par le Conseil constitutionnel.</p>
    <blockquote>{{ NOM_SITE }} ({{ ZENODO.date.slice(0, 4) }}). <em>{{ ZENODO.titre }}</em> (version
      {{ ZENODO.version }}) [jeu de données]. Zenodo. {{ urlDoi(ZENODO.doiVersion) }}</blockquote>
    <p>En BibTeX&nbsp;:</p>
    <pre><code>{{ bibtexZenodo }}</code></pre>
    <p>Ce DOI désigne la version {{ ZENODO.version }}, du {{ dateFr(ZENODO.date) }}. Pour désigner le jeu de données sans
      préciser la version, utilisez {{ urlDoi(ZENODO.doi) }}, qui mène à la plus récente.</p>

    <h2>Les sources primaires</h2>
    <p>Merci de citer aussi la source officielle d'un chiffre&nbsp;: Assemblée nationale, Sénat, Conseil
      constitutionnel ou DILA (Légifrance, Journal officiel). Chaque page donne la sienne, et chaque ligne des tableaux
      renvoie au document d'origine.</p>

    <h2>Les listes de mots</h2>
    <p>Les chiffres de la rubrique <NuxtLink to="/debats">Débats</NuxtLink> reposent sur un classement automatisé&nbsp;:
      en les citant, précisez «&nbsp;classement automatisé, à vérifier&nbsp;» et renvoyez à la
      <NuxtLink to="/methodologie/listes-de-mots">méthode</NuxtLink>.</p>

    <h2>Le code</h2>
    <p>Le <a :href="CODE_SOURCE.url">code source</a> est publié sous licence {{ CODE_SOURCE.licence }}&nbsp;: citez
      l'adresse du dépôt et la date de la version utilisée.</p>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
blockquote { margin: .8rem 0; padding: .6rem 1rem; border-left: 3px solid var(--accent); background: var(--fond-doux); }
pre { overflow-x: auto; padding: .8rem 1rem; background: var(--fond-doux); border: 1px solid var(--bordure); border-radius: .4rem; font-size: .85rem; }
</style>
