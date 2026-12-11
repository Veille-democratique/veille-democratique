<script setup lang="ts">
// Questions fréquentes (plan de communication du 22/11/2026, action S2) : réponses courtes et factuelles aux
// critiques prévisibles, chacune avec le lien vers sa preuve. Données structurées FAQPage pour les moteurs.
interface Question { id: string; q: string; r: string; lien?: { to: string; texte: string } }

const questions: Question[] = [
  { id: 'qui', q: 'Qui fait ce site, et pourquoi ne pas publier votre nom ?',
    r: "Un citoyen bénévole, à titre personnel, avec un assistant d'intelligence artificielle. Son identité est connue de l'hébergeur, comme la loi le prévoit pour un éditeur non professionnel. Le site est conçu pour être vérifié sans faire confiance à la personne : chaque chiffre renvoie à sa source officielle, la méthode et le code du calcul sont publiés.",
    lien: { to: '/a-propos', texte: 'À propos' } },
  { id: 'financement', q: 'Qui finance ?',
    r: "Personne. Le site ne reçoit ni subvention, ni don, ni publicité. Les frais (hébergement, abonnement à l'assistant d'IA, appels payants au modèle qui classe les extraits) sont payés par l'auteur. Le site n'a de lien avec aucune institution, aucun parti, aucune organisation ni aucune entreprise." },
  { id: 'officiel', q: 'Le site est-il officiel ?',
    r: "Non. C'est un site citoyen, sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel. Il réutilise leurs données ouvertes, et le dit en haut de chaque page." },
  { id: 'ia', q: "Pourquoi une IA, et que fait-elle exactement ?",
    r: "Elle permet à une seule personne de tenir le site. Un assistant d'IA (Claude, d'Anthropic) écrit le code et la plupart des textes, relus avant publication. Les chiffres du 49.3, des motions de censure, des ordonnances ou du Conseil constitutionnel sont calculés par des programmes, sans IA. Seule la rubrique Débats utilise un modèle d'IA, pour classer les passages où une expression apparaît : ce classement est signalé comme une interprétation automatisée, à vérifier.",
    lien: { to: '/a-propos', texte: "Le rôle de l'intelligence artificielle" } },
  { id: 'ia-juge-ia', q: "Une IA vérifie le classement d'une autre IA : comment y croire ?",
    r: "Avec prudence, et le site le dit. La référence qui sert à mesurer la fiabilité est classée par un modèle de la même famille : les deux peuvent partager les mêmes erreurs. C'est écrit sur la page de méthode. Les consignes, chaque extrait, son classement et sa justification sont publiés : chacun peut relire. Une lecture humaine à l'aveugle est recherchée.",
    lien: { to: '/contribuer', texte: 'Contribuer : la lecture à l\'aveugle' } },
  { id: 'expressions', q: 'Pourquoi ces expressions et pas d\'autres ?',
    r: "Le choix est en partie arbitraire, et le site le dit : c'est pourquoi les listes de mots forment une partie signalée « moins factuelle ». Chaque expression est inscrite au registre public, avec sa date et son origine, avant d'être comptée. Chacun peut en proposer une.",
    lien: { to: '/indicateurs/listes-de-mots/registre', texte: 'Registre des listes de mots' } },
  { id: 'camp', q: 'Les listes visent-elles un camp ?',
    r: "Elles sont organisées par fonction des mots (disqualifier un arbitre, placer un adversaire hors de la communauté politique, nommer un même sujet), pas par camp. Les extraits nomment l'orateur et son groupe, et chacun peut voir qui emploie quoi. Le site ne publie aucun classement de personnes ni de groupes.",
    lien: { to: '/methodologie/listes-de-mots', texte: 'Listes de mots : méthode' } },
  { id: 'fasciste', q: 'Pourquoi « fasciste » ou « dictature » ne sont-ils pas comptés ?',
    r: "La sous-liste des comparaisons avec un régime autoritaire a été écartée le 19 novembre 2026 : ces mots sont surtout employés dans leur sens propre (histoire, pays étrangers), et leur classement automatique variait trop. Un indicateur contestable est écarté plutôt que publié avec une réserve. Les fiches restent au registre, avec la raison du retrait.",
    lien: { to: '/methodologie/listes-de-mots#i8b', texte: 'La sous-liste écartée' } },
  { id: '49-3', q: 'Le 49.3 est prévu par la Constitution : pourquoi le compter ?',
    r: "Compter n'est pas juger. Le site compte une procédure prévue par la Constitution, comme il compte les motions de censure, qui en sont la contrepartie, et les décisions du Conseil constitutionnel. Il ne dit pas si un recours est bon ou mauvais.",
    lien: { to: '/indicateurs/49-3', texte: 'Le 49.3' } },
  { id: 'periodes', q: 'Pourquoi ces périodes ?',
    r: "Chaque période est fixée avant le calcul et donnée sur la page de l'indicateur. Elle dépend des sources : depuis 1958 pour le 49.3, depuis 2010 pour les débats, depuis la première question prioritaire de constitutionnalité (2010) pour les censures qui en découlent.",
    lien: { to: '/synthese', texte: "Vue d'ensemble des indicateurs" } },
  { id: 'changer', q: 'Un chiffre peut-il changer ?',
    r: "Oui. Les données sont reprises chaque nuit aux sources officielles, qui corrigent parfois leurs fichiers. Les corrections et les changements de méthode sont publiés et datés. Pour citer un chiffre, donnez sa date.",
    lien: { to: '/comprendre/historique-des-methodes', texte: 'Historique des méthodes' } },
  { id: 'erreur', q: 'Comment signaler une erreur ?',
    r: "Par le lien « Signaler une erreur sur cette page », en bas de chaque page, ou par courriel. Chaque signalement est examiné sous sept jours, et une erreur avérée est corrigée publiquement.",
    lien: { to: '/ligne-editoriale', texte: 'Comment une erreur est corrigée' } },
  { id: 'reutiliser', q: 'Puis-je réutiliser les données ?',
    r: "Oui, librement, y compris pour un usage commercial, sous Licence ouverte 2.0 : citez le site et la date des données. Les données se téléchargent en CSV, s'interrogent par une API, et sont aussi référencées sur data.gouv.fr.",
    lien: { to: '/citer', texte: 'Citer Veille démocratique' } },
  { id: 'conclusion', q: 'Que concluez-vous ?',
    r: "Rien. Le site publie des séries, leur méthode et ce qu'elles ne mesurent pas. Il ne dit pas si la démocratie recule ou progresse : c'est au lecteur de conclure.",
    lien: { to: '/comprendre/comment-lire-les-chiffres', texte: 'Comment lire les chiffres' } },
  { id: 'aider', q: 'Comment aider ?',
    r: "En relisant une méthode, une table ou des extraits, en signalant une erreur, en proposant un mot, ou en faisant connaître le site. Le besoin le plus fort : des relecteurs juristes et des lecteurs pour une relecture humaine du classement.",
    lien: { to: '/contribuer', texte: 'Contribuer' } },
]

