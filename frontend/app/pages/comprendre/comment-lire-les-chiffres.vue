<script setup lang="ts">
// « Comment lire les chiffres » (jalon 4, lot 6 ; docs/jalon4/etude-et-plan.md, § 3.3) : pour tous, environ 600
// mots. Faits et interprétations, partie moins factuelle, marges, données passées et suivi, mots choisis à l'avance.
useSeoMeta({
  title: 'Comment lire les chiffres',
  description: "Ce que les chiffres du site disent et ne disent pas : faits et interprétations, partie moins factuelle, marges d'incertitude, périodes comparables, définitions fixées à l'avance.",
})
</script>

<template>
  <div class="texte">
    <FilAriane page="Comment lire les chiffres" />
    <h1>Comment lire les chiffres</h1>
    <p class="chapo">Le site compte des décisions publiques à partir de données officielles. Ces chiffres sont
      vérifiables, mais ils ne parlent pas d'eux-mêmes&nbsp;: voici ce qu'ils disent, et ce qu'ils ne disent pas.</p>

    <h2>Des faits, pas des jugements</h2>
    <p>Un engagement de responsabilité (49.3), une motion de censure ou une décision du
      <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme> sont des faits publiés par l'Assemblée
      nationale ou par le Conseil. Le site les compte, sans les qualifier&nbsp;: il ne dit pas si un chiffre est
      «&nbsp;élevé&nbsp;» ou «&nbsp;inquiétant&nbsp;». Quand une loi est dite contraire à la Constitution, c'est le Conseil qui
      l'a jugé, pas le site.</p>
    <p>Chaque chiffre renvoie à sa source et à sa méthode, en bas de page&nbsp;; les données peuvent être téléchargées
      pour refaire le calcul.</p>

    <h2>Une partie moins factuelle</h2>
    <p>La rubrique <NuxtLink to="/debats">Débats</NuxtLink> compte des expressions dans les comptes rendus des séances.
      Elle est <strong>moins factuelle</strong> que le reste&nbsp;: le choix des expressions est en partie arbitraire,
      et chaque passage est classé par un modèle d'intelligence artificielle, selon que l'orateur emploie
      l'expression ou la cite pour la critiquer. Ce classement est une interprétation automatisée, à vérifier&nbsp;; sa
      fiabilité est mesurée et publiée, et chaque extrait est montré avec sa justification. Ces comptes ne valent
      que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</p>

    <h2>Les marges d'incertitude</h2>
    <p>Quand une part est calculée sur peu de cas, le hasard peut la faire varier. Certaines pages prolongent donc
      chaque point d'une <Terme slug="marge-d-incertitude">marge à 95&nbsp;%</Terme>&nbsp;: si les marges de deux
      périodes se recouvrent largement, l'écart entre elles peut venir du seul hasard. La marge ne dit pas qui a
      raison&nbsp;; elle dit jusqu'où le chiffre est précis.</p>

    <h2>Comparer ce qui est comparable</h2>
    <ul>
      <li>Les législatures n'ont pas la même durée (la 16e a duré deux ans) et la 17e est en cours&nbsp;: un nombre ne
        se compare pas directement à un autre. Les parts et les taux, eux, se comparent.</li>
      <li>Une loi récente a eu moins de temps pour être contestée devant le Conseil. Pour comparer à âge égal,
        certains indicateurs ne comptent que les cinq années qui suivent la promulgation&nbsp;; les périodes plus
        récentes sont signalées comme incomplètes.</li>
      <li>Les données sont collectées chaque nuit&nbsp;: un chiffre peut changer quand une source publie une décision
        ou corrige une donnée. La date des données est indiquée sous chaque réponse.</li>
    </ul>

    <h2>D'autres explications possibles</h2>
    <p>Une hausse du nombre de lois censurées peut venir de lois moins respectueuses des droits, mais aussi d'une
      opposition qui saisit plus souvent le Conseil, d'un Conseil autrement composé, ou d'un plus grand nombre de
      lois. Ces facteurs sont publiés à côté des séries, sans commentaire&nbsp;; aucun indicateur ne prouve quelque
      chose à lui seul.</p>

    <h2>Des règles fixées à l'avance</h2>
    <p>Les définitions sont écrites avant le calcul, et les expressions comptées sont inscrites et datées dans un
      <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink> avant d'être comptées. Une règle n'est
      jamais ajustée pour obtenir un résultat&nbsp;: quand elle change, le changement est daté et justifié dans
      l'<NuxtLink to="/comprendre/historique-des-methodes">historique des méthodes</NuxtLink>.</p>

    <h2>Pour aller plus loin</h2>
    <ul>
      <li><NuxtLink to="/methodologie">Méthodologie</NuxtLink>&nbsp;: la définition de chaque indicateur et les règles communes.</li>
      <li><NuxtLink to="/glossaire">Glossaire</NuxtLink>&nbsp;: les termes juridiques et parlementaires.</li>
      <li><NuxtLink to="/sources-et-corrections">Sources et corrections</NuxtLink>&nbsp;: les fichiers utilisés et les écarts corrigés.</li>
    </ul>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
</style>
