<script setup lang="ts">
// Articles 47 et 47-1 : budget mis en vigueur par ordonnance, faute de vote du Parlement dans le délai. Étude des
// autres procédures du 04/12/2026 (docs/synthese/etude-autres-procedures.md, réponse 4 du porteur) : vérifié dans
// le Journal officiel et écrit sur la page du 49.3, sans série. Liste et date de lecture : /api/articles-47
// (backend/indicateurs/articles47.py), à jour à chaque collecte du Journal officiel.
interface OrdonnanceBudget { numero: string; date: string; titre: string; url: string }
interface Articles47 { lu_jusquau: string | null; ordonnances: OrdonnanceBudget[] }

const { data } = await useFetch<Articles47>('/api/articles-47', { key: 'articles-47' })
</script>

<template>
  <section v-if="data" aria-labelledby="articles-47">
    <h2 id="articles-47">Budget mis en vigueur par ordonnance (articles 47 et 47-1)</h2>
    <p class="texte">Si le Parlement ne s'est pas prononcé dans un délai de 70&nbsp;jours sur le projet de
      <Terme slug="loi-de-finances">loi de finances</Terme>, ou de 50&nbsp;jours sur celui de
      <Terme slug="loi-de-financement-de-la-securite-sociale">financement de la sécurité sociale</Terme>, le
      Gouvernement peut le mettre en vigueur par ordonnance (articles 47 et 47-1 de la Constitution), sans vote et
      sans engager sa responsabilité.</p>
    <p v-if="!data.ordonnances.length" class="texte">
      <strong>Aucune</strong> loi de finances ni de financement de la sécurité sociale n'a été mise en vigueur
      ainsi depuis 1959<template v-if="data.lu_jusquau"> (Journal officiel lu jusqu'au {{ dateFr(data.lu_jusquau) }})</template>.
    </p>
    <template v-else>
      <p class="texte">Ordonnances qui ont mis en vigueur un projet de loi de finances ou de financement de la sécurité
        sociale<template v-if="data.lu_jusquau"> (Journal officiel lu jusqu'au {{ dateFr(data.lu_jusquau) }})</template>&nbsp;:</p>
      <ul>
        <li v-for="o in data.ordonnances" :key="o.numero">
          {{ dateCourte(o.date) }}&nbsp;: <a :href="o.url" rel="external">{{ o.titre }}</a>
        </li>
      </ul>
    </template>
    <p class="source">Lu dans le fonds du Journal officiel publié par la DILA (Licence ouverte&nbsp;2.0)&nbsp;:
      ordonnances qui ne sont prises ni sur l'article 38 ni sur l'article 74-1 et qui portent sur une loi de finances
      ou de financement de la sécurité sociale. Les ordonnances budgétaires de décembre 1958 et de février 1959 ont
      été prises avant la réunion du Parlement, en vertu des dispositions transitoires de la Constitution
      (article 92, abrogé depuis)&nbsp;: elles ne sont pas comptées.</p>
  </section>
</template>

<style scoped>
.texte, .source { max-width: 50rem; }
</style>