useSeoMeta({
  title: 'Questions fréquentes',
  description: `Qui fait ${NOM_SITE}, qui le finance, le rôle de l'IA, le choix des mots comptés, les périodes, les corrections et la réutilisation des données.`,
})
// Données structurées schema.org (FAQPage) : questions et réponses en texte brut
useHead({
  script: [{
    type: 'application/ld+json',
    innerHTML: JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: questions.map(x => ({
        '@type': 'Question', name: typo(x.q),
        acceptedAnswer: { '@type': 'Answer', text: typo(x.r) },
      })),
    }),
  }],
})
</script>

<template>
  <div class="texte">
    <FilAriane page="Questions fréquentes" />
    <h1>Questions fréquentes</h1>
    <p class="chapo">Les questions que l'on se pose sur {{ NOM_SITE }}, avec une réponse courte et le lien vers la
      page qui la justifie. Une question manque&nbsp;? <a :href="`mailto:${CONTACT}`">Écrivez-nous</a>.</p>

    <nav aria-label="Sommaire des questions">
      <ul class="sommaire">
        <li v-for="x in questions" :key="x.id"><a :href="`#${x.id}`">{{ typo(x.q) }}</a></li>
      </ul>
    </nav>

    <section v-for="x in questions" :key="x.id" class="question">
      <h2 :id="x.id">{{ typo(x.q) }}</h2>
      <p>{{ typo(x.r) }}</p>
      <p v-if="x.lien" class="preuve">→ <NuxtLink :to="x.lien.to">{{ typo(x.lien.texte) }}</NuxtLink></p>
    </section>
  </div>
</template>

<style scoped>
.texte { max-width: 50rem; }
.sommaire { columns: 1; padding-left: 1.2rem; }
.question h2 { font-size: 1.15rem; margin-top: 1.8rem; scroll-margin-top: 1rem; }
.question p { margin: .4rem 0; }
.preuve { font-size: .95rem; }
</style>
