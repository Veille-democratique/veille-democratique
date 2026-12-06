<script setup lang="ts">
// Rubrique « Débats », seule page d'entrée (audit des pages Débats, réponse 1 du porteur du 27/11/2026) : elle reprend
// les cartes de l'ancienne page « Listes de mots », avec leurs chiffres clés ; l'ancienne adresse redirige ici.
// Partie signalée moins factuelle ; Assemblée ou Sénat, au choix (?chambre=senat), chiffres jamais additionnés.
import { MENU, indicateurParCode } from '#shared/utils/indicateurs'
import { type Contexte, type ListeResume } from '~/utils/listes'

const entree = MENU.find(m => m.cle === 'D')!
// Titres des cartes : les noms du menu (D1 à D5, nomListe pour les listes), les mêmes partout
const nomIndicateur = (code: string) => indicateurParCode(code)?.nom ?? code

const { senat, requete, lien } = useChambre()
const { data, error } = await useFetch<Contexte & { listes: ListeResume[] }>('/api/listes/resume', {
  key: computed(() => `listes-resume-${requete.value.chambre ?? 'an'}`), query: requete,
})
exigerDonnees(error)
const listes = computed(() => (data.value?.listes ?? []).filter(l => !l.famille))
const familles = computed(() => (data.value?.listes ?? []).filter(l => l.famille))
const n = (x: number) => x.toLocaleString('fr-FR')
const nomFamille = (l: ListeResume) => l.intitule.charAt(0).toUpperCase() + l.intitule.slice(1)
// Une phrase par liste, reprise du chapô de sa page (relecture du porteur du 21/11/2026)
const DESCRIPTIONS: Record<string, string> = {
  'disqualifier-les-arbitres': 'Expressions qui présentent les juges, les juridictions ou les élections françaises comme illégitimes.',
  'hors-de-la-communaute-politique': 'Expressions qui présentent des personnes, des groupes, des propos ou des politiques de la vie publique française comme étrangers ou hostiles à la nation ou à la République.',
  'cadres-de-la-guerre-et-de-l-exception': "Cadres de la guerre ou de l'exception (« état d'urgence sociale », « réarmement démographique », « nous sommes en guerre »…) appliqués à la vie civile, et nombre de domaines auxquels ils s'appliquent.",
}
// Nombres des intertitres écrits en lettres, lus dans les données (une famille ou une liste ajoutée les change)
const LETTRES = ['zéro', 'une', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'neuf', 'dix']
const enLettres = (k: number) => LETTRES[k] ?? String(k)
const majuscule = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)
const somme = (k: 'emploi' | 'gouvernement' | 'mise_a_distance' | 'expressions') => familles.value.reduce((t, f) => t + f[k], 0)

useSeoMeta({
  title: () => senat.value ? `${entree.libelle} (Sénat)` : entree.libelle,
  description: "Expressions qui disqualifient les arbitres ou placent un adversaire hors de la communauté politique, cadres de la guerre et de l'exception appliqués à la vie civile, et familles de termes concurrents, comptées dans les débats de l'Assemblée nationale et du Sénat depuis 2017.",
})
</script>

