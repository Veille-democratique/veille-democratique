<script setup lang="ts">
// Contribuer (plan de communication du 22/11/2026, action S9) : l'aide cherchée, son temps et son crédit.
// Les dossiers de relecture sont envoyés sur demande, par courriel.
useSeoMeta({
  title: 'Contribuer',
  description: `Aider ${NOM_SITE} : relire une méthode, une table juridique ou des extraits classés par l'IA, signaler une erreur, proposer un mot.`,
})
const aides = [
  { pour: 'Juristes (droit public, droit constitutionnel)', duree: '2 à 4 h',
    quoi: "Relire la table qui range les rubriques des tables du Conseil constitutionnel en familles de normes (droits et libertés). Elle est publiée, mais n'a pas été relue ligne à ligne par un juriste. Relire aussi le glossaire.",
    lien: { to: '/methodologie/droits-et-libertes', texte: 'La méthode et la table' } },
  { pour: 'Linguistes, lecteurs attentifs', duree: 'environ 2 h',
    quoi: "Classer à l'aveugle une soixantaine d'extraits des débats avec les règles publiées. Vos classements seront comparés à ceux de l'IA : c'est la mesure de fiabilité qui manque au site.",
    lien: { to: '/methodologie/listes-de-mots', texte: 'Listes de mots : méthode' } },
  { pour: 'Politistes, statisticiens', duree: 'environ 2 h',
    quoi: "Critiquer une méthode : la question étudiée, les facteurs qui brouillent la lecture, les dénominateurs. Ou refaire un chiffre à partir des fichiers CSV.",
    lien: { to: '/methodologie', texte: 'Méthodologie' } },
  { pour: 'Développeurs', duree: 'variable',
    quoi: 'Relire le code du calcul, signaler un défaut, proposer une amélioration.',
    lien: { href: CODE_SOURCE.url, texte: 'Code source' } },
]
</script>

<template>
  <div class="texte">
    <FilAriane page="Contribuer" />
    <h1>Contribuer</h1>
    <p class="chapo">{{ NOM_SITE }} est tenu par une seule personne, avec un assistant d'IA. Ce qui lui manque le plus,
      ce sont des relecteurs humains&nbsp;: un regard extérieur vaut mieux que tous les contrôles automatiques.</p>

    <h2>En cinq minutes</h2>
    <ul>
      <li><strong>Signaler une erreur</strong>&nbsp;: lien «&nbsp;Signaler une erreur sur cette page&nbsp;» en bas de
        chaque page.</li>
      <li><strong>Proposer un mot</strong> pour les listes de mots&nbsp;:
        <NuxtLink to="/indicateurs/listes-de-mots/proposer">formulaire</NuxtLink>.</li>
      <li><strong>Faire connaître le site</strong> à quelqu'un qui pourrait le relire.</li>
    </ul>

    <h2>Une relecture de quelques heures</h2>
    <TableauDefilant libelle="Relectures recherchées">
      <caption>Relectures recherchées</caption>
      <thead><tr><th scope="col">Pour qui</th><th scope="col">Durée</th><th scope="col">Quoi</th></tr></thead>
      <tbody>
        <tr v-for="a in aides" :key="a.pour">
          <td>{{ a.pour }}</td><td>{{ a.duree }}</td>
          <td>{{ typo(a.quoi) }}<br>→ <NuxtLink v-if="'to' in a.lien" :to="a.lien.to">{{ typo(a.lien.texte) }}</NuxtLink>
            <a v-else :href="a.lien.href">{{ a.lien.texte }}</a></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p>Écrivez à <a :href="`mailto:${CONTACT}?subject=${encodeURIComponent('Relecture')}`">{{ CONTACT }}</a> en
      disant ce qui vous intéresse&nbsp;: vous recevrez le dossier de relecture (fichiers, consignes) par courriel,
      sans compte à créer.</p>

    <h2>Ce que devient votre relecture</h2>
    <ul>
      <li>Elle est lue en entier, et chaque remarque reçoit une réponse.</li>
      <li>Les corrections qu'elle entraîne sont publiées et datées.</li>
      <li>Si vous le souhaitez, votre nom ou un pseudonyme est cité avec votre relecture&nbsp;; sinon, rien ne vous
        identifie. Vous pouvez retirer votre nom à tout moment.</li>
      <li>Une relecture ne vaut pas caution&nbsp;: vos désaccords avec le site peuvent être publiés aussi.</li>
    </ul>
    <p>Ce que le site fait de votre adresse électronique&nbsp;: <NuxtLink to="/donnees-personnelles#courriels">données
      personnelles</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
</style>
