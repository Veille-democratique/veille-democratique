<script setup lang="ts">
// Données personnelles (étape 20, RGPD). Faits vérifiés le 06/11/2026 : aucun cookie (en-têtes Set-Cookie absents),
// préférence de thème en stockage local du navigateur, journaux Apache conservés 14 jours (logrotate),
// fail2ban (blocage temporaire d'adresses). Texte à faire relire par un juriste avant l'ouverture.
// Mesure d'audience ajoutée le 25/11/2026 (Matomo sans cookie, même serveur ; refus possible ci-dessous).
useSeoMeta({ title: 'Données personnelles', description: "Données personnelles traitées par Veille démocratique : journaux techniques, mesure d'audience sans cookie, données publiques sur les députés, vos droits." })

const refusee = ref(false)
const change = ref(false)
onMounted(() => { refusee.value = mesureRefusee() })
function basculer() {
  choisirMesure(!refusee.value)
  refusee.value = mesureRefusee()
  change.value = true
}
</script>

<template>
  <div>
    <FilAriane page="Données personnelles" />
    <h1>Données personnelles</h1>
    <p class="chapo">Le site ne demande aucune inscription, ne dépose aucun cookie et n'utilise aucun outil de
      publicité ou de réseau social. Il mesure sa fréquentation sans cookie, avec un outil installé sur son propre
      serveur, et vous pouvez refuser cette mesure. Les seules données personnelles traitées sont décrites ci-dessous.</p>

    <h2>Responsable du traitement</h2>
    <p>L'éditeur du site (voir les <NuxtLink to="/mentions-legales">mentions légales</NuxtLink>), joignable à l'adresse
      <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.</p>

    <h2>Journaux techniques du serveur</h2>
    <p>Comme tout site web, le serveur enregistre pour chaque requête l'adresse IP, la date et l'heure, la page demandée,
      le site d'origine et le type de navigateur. Ces journaux servent uniquement à la sécurité et au bon fonctionnement
      du site (détection d'abus, blocage temporaire d'adresses à l'origine d'attaques ou d'un nombre excessif de
      requêtes). Ils sont conservés <strong>14 jours</strong>, ne sont pas utilisés pour mesurer l'audience et ne sont
      transmis à personne. Base légale&nbsp;: intérêt légitime (sécurité du service).</p>

    <h2 id="mesure-audience">Mesure d'audience</h2>
    <p>Pour savoir quelles pages sont lues et améliorer le site, la fréquentation est mesurée avec le logiciel libre
      Matomo, installé sur le même serveur que le site&nbsp;: aucune donnée n'est transmise à un tiers. La mesure se
      fait <strong>sans cookie</strong>. Votre adresse IP est tronquée (les deux derniers nombres sont effacés) avant
      tout enregistrement&nbsp;; la mesure enregistre la page vue, la date, la page précédente, le site d'origine, le
      type de navigateur et d'appareil, la langue et un pays ou une région approximatifs déduits de l'adresse tronquée.
      Ces données servent uniquement à produire des statistiques de fréquentation, ne sont croisées avec aucune autre
      et ne sont transmises à personne. Les données de visite sont supprimées au bout de <strong>13 mois</strong>&nbsp;;
      seuls des totaux sont conservés au-delà. Base légale&nbsp;: intérêt légitime (mesure d'audience exemptée de
      consentement selon les recommandations de la CNIL).</p>
    <p>Si votre navigateur envoie la préférence «&nbsp;Ne pas suivre&nbsp;» (Do Not Track), vos visites ne sont pas
      mesurées. Vous pouvez aussi refuser la mesure ici&nbsp;: ce choix est enregistré dans votre navigateur (stockage
      local), jamais sur le serveur.</p>
    <ClientOnly>
      <p class="choix-mesure">
        <span>La mesure d'audience est <strong>{{ refusee ? 'refusée' : 'acceptée' }}</strong> pour ce navigateur.</span>
        <button type="button" @click="basculer">{{ refusee ? 'Accepter la mesure' : 'Refuser la mesure' }}</button>
      </p>
      <p v-if="change" role="status">Choix enregistré. Il s'applique dès la page suivante.</p>
    </ClientOnly>

    <h2>Préférence d'affichage</h2>
    <p>Si vous choisissez le thème clair ou sombre, ce choix est enregistré dans votre navigateur (stockage local) et
      n'est jamais envoyé au serveur. Vous pouvez l'effacer avec les données de navigation de votre navigateur.</p>

    <h2>Données publiques sur les députés</h2>
    <p>Le site affiche les noms, groupes politiques, circonscriptions et numéros de siège des députés, ainsi que des
      informations sur leurs mandats (les résultats des scrutins sont affichés par totaux, sans vote individuel). Ces données proviennent des données ouvertes de l'Assemblée nationale (data.assemblee-nationale.fr,
      Licence ouverte) et concernent l'exercice d'un mandat public. Elles sont traitées dans le seul but d'informer
      sur l'activité parlementaire, sans commentaire ni profilage. Base légale&nbsp;: intérêt légitime (information du
      public sur l'action des institutions). Elles sont mises à jour à chaque collecte et suivent les corrections de
      la source.</p>

    <!-- Jalon 3 : texte validé par le porteur le 21/11/2026 (export des occurrences, épreuve D2) ; Sénat ajouté au
         jalon 5 (23/11/2026), à relire par le porteur -->
    <h2>Paroles en séance publique (listes de mots)</h2>
    <p>La partie «&nbsp;Listes de mots&nbsp;» reproduit de courts extraits des comptes rendus de la séance publique de
      l'Assemblée nationale (data.assemblee-nationale.fr) et du Sénat (data.senat.fr), sous Licence ouverte, avec le
      nom de l'orateur quand c'est un député ou un sénateur (et son groupe à la date de la séance) ou un membre du
      Gouvernement. Les autres personnes qui prennent la
      parole en séance (personnes auditionnées ou invitées) ne sont pas nommées&nbsp;: elles sont désignées par leur
      seule qualité.</p>
    <p>Chaque extrait est classé par un modèle de langue (emploi, mise à distance, hors sujet, indécis). Ce classement
      porte sur l'usage d'une expression dans un extrait, pas sur la personne&nbsp;: le nom et le groupe de l'orateur
      ne sont pas donnés au modèle, et le site ne publie aucun compte ni classement par orateur. Le fichier des
      occurrences, téléchargeable, reprend ces mêmes informations, sans le texte des extraits.</p>
    <p>Ces paroles relèvent de l'exercice d'un mandat ou d'une fonction publique, dans une séance publique dont le
      compte rendu est publié par l'Assemblée ou le Sénat. Base légale&nbsp;: intérêt légitime (information du public sur le débat
      parlementaire). Un classement contestable peut être signalé&nbsp;: voir
      <NuxtLink to="/methodologie/listes-de-mots#reclassement">proposer un reclassement</NuxtLink>.</p>

    <h2 id="propositions">Proposer un mot</h2>
    <p>Le formulaire <NuxtLink to="/indicateurs/listes-de-mots/proposer">Proposer un mot</NuxtLink> ne demande ni nom
      ni adresse électronique. Il enregistre le mot proposé, la liste visée, le motif s'il est donné, et la date de
      l'envoi&nbsp;; la proposition n'est jamais publiée telle quelle. Pour limiter les envois à cinq par jour, le
      serveur garde, jusqu'au lendemain, une empreinte de votre adresse IP calculée avec une clé secrète et qui change
      chaque jour&nbsp;: elle ne permet pas de retrouver l'adresse et n'est pas reliée à la proposition. N'écrivez
      aucune donnée personnelle dans le motif. Une proposition traitée (ajoutée à une liste ou refusée) est
      supprimée de la base du site douze mois après sa réception&nbsp;; une proposition qui attend encore d'être
      traitée est conservée jusqu'à son traitement. Les sauvegardes du site en gardent une copie jusqu'à deux ans de
      plus.</p>

    <h2>Données publiques sur les membres du Conseil constitutionnel</h2>
    <p>Le site affiche les noms des membres du Conseil constitutionnel qui ont siégé depuis 2010, leur qualité (membre
      nommé ou membre de droit), l'autorité qui les a nommés, les dates officielles de leurs fonctions, ainsi que le
      nombre et les dates des décisions auxquelles ils ont participé ou qu'ils ont présidées. Ces données proviennent
      de la liste officielle des membres publiée par le Conseil constitutionnel (conseil-constitutionnel.fr) et des
      décisions elles-mêmes, qui nomment les membres présents (fonds CONSTIT de la DILA, Licence ouverte 2.0). Elles
      concernent l'exercice d'une fonction publique et sont traitées dans le seul but de décrire la composition du
      Conseil au moment de ses décisions, sans commentaire ni profilage. Base légale&nbsp;: intérêt légitime
      (information du public sur l'action des institutions).</p>

    <h2>Personnes citées dans les décisions</h2>
    <p>Les décisions QPC portent souvent le nom des parties. Le site n'affiche ni ces noms ni le titre des décisions
      QPC&nbsp;: il indique seulement leur numéro, leur date, les articles de loi examinés et un lien vers la décision
      publiée par le Conseil constitutionnel.</p>

    <h2 id="courriels">Courriels reçus (signalements, questions, relectures)</h2>
    <p>Si vous écrivez au site (signalement d'une erreur, question, relecture), votre adresse électronique et votre
      message servent seulement à vous répondre et à traiter votre demande. Ils ne sont ni publiés ni transmis, et
      sont conservés un an après le traitement de la demande. Base légale&nbsp;: intérêt légitime (correction et
      vérification des données publiées). Un relecteur n'est cité, par son nom ou un pseudonyme, qu'avec son accord
      écrit, qu'il peut retirer à tout moment&nbsp;; base légale&nbsp;: consentement.</p>

    <h2>Vos droits</h2>
    <p>Vous disposez des droits d'accès, de rectification, d'effacement, de limitation et d'opposition prévus par le
      règlement général sur la protection des données (RGPD). Pour les exercer, écrivez à
      <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>. Pour une donnée issue de l'Assemblée
      nationale, du Sénat ou du Conseil constitutionnel, la correction à la source reste nécessaire&nbsp;: le site suit ensuite la version publiée.</p>
    <p>Vous pouvez aussi adresser une réclamation à la Commission nationale de l'informatique et des libertés
      (<a href="https://www.cnil.fr/fr/plaintes" rel="external">CNIL</a>).</p>

    <h2>Hébergement</h2>
    <p>Le site et ses données sont hébergés par OVH SAS (voir les <NuxtLink to="/mentions-legales">mentions légales</NuxtLink>).</p>
  </div>
</template>

<style scoped>
.choix-mesure { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; }
.choix-mesure button {
  font: inherit; font-size: .95rem; padding: .3rem .7rem; min-height: 2.25rem; cursor: pointer;
  border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond); color: var(--encre);
}
.choix-mesure button:hover { border-color: var(--accent); }
</style>