<template>
  <div>
    <FilAriane />
    <h1>{{ entree.libelle }}</h1>
    <p class="chapo">{{ entree.question }} Certaines expressions sont comptées dans les comptes rendus de la séance publique de l'Assemblée
      nationale et du Sénat, depuis juin 2017&nbsp;: quand elles apparaissent, qui les emploie, et quand elles
      atteignent le banc du Gouvernement. Chaque chambre est comptée à part.</p>
    <SelecteurChambre />
    <p class="avertissement" role="note"><strong>Partie moins factuelle que le reste du site.</strong> Le choix des
      expressions est en partie arbitraire, et chaque occurrence est classée par un modèle de langue&nbsp;: c'est une
      <strong>interprétation automatisée, à vérifier</strong>. Seuls les emplois sont comptés&nbsp;; les mises à
      distance sont données à part, jamais additionnées. Les comptes ne valent que pour l'hémicycle, lieu de parole
      encadré&nbsp;: ils sont un plancher, pas un reflet du débat public.
      <NuxtLink to="/methodologie/listes-de-mots">Méthode, fiabilité et limites</NuxtLink>.</p>

    <!-- Ordre et forme communs (relecture du porteur du 20/11/2026) : chaque indicateur en encadré, L6 d'abord
         (l'essentiel des occurrences), puis les listes par fonction -->
    <h2>{{ majuscule(enLettres(familles.length)) }} familles de termes concurrents</h2>
    <div class="cartes seule">
      <section class="carte" aria-labelledby="l-familles">
        <h3 id="l-familles"><NuxtLink :to="lien('/indicateurs/listes-de-mots/familles')">{{ nomIndicateur('D1') }}</NuxtLink></h3>
        <p>Une famille réunit des termes qui désignent le même objet, du plus neutre au plus marqué&nbsp;: la part de
          chaque terme et ses emplois pour un million de mots sont donnés par année.</p>
        <p><strong>{{ n(somme('emploi')) }}</strong> emplois, dont {{ n(somme('gouvernement')) }} par un membre du
          Gouvernement&nbsp;; {{ n(somme('mise_a_distance')) }} mises à distance ({{ somme('expressions') }} termes dans
          {{ familles.length }} familles, depuis juin 2017, {{ senat ? 'au Sénat' : "à l'Assemblée nationale" }}).</p>
        <p class="source">{{ familles.map(nomFamille).join(' · ') }}</p>
      </section>
    </div>

    <h2>{{ majuscule(enLettres(listes.length)) }} listes, par fonction des mots</h2>
    <div class="cartes">
      <section v-for="l in listes" :key="l.liste" class="carte" :aria-labelledby="`l-${l.adresse}`">
        <h3 :id="`l-${l.adresse}`"><NuxtLink :to="lien(`/indicateurs/listes-de-mots/${l.adresse}`)">{{ nomListe(l.code, l.intitule) }}</NuxtLink></h3>
        <p v-if="DESCRIPTIONS[l.adresse]">{{ DESCRIPTIONS[l.adresse] }}</p>
        <p><strong>{{ n(l.emploi) }}</strong> {{ pl(l.emploi, 'emploi') }}, dont {{ l.gouvernement ? n(l.gouvernement) : 'aucun' }} par un membre du
          Gouvernement&nbsp;; {{ n(l.mise_a_distance) }} {{ pl(l.mise_a_distance, 'mise', 'mises') }} à distance
          ({{ l.expressions }} {{ l.code === 'L9' ? 'cadres' : 'expressions' }}, depuis juin 2017, {{ senat ? 'au Sénat' : "à l'Assemblée nationale" }}).</p>
      </section>
    </div>

    <h2>Réaction de la salle</h2>
    <div class="cartes seule">
      <section class="carte" aria-labelledby="l-reception">
        <h3 id="l-reception"><NuxtLink to="/indicateurs/listes-de-mots/reception">{{ nomIndicateur('D4') }}</NuxtLink></h3>
        <p>Part des emplois de chaque liste suivis d'applaudissements, ou de protestations et exclamations, d'après les
          notes du compte rendu, comparée à un passage ordinaire de la même législature. Assemblée nationale
          seulement.</p>
      </section>
    </div>

    <h2>Au Journal officiel</h2>
    <div class="cartes seule">
      <section class="carte" aria-labelledby="l-journal-officiel">
        <h3 id="l-journal-officiel"><NuxtLink to="/indicateurs/listes-de-mots/journal-officiel">Mots des listes dans les titres du Journal officiel</NuxtLink></h3>
        <p>Lois, décrets, arrêtés et autres textes publiés depuis 1990 dont le titre emploie une expression des listes,
          avec le lien de chacun vers Légifrance. Une liste, sans courbe.</p>
      </section>
    </div>

    <h2>Registre</h2>
    <p>Chaque expression a une fiche, jamais effacée&nbsp;: variantes, motif de recherche, origine, date d'inscription,
      statut et limites connues. <NuxtLink to="/indicateurs/listes-de-mots/registre">Consulter le registre</NuxtLink>.
      Un mot manque&nbsp;? <NuxtLink to="/indicateurs/listes-de-mots/proposer">Proposer un mot</NuxtLink>.
      Le choix des expressions, le classement par l'IA et sa fiabilité sont décrits dans la
      <NuxtLink to="/methodologie/listes-de-mots">méthode des listes de mots</NuxtLink>.</p>
    <PiedListes v-if="data" :contexte="data" />
  </div>
</template>

<style scoped>
.cartes { display: grid; gap: 1rem; grid-template-columns: 1fr; }
/* Deux colonnes sur grand écran, pour toutes les rubriques : encadrés de même largeur */
@media (min-width: 40rem) { .cartes { grid-template-columns: repeat(2, 1fr); } }
/* Encadré seul dans sa rubrique (L6) : pleine largeur, sans moitié vide (relecture du porteur du 21/11/2026) */
@media (min-width: 40rem) { .cartes.seule { grid-template-columns: 1fr; } }
.cartes h3 { margin-top: 0; }
.carte p:last-child { margin-bottom: 0; }
</style>
