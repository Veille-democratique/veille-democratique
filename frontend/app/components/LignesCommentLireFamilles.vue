<script setup lang="ts">
// « Comment lire ce chiffre » des familles de termes, commun à la vue d'ensemble et à la page de chaque famille
</script>

<template>
  <li>Une part qui baisse ne veut pas dire que le terme est moins employé&nbsp;: le second graphique de chaque
    famille donne les emplois pour un million de mots.</li>
  <li>Seuls les emplois comptent, pas les mises à distance (citation pour critiquer ou attribuer à d'autres).</li>
  <li>Séances&nbsp;: nombre de séances différentes où le terme est employé. Dix emplois dans un même débat ne pèsent pas
    comme dix emplois dans dix séances.</li>
  <li>Réaction de la salle après chaque terme (Assemblée)&nbsp;: <NuxtLink to="/indicateurs/listes-de-mots/reception">réception
    en séance</NuxtLink>.</li>
  <li>Les parts et les taux de l'Assemblée et du Sénat ne s'additionnent pas&nbsp;: chacun est calculé sur sa chambre.</li>
  <li>«&nbsp;Marqué&nbsp;» ne dit pas qui emploie le terme ni dans quel sens. Dans la famille «&nbsp;surveillance de
    l'espace public&nbsp;», les termes les plus marqués («&nbsp;surveillance de masse&nbsp;», «&nbsp;État policier&nbsp;»)
    sont surtout employés par ceux qui critiquent la surveillance&nbsp;: leur hausse traduit plutôt une critique plus
    fréquente qu'une surveillance plus étendue. Le terme neutre, «&nbsp;vidéoprotection&nbsp;», est celui de la loi
    depuis 2011.</li>
  <li>La part d'un terme dépend aussi des groupes présents dans l'hémicycle&nbsp;: un groupe qui gagne des sièges
    apporte son vocabulaire.</li>
  <li>Les couleurs suivent l'ordre des termes dans la famille, sans rapport avec les partis.</li>
  <li>Les comptes ne valent que pour l'hémicycle&nbsp;: ils sont un plancher, pas un reflet du débat public.</li>
</template>
