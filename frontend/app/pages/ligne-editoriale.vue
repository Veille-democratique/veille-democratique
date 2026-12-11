<script setup lang="ts">
// Ligne éditoriale publique (plan de communication du 22/11/2026, action S1) : les règles de tout ce qui sort au nom
// du site, et la procédure de correction. Une charte publique crée une attente : chaque écart peut être relevé.
useSeoMeta({
  title: 'Notre ligne éditoriale',
  description: `Les règles que suit ${NOM_SITE} pour publier un chiffre, et la façon dont les erreurs sont corrigées.`,
})

const regles = [
  { titre: 'Un chiffre ne sort jamais seul', texte: "Il est accompagné de sa date, de son périmètre, de sa source et d'un lien vers sa méthode." },
  { titre: 'Aucun mot de jugement', texte: "Ni adjectif ni adverbe d'appréciation : pas de « record », « historique », « inquiétant », « seulement » ou « déjà »." },
  { titre: 'Aucune cause, aucune prédiction', texte: "Le site constate. Il n'écrit pas « à cause de », « grâce à », « signe que » ni « annonce »." },
  { titre: 'Les mots du droit', texte: 'Les procédures sont nommées par leur nom exact, avec un lien vers le glossaire.' },
  { titre: 'La limite principale est toujours dite', texte: "Chaque indicateur dit ce qu'il ne mesure pas, sur sa page et sur la page de synthèse." },
  { titre: 'Symétrie', texte: "Aucune comparaison entre groupes, partis ou personnes, aucun classement d'élus. Les listes de mots sont organisées par fonction des mots, jamais par camp." },
  { titre: "Silence sur l'actualité politique", texte: "Le site ne réagit à aucune déclaration ni à aucun événement. Il met à jour ses chiffres, c'est tout." },
  { titre: "L'erreur est un contenu", texte: 'Chaque correction est publiée et datée. Une erreur signalée est examinée sous sept jours.' },
  { titre: "Transparence sur l'équipe", texte: "Le site est fait par un citoyen bénévole avec un assistant d'intelligence artificielle. L'IA est mentionnée partout où elle intervient." },
  { titre: 'Le site d\'abord', texte: "Chaque chiffre publié ailleurs renvoie à une page du site, où l'on peut le vérifier. Aucun chiffre n'est publié seulement ailleurs." },
]
</script>

<template>
  <div class="texte">
    <FilAriane page="Notre ligne éditoriale" />
    <h1>Notre ligne éditoriale</h1>
    <p class="chapo">{{ NOM_SITE }} ne commente pas&nbsp;: il aide à comprendre un chiffre et à le vérifier. Ces
      règles valent pour tout ce qui est publié en son nom, sur le site comme ailleurs. Si vous relevez un écart,
      <a :href="`mailto:${CONTACT}`">écrivez-nous</a>.</p>

    <h2>Dix règles</h2>
    <ol class="regles">
      <li v-for="r in regles" :key="r.titre"><strong>{{ r.titre }}.</strong> {{ typo(r.texte) }}</li>
    </ol>

    <h2>Ce que le site ne dit jamais</h2>
    <ul>
      <li>Qu'il «&nbsp;montre&nbsp;» une dérive, un recul ou un progrès de la démocratie. Il publie des séries, avec
        ce qu'elles ne mesurent pas&nbsp;; le lecteur conclut.</li>
      <li>Qu'un gouvernement, un parti ou un élu «&nbsp;abuse&nbsp;», «&nbsp;bafoue&nbsp;» ou «&nbsp;respecte&nbsp;»
        quoi que ce soit.</li>
      <li>Qu'il est officiel, ou qu'il travaille avec une institution.</li>
      <li>Qui «&nbsp;emploie le plus&nbsp;» une expression des listes de mots. Les extraits nomment l'orateur, mais
        aucun classement de personnes ni de groupes n'est publié.</li>
    </ul>

    <h2>Comment une erreur est corrigée</h2>
    <ol>
      <li>Chacun peut la signaler, par le lien «&nbsp;Signaler une erreur sur cette page&nbsp;» en bas de chaque page,
        ou à <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.</li>
      <li>Le signalement est examiné sous sept jours, et l'auteur reçoit une réponse.</li>
      <li>Une erreur avérée est corrigée, et la correction est publiée avec sa date&nbsp;: erreurs des sources sur la
        page <NuxtLink to="/sources-et-corrections">Sources et corrections</NuxtLink>, changements de méthode dans
        l'<NuxtLink to="/comprendre/historique-des-methodes">historique des méthodes</NuxtLink>.</li>
      <li>Rien n'est effacé sans trace&nbsp;: une expression retirée des listes de mots reste au
        <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink>, avec la raison de son retrait.</li>
    </ol>

    <p>Voir aussi&nbsp;: <NuxtLink to="/questions-frequentes">questions fréquentes</NuxtLink>,
      <NuxtLink to="/a-propos">à propos</NuxtLink>, <NuxtLink to="/comprendre/comment-lire-les-chiffres">comment lire
        les chiffres</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
.regles li { margin-bottom: .5rem; }
</style>
